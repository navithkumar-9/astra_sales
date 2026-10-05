import csv
import io
from django.http import HttpResponse
from rest_framework import permissions, status
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from core.models.import_job import ImportJob
from core.models.user import RoleChoices
from core.serializers.import_serializers import ImportJobSerializer
from core.services.importer.import_service import ImportService
from core.services.importer.templates.template_generator import TemplateGenerator
from core.tasks.import_tasks import run_import_task
from core.response import success_response, error_response


class TemplateDownloadView(APIView):
    """
    Downloads sample template spreadsheets for non-technical users.
    Supports CSV and Excel (.xlsx) formats with human-readable headers and hints.
    """
    permission_classes = [permissions.IsAuthenticated]

    def perform_content_negotiation(self, request, force=False):
        # Override DRF content negotiation so ?format=csv|xlsx is handled as template format, not DRF renderer
        renderers = self.get_renderers()
        return (renderers[0], renderers[0].media_type)

    def get(self, request):
        raw_entity = request.query_params.get("entity", "enquiries")
        entity = ImportService.normalize_entity_type(raw_entity)
        fmt = request.query_params.get("format", "csv").lower()

        allowed_entities = ("enquiries", "users", "customers", "sbus", "divisions", "fgs", "rfqs")
        if entity not in allowed_entities:
            return error_response(
                message=f"Invalid entity '{entity}'. Allowed: {', '.join(allowed_entities)}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Check permissions for admin entities
        if entity != "enquiries" and request.user.role not in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN):
            return error_response(
                message=f"Only Administrators can download templates for {entity}.",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        filename = f"{entity}_sample_template.{fmt}"

        try:
            if fmt == "xlsx":
                stream = TemplateGenerator.generate_excel(entity)
                response = HttpResponse(
                    stream.read(),
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            else:
                csv_data = TemplateGenerator.generate_csv(entity)
                response = HttpResponse(
                    csv_data.encode("utf-8-sig"),
                    content_type="text/csv; charset=utf-8",
                )

            response["Content-Disposition"] = f'attachment; filename="{filename}"'
            return response

        except Exception as e:
            return error_response(
                message=f"Failed to generate template: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ImportUploadView(APIView):
    """
    Uploads CSV or Excel spreadsheet and dispatches asynchronous background worker task.
    """
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file_obj = request.FILES.get("file")
        if not file_obj:
            return error_response(
                message="No file uploaded. Please provide a CSV or Excel file under 'file'.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        entity_type = request.data.get("entity_type", "enquiries").lower()

        try:
            # 1. Validate & create import job
            job = ImportService.create_import_job(
                user=request.user,
                file_obj=file_obj,
                entity_type=entity_type,
            )

            # 2. Dispatch async Celery task
            try:
                run_import_task.delay(job.id)
            except Exception as task_err:
                import logging
                logger = logging.getLogger(__name__)
                logger.critical(f"Failed to enqueue import task for job #{job.id}: {task_err}")
                job.status = "FAILED"
                job.error_log = [{"row": 0, "error": f"Import queue service unavailable: {str(task_err)}"}]
                job.save(update_fields=["status", "error_log"])
                return error_response(
                    message="Task queue is temporarily unavailable. Please try again shortly.",
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            serializer = ImportJobSerializer(job)
            return success_response(
                data=serializer.data,
                message=f"Import job #{job.id} initiated. Total rows detected: {job.total_rows}.",
                status_code=status.HTTP_202_ACCEPTED,
            )

        except Exception as e:
            return error_response(
                message=str(e),
                status_code=status.HTTP_400_BAD_REQUEST,
            )


class ImportStatusView(APIView):
    """
    Polls real-time progress and summary of an import job.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            job = ImportJob.objects.get(pk=pk)
            # Enforce access: user can view their own job or admins can view any job
            if job.user != request.user and request.user.role not in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN):
                return error_response(
                    message="You do not have permission to view this import job.",
                    status_code=status.HTTP_403_FORBIDDEN,
                )

            serializer = ImportJobSerializer(job)
            return success_response(data=serializer.data)
        except ImportJob.DoesNotExist:
            return error_response(
                message=f"Import job #{pk} not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )


class ImportErrorsDownloadView(APIView):
    """
    Streams CSV containing all failed rows and their specific validation errors for easy fixing.
    """
    permission_classes = [permissions.IsAuthenticated]

    def perform_content_negotiation(self, request, force=False):
        renderers = self.get_renderers()
        return (renderers[0], renderers[0].media_type)

    def get(self, request, pk):
        try:
            job = ImportJob.objects.get(pk=pk)
            if job.user != request.user and request.user.role not in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN):
                return error_response(
                    message="You do not have permission to view this import job.",
                    status_code=status.HTTP_403_FORBIDDEN,
                )

            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["Row Number", "Error Reason", "Raw Row Data"])

            for err in job.error_log:
                writer.writerow([
                    err.get("row", ""),
                    err.get("error", ""),
                    str(err.get("data", "")),
                ])

            response = HttpResponse(
                output.getvalue().encode("utf-8-sig"),
                content_type="text/csv; charset=utf-8",
            )
            response["Content-Disposition"] = f'attachment; filename="import_{pk}_errors.csv"'
            return response

        except ImportJob.DoesNotExist:
            return error_response(
                message=f"Import job #{pk} not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
