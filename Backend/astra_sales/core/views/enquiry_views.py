from django.db.models import Q, Count
from rest_framework import permissions, filters
from rest_framework.response import Response
from rest_framework.decorators import action
from core.response import success_response
from core.views.master_data_views import BaseModelViewSet
from core.models.enquiry import Enquiry
from core.models.customer import Customer
from core.models.division import Division
from core.models.sbu import SBU
from core.models.user import User, RoleChoices
from core.serializers.enquiry import (
    EnquirySerializer,
    EnquiryListSerializer,
    EnquiryReadSerializer,
)
from core.permissions import CanEditEnquiry
from core.services.cache_service import CacheService
from core.services.enquiry_service import EnquiryService, refresh_enquiry_caches_after_commit
from core.services.financial_year_service import FinancialYearService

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
        queryset = Enquiry.objects.all()
        user = getattr(self.request, 'user', None)
        if user and getattr(user, 'role', None) == RoleChoices.SALES_REP:
            queryset = queryset.filter(sales_rep=user)

        action_name = getattr(self, "action", "list")
        if action_name == "filter_options":
            return queryset

        queryset = queryset.select_related(*ENQUIRY_SELECT_RELATED).order_by("-created_at")
        if action_name == "list":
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
        queryset = EnquiryService.apply_filters(queryset, params, apply_default_fy=True, user=self.request.user)

        if params.get("search"):
            return queryset.distinct()
        return queryset

    @action(detail=False, methods=["get"], url_path="filter-options")
    def filter_options(self, request):
        params = request.query_params
        base_qs = self.get_queryset()

        search_val = params.get("search", "").strip()
        search_scope = params.get("search_scope", "").strip()
        if search_val:
            if search_scope == "sales_rep_performance":
                base_qs = base_qs.filter(
                    Q(sales_rep__name__icontains=search_val)
                    | Q(sales_rep__username__icontains=search_val)
                    | Q(customer__name__icontains=search_val)
                    | Q(project_number__icontains=search_val)
                    | Q(project_name__icontains=search_val)
                    | Q(rfq_no__icontains=search_val)
                )
            else:
                base_qs = filters.SearchFilter().filter_queryset(request, base_qs, self)

        common_qs = EnquiryService.apply_filters(
            base_qs,
            params,
            exclude_fields={"customer", "sales_rep", "division", "sbu"},
            apply_default_fy=True,
            user=request.user,
        )

        qs_customer = EnquiryService.apply_filters(
            common_qs, params, exclude_fields={"customer"}, apply_default_fy=False, user=request.user
        )
        qs_sales_rep = EnquiryService.apply_filters(
            common_qs, params, exclude_fields={"sales_rep"}, apply_default_fy=False, user=request.user
        )
        qs_division = EnquiryService.apply_filters(
            common_qs, params, exclude_fields={"division"}, apply_default_fy=False, user=request.user
        )
        qs_sbu = EnquiryService.apply_filters(
            common_qs, params, exclude_fields={"sbu"}, apply_default_fy=False, user=request.user
        )

        customers = list(
            Customer.objects.filter(
                id__in=qs_customer.order_by().values_list("customer_id", flat=True).distinct()
            )
            .order_by("name")
            .values("id", "name")
        )

        include_empty_reps = params.get("include_empty_reps", "").strip().lower() == "true"
        has_specific_filters = any(
            params.get(k, "").strip()
            for k in (
                "customer", "division", "sbu", "search",
                "rfq_date_from", "rfq_date_to", "start_date", "end_date",
                "fg_part_no", "aging_min", "aging_max",
            )
        )
        if include_empty_reps and not has_specific_filters:
            reps_qs = User.objects.filter(role=RoleChoices.SALES_REP)
            if getattr(request.user, "role", None) == RoleChoices.SALES_REP:
                reps_qs = reps_qs.filter(id=request.user.id)
            sales_reps = list(reps_qs.order_by("name", "username").values("id", "name", "username"))
        else:
            sales_reps = list(
                User.objects.filter(
                    id__in=qs_sales_rep.order_by().values_list("sales_rep_id", flat=True).distinct()
                )
                .order_by("name", "username")
                .values("id", "name", "username")
            )

        divisions = list(
            Division.objects.filter(
                id__in=qs_division.order_by().values_list("division_id", flat=True).distinct()
            )
            .order_by("name")
            .values("id", "name")
        )
        sbus = list(
            SBU.objects.filter(
                id__in=qs_sbu.order_by().values_list("sbu_id", flat=True).distinct()
            )
            .order_by("name")
            .values("id", "name")
        )

        return success_response(
            data={
                "customers": customers,
                "sales_reps": sales_reps,
                "divisions": divisions,
                "sbus": sbus,
            },
            message="Filter options retrieved successfully.",
        )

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
