import logging
import threading
from django.conf import settings
from django.core.cache import cache
from django.db.models import ProtectedError
from rest_framework import viewsets, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from core.response import success_response

from core.permissions import IsAdminOrReadOnly
from core.models.user import RoleChoices
from core.models.sbu import SBU
from core.models.division import Division
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.customer import Customer
from core.models.mail import Mail
from core.models.mail_cc import MailCC
from core.models.official_holiday import OfficialHoliday
from core.serializers.master_data import (
    SBUSerializer,
    DivisionSerializer,
    FGSerializer,
    RFQSerializer,
    CustomerSerializer,
    MailSerializer,
    MailCCSerializer,
    OfficialHolidaySerializer,
)
from core.services.enquiry_service import refresh_enquiry_caches_after_commit
from core.services.financial_year_service import FinancialYearService
from core.tasks.mail_tasks import (
    send_mail_all_task,
    execute_send_mail_all_task,
    MAIL_COOLDOWN_CACHE_KEY,
    MAIL_COOLDOWN_SECONDS,
)

logger = logging.getLogger(__name__)


class BaseModelViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    ordering = ["-created_at"]
    ordering_fields = ["id", "created_at", "updated_at"]

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return success_response(data=serializer.data, message="List retrieved successfully.")

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "success": False,
                    "error": "This record is in use and cannot be deleted.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    def perform_create(self, serializer):
        serializer.save()
        refresh_enquiry_caches_after_commit()

    def perform_update(self, serializer):
        serializer.save()
        refresh_enquiry_caches_after_commit()

    def perform_destroy(self, instance):
        instance.delete()
        refresh_enquiry_caches_after_commit()


class SBUViewSet(BaseModelViewSet):
    queryset = SBU.objects.all().order_by("name")
    serializer_class = SBUSerializer
    search_fields = ["name"]
    ordering = ["name"]
    ordering_fields = BaseModelViewSet.ordering_fields + ["name"]


class DivisionViewSet(BaseModelViewSet):
    queryset = Division.objects.all().order_by("name")
    serializer_class = DivisionSerializer
    search_fields = ["name"]
    ordering = ["name"]
    ordering_fields = BaseModelViewSet.ordering_fields + ["name"]


class FGViewSet(BaseModelViewSet):
    queryset = FG.objects.all().order_by("fg_type")
    serializer_class = FGSerializer
    search_fields = ["fg_type"]
    ordering = ["fg_type"]
    ordering_fields = BaseModelViewSet.ordering_fields + ["fg_type"]


class RFQViewSet(BaseModelViewSet):
    queryset = RFQ.objects.all().order_by("name")
    serializer_class = RFQSerializer
    search_fields = ["name"]
    ordering = ["name"]
    ordering_fields = BaseModelViewSet.ordering_fields + ["name"]


class CustomerViewSet(BaseModelViewSet):
    queryset = Customer.objects.all().order_by("name")
    serializer_class = CustomerSerializer
    search_fields = ["name"]
    ordering = ["name"]
    ordering_fields = BaseModelViewSet.ordering_fields + ["name"]


class MailViewSet(BaseModelViewSet):
    queryset = Mail.objects.all()
    serializer_class = MailSerializer
    search_fields = ["email"]
    ordering_fields = BaseModelViewSet.ordering_fields + ["email"]

    def get_permissions(self):
        if self.action == "mail_all":
            return [IsAuthenticated()]
        return super().get_permissions()

    @action(detail=False, methods=["post"], url_path="mail-all")
    def mail_all(self, request):
        if request.user.role not in (
            RoleChoices.SUPERADMIN,
            RoleChoices.ADMIN,
            RoleChoices.RFQ_TRACKER,
            RoleChoices.SALES_REP,
        ):
            return Response(
                {
                    "success": False,
                    "error": "You do not have permission to trigger this action.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        acquired = cache.add(MAIL_COOLDOWN_CACHE_KEY, True, timeout=MAIL_COOLDOWN_SECONDS)
        if not acquired:
            return Response(
                {
                    "success": False,
                    "error": "A mail report was recently triggered. Please wait 60 seconds before trying again.",
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        financial_year = request.data.get("financial_year") or request.query_params.get("financial_year")

        if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
            send_mail_all_task.delay(triggered_by_id=request.user.id, financial_year=financial_year)
        else:
            threading.Thread(
                target=execute_send_mail_all_task,
                kwargs={"triggered_by_id": request.user.id, "financial_year": financial_year},
                daemon=False,
            ).start()

        return Response(
            {
                "success": True,
                "message": "Mail report successfully triggered in the background.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class MailCCViewSet(BaseModelViewSet):
    queryset = MailCC.objects.all()
    serializer_class = MailCCSerializer
    search_fields = ["email"]
    ordering_fields = BaseModelViewSet.ordering_fields + ["email"]


class OfficialHolidayViewSet(BaseModelViewSet):
    queryset = OfficialHoliday.objects.all().order_by("date")
    serializer_class = OfficialHolidaySerializer
    search_fields = ["name"]
    ordering = ["date"]
    ordering_fields = BaseModelViewSet.ordering_fields + ["name", "date"]


class FinancialYearView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "success": True,
            "data": {
                "current": FinancialYearService.get_current_fy_code(),
                "financial_years": FinancialYearService.get_available_financial_years(),
            }
        })
