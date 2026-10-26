import csv
import io
import logging
import threading
from django.conf import settings
from django.http import HttpResponse
from rest_framework import permissions, status
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from core.models.import_job import ImportJob
from core.models.user import RoleChoices
from core.serializers.import_serializers import ImportJobSerializer
from core.services.importer.import_service import ImportService
from core.services.importer.templates.template_generator import TemplateGenerator
from core.tasks.import_tasks import run_import_task, execute_import_job_task
from core.response import success_response, error_response


class TemplateDownloadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def perform_content_negotiation(self, request, force=False):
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
            job = ImportService.create_import_job(
                user=request.user,
                file_obj=file_obj,
                entity_type=entity_type,
            )

            if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
                run_import_task.delay(job.id)
            else:
                updated = ImportJob.objects.filter(pk=job.pk, status="PENDING").update(status="PROCESSING")
                if updated:
                    job.status = "PROCESSING"
                    threading.Thread(
                        target=execute_import_job_task,
                        args=(job.id,),
                        daemon=False,
                    ).start()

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
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            job = ImportJob.objects.get(pk=pk)
            if job.user != request.user and request.user.role not in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN):
                return error_response(
                    message="You do not have permission to view this import job.",
                    status_code=status.HTTP_403_FORBIDDEN,
                )

            if job.status == "PENDING" and not getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
                updated = ImportJob.objects.filter(pk=job.pk, status="PENDING").update(status="PROCESSING")
                if updated:
                    job.status = "PROCESSING"
                    threading.Thread(
                        target=execute_import_job_task,
                        args=(job.id,),
                        daemon=False,
                    ).start()

            serializer = ImportJobSerializer(job)
            return success_response(data=serializer.data)
        except ImportJob.DoesNotExist:
            return error_response(
                message=f"Import job #{pk} not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )


class ImportErrorsDownloadView(APIView):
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
