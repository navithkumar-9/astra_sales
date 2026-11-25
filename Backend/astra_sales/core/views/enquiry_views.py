from django.db.models import Q
from rest_framework import permissions, filters
from rest_framework.response import Response
from rest_framework.decorators import action
from core.response import success_response
from core.views.master_data_views import BaseModelViewSet
from core.models.enquiry import Enquiry
from core.models.user import RoleChoices
from core.serializers.enquiry import (
    EnquirySerializer,
    EnquiryListSerializer,
    EnquiryReadSerializer,
)
from core.permissions import CanEditEnquiry
from core.services.cache_service import CacheService
from core.services.enquiry_service import EnquiryService, refresh_enquiry_caches_after_commit
from core.services.financial_year_service import FinancialYearService
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q

ENQUIRY_SELECT_RELATED = (
    "customer",
    "sbu",
    "division",
    "rfq_type",
    "fg_type",
    "sales_rep",
)


class EnquiryViewSet(BaseModelViewSet):
    queryset = Enquiry.objects.all().order_by("-created_at")
    permission_classes = [permissions.IsAuthenticated, CanEditEnquiry]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["project_number", "project_name", "rfq_no", "fg_details__fg_part_no"]
    ordering_fields = [
        "project_number",
        "project_name",
        "rfq_date",
        "rfq_no",
        "customer__name",
        "division__name",
        "ed_of_engg",
        "ed_of_costing",
        "ed_of_sales",
        "status",
        "enquiry_aging",
        "quote_submission_aging",
        "created_at",
    ]

    def get_queryset(self):
        queryset = Enquiry.objects.select_related(*ENQUIRY_SELECT_RELATED).order_by(
            "-created_at"
        )
        user = getattr(self.request, 'user', None)
        if user and getattr(user, 'role', None) == RoleChoices.SALES_REP:
            queryset = queryset.filter(sales_rep=user)

        if getattr(self, "action", "list") == "list":
            return queryset.prefetch_related("fg_details")
        return queryset.prefetch_related(
            "fg_details",
            "audit_logs",
            "audit_logs__user",
            "activities",
            "activities__user",
        )

    def filter_queryset(self, queryset):
        if getattr(self, "action", None) != "list":
            return queryset
        queryset = super().filter_queryset(queryset)
        params = self.request.query_params

        status = params.get("status", "").strip()
        is_budgetary = params.get("is_budgetary", "").strip().lower()
        is_pipeline = params.get("is_pipeline", "").strip().lower()

        if is_budgetary == "true" or status == "Budgetary Quote":
            budgetary_statuses = [
                "Quote Submitted",
                "Open - L1",
                "Won",
                "Lost",
                "Quote Regretted",
                "Regretted",
                "On Hold",
                "Budgetary Quote",
            ]
            if status and status != "Budgetary Quote":
                queryset = queryset.filter(
                    Q(rfq_type__name__icontains="Budget") | Q(status="Budgetary Quote"),
                    status=status,
                )
            else:
                queryset = queryset.filter(
                    Q(rfq_type__name__icontains="Budget", status__in=budgetary_statuses) | Q(status="Budgetary Quote")
                )
        elif status == "Regretted":
            queryset = queryset.filter(status__in=["Regretted", "Quote Regretted"])
        elif status:
            queryset = queryset.filter(status=status)
        elif is_pipeline == "true":
            queryset = queryset.filter(
                status__in=[
                    "Pending with Engg",
                    "Pending with Costing",
                    "Pending with Sales",
                    "Sales to Quote",
                    "Quote Submitted",
                ]
            )

        rfq_no = params.get("rfq_no", "").strip()
        if rfq_no:
            queryset = queryset.filter(rfq_no__icontains=rfq_no)

        project_name = params.get("project_name", "").strip()
        if project_name:
            queryset = queryset.filter(project_name__icontains=project_name)

        for fk_field in ["customer", "sales_rep", "division", "sbu"]:
            val = params.get(fk_field, "").strip()
            if val and val.isdigit():
                queryset = queryset.filter(**{f"{fk_field}_id": int(val)})

        rfq_type = params.get("rfq_type", "").strip()
        if rfq_type:
            if rfq_type.isdigit():
                queryset = queryset.filter(rfq_type_id=int(rfq_type))
            else:
                queryset = queryset.filter(rfq_type__name__icontains=rfq_type)

        rfq_due_date = params.get("rfq_due_date", "").strip()
        if rfq_due_date:
            queryset = queryset.filter(rfq_due_date=rfq_due_date)

        fg_part_no = params.get("fg_part_no", "").strip()
        if fg_part_no:
            queryset = queryset.filter(fg_details__fg_part_no__icontains=fg_part_no).distinct()

        rfq_date_from = params.get("rfq_date_from", "").strip()
        if rfq_date_from:
            queryset = queryset.filter(rfq_date__gte=rfq_date_from)

        rfq_date_to = params.get("rfq_date_to", "").strip()
        if rfq_date_to:
            queryset = queryset.filter(rfq_date__lte=rfq_date_to)

        financial_year = params.get("financial_year", "").strip()

        if not rfq_date_from and not rfq_date_to:
            if financial_year:
                if financial_year.lower() != "all":
                    queryset = FinancialYearService.apply_fy_filter(queryset, financial_year)
            elif params.get("all_years", "").strip().lower() != "true":
                queryset = FinancialYearService.apply_fy_filter(
                    queryset, FinancialYearService.get_current_fy_code()
                )

        aging_type = params.get(
            "aging_type", "enquiry_aging"
        ).strip()
        if aging_type in ["enquiry_aging", "quote_submission_aging"]:
            aging_min = params.get("aging_min", "").strip()
            if aging_min and aging_min.isdigit():
                queryset = queryset.filter(**{f"{aging_type}__gte": int(aging_min)})

            aging_max = params.get("aging_max", "").strip()
            if aging_max and aging_max.isdigit():
                queryset = queryset.filter(**{f"{aging_type}__lte": int(aging_max)})

        quoted_over_90 = params.get("quoted_over_90", "").strip()
        if quoted_over_90.lower() == "true":

            date_90_days_ago = timezone.now().date() - timedelta(days=90)
            queryset = queryset.filter(
                status="Quote Submitted", quote_date__lte=date_90_days_ago
            )
        if params.get("search") or params.get("fg_part_no"):
            return queryset.distinct()
        return queryset

    def get_serializer_class(self):
        if self.action == "list":
            return EnquiryListSerializer
        if self.action == "retrieve":
            return EnquiryReadSerializer
        return EnquirySerializer

    def perform_create(self, serializer):
        serializer.save()

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()
        refresh_enquiry_caches_after_commit()

    def list(self, request, *args, **kwargs):
        cache_key = CacheService.make_enquiries_key(request.query_params, user=request.user)
        cached_data = CacheService.get_enquiries(cache_key)
        if cached_data is not None:
            return Response(cached_data)

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            response = self.get_paginated_response(serializer.data)
            CacheService.set_enquiries(cache_key, response.data)
            return response

        serializer = self.get_serializer(queryset, many=True)
        response = success_response(data=serializer.data, message="Enquiries retrieved successfully.")
        CacheService.set_enquiries(cache_key, response.data)
        return response

    @action(detail=False, methods=["get"], url_path="next-project-number")
    def next_project_number(self, request):
        latest = Enquiry.objects.order_by("-id").first()
        prev_num = latest.project_number if latest else "None (First Enquiry)"
        next_num = EnquiryService.generate_next_project_number()
        return success_response(
            data={
                "next_project_number": next_num,
                "previous_project_number": prev_num,
            },
            message="Next project number generated successfully.",
        )

    @action(detail=False, methods=["get"], url_path="counts")
    def counts(self, request):
        params = getattr(request, 'query_params', getattr(request, 'GET', {}))
        fy = params.get("financial_year", "").strip()
        if not fy and params.get("all_years", "").strip().lower() != "true":
            fy = FinancialYearService.get_current_fy_code()
        fy_key = fy.strip() if fy and fy.lower() != "all" else "all"

        cached_data = CacheService.get_enquiry_counts(fy_key, user=request.user)
        if cached_data is not None:
            return success_response(data=cached_data, message="Enquiry counts retrieved successfully.")

        qs = Enquiry.objects.all()
        if request.user.role == RoleChoices.SALES_REP:
            qs = qs.filter(sales_rep=request.user)

        if fy_key != "all":
            qs = FinancialYearService.apply_fy_filter(qs, fy_key)

        budgetary_statuses = [
            'Quote Submitted', 'Open - L1', 'Won', 'Lost', 
            'Quote Regretted', 'Regretted', 'On Hold', 'Budgetary Quote'
        ]
        budgetary_filter = Q(rfq_type__name__icontains='Budget', status__in=budgetary_statuses) | Q(status='Budgetary Quote')

        counts = qs.aggregate(
            open_l1=Count('id', filter=Q(status='Open - L1')),
            won=Count('id', filter=Q(status='Won')),
            regretted=Count('id', filter=Q(status__in=['Regretted', 'Quote Regretted'])),
            lost=Count('id', filter=Q(status='Lost')),
            hold=Count('id', filter=Q(status='On Hold')),
            quote_submitted=Count('id', filter=Q(status='Quote Submitted')),
            budgetary=Count('id', filter=budgetary_filter),
        )

        data = {
            "openL1Count": counts["open_l1"],
            "wonCount": counts["won"],
            "regrettedCount": counts["regretted"],
            "lostCount": counts["lost"],
            "holdCount": counts["hold"],
            "quoteSubmittedCount": counts["quote_submitted"],
            "budgetaryQuoteCount": counts["budgetary"],
        }
        CacheService.set_enquiry_counts(data, fy_key, user=request.user)
        return success_response(data=data, message="Enquiry counts retrieved successfully.")
