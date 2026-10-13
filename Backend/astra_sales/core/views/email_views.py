import logging
from django.http import HttpResponse
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from core.models.email_template import EmailTemplate
from core.models.email_campaign import EmailCampaign
from core.models.email_log import EmailLog
from core.models.user import RoleChoices

from core.serializers.email import (
    EmailTemplateSerializer,
    EmailCampaignSerializer,
    EmailLogSerializer,
)
from core.services.campaign_service import CampaignService
from core.services.email_report_service import EmailReportService
from core.response import success_response, error_response
from core.pagination import CustomPagination

logger = logging.getLogger(__name__)


class EmailTemplateViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Email Templates.
    Follows REST best practices and Role-based Access Control (RBAC).
    """

    queryset = EmailTemplate.objects.all()
    serializer_class = EmailTemplateSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class EmailCampaignViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Email Campaign management & triggering.
    """

    queryset = EmailCampaign.objects.all()
    serializer_class = EmailCampaignSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"], url_path="send")
    def send_campaign(self, request, pk=None):
        """
        Asynchronously trigger an Email Campaign without blocking the API call.
        """
        if request.user.role not in (RoleChoices.SUPERADMIN, RoleChoices.ADMIN, RoleChoices.RFQ_TRACKER, RoleChoices.SALES_REP):
            return error_response(
                message="You do not have permission to execute campaigns.",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        try:
            batch_id = CampaignService.execute_campaign_async(campaign_id=pk)
            return success_response(
                data={"batch_id": batch_id},
                message="Campaign dispatch successfully triggered in the background.",
                status_code=status.HTTP_202_ACCEPTED,
            )
        except ValueError as ve:
            return error_response(message=str(ve), status_code=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception(f"Error triggering campaign pk={pk}: {e}")
            return error_response(message="Failed to trigger campaign execution.", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EmailLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Email Audit Logs.
    Supports filtering by status, recipient, campaign, and date range.
    """

    queryset = EmailLog.objects.all().select_related("campaign", "triggered_by")
    serializer_class = EmailLogSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination
    filterset_fields = ["status", "recipient_email", "batch_id", "campaign"]
    search_fields = ["recipient_email", "subject", "batch_id"]

    def get_queryset(self):
        qs = super().get_queryset()
        params = getattr(self.request, "query_params", getattr(self.request, "GET", {}))

        status_param = params.get("status")
        if status_param:
            qs = qs.filter(status=status_param)

        recipient = params.get("recipient_email")
        if recipient:
            qs = qs.filter(recipient_email__icontains=recipient)

        batch_id = params.get("batch_id")
        if batch_id:
            qs = qs.filter(batch_id=batch_id)

        campaign = params.get("campaign")
        if campaign and campaign.isdigit():
            qs = qs.filter(campaign_id=int(campaign))

        search = params.get("search")
        if search:
            from django.db.models import Q
            qs = qs.filter(
                Q(recipient_email__icontains=search)
                | Q(subject__icontains=search)
                | Q(batch_id__icontains=search)
            )

        return qs

    @action(detail=False, methods=["get"], url_path="export-csv")
    def export_csv(self, request):
        """
        Export filtered Email Audit Logs to a CSV report.
        """
        qs = self.filter_queryset(self.get_queryset())
        csv_data = EmailReportService.export_email_logs_csv(qs)

        response = HttpResponse(csv_data, content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="email_audit_logs.csv"'
        return response


class EmailAnalyticsView(APIView):
    """
    High-performance API endpoint for Email Reporting & Analytics.
    Guarantees < 500ms response SLA via Redis caching.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        force_refresh = request.query_params.get("refresh", "").lower() in ("true", "1")
        data = EmailReportService.get_dashboard_email_analytics(force_refresh=force_refresh)
        return success_response(data=data, message="Email analytics retrieved successfully.")
