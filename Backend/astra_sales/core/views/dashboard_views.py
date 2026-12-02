from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from django.core.cache import cache
from core.models.user import RoleChoices
from core.services.cache_service import CacheService
from core.services.dashboard_service import DashboardService

class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        force_refresh = request.query_params.get('refresh', '').lower() in ('true', '1')
        fy = request.query_params.get('financial_year')
        fy_key = fy.strip() if fy and fy.strip().lower() != 'all' else 'all'

        if force_refresh:
            CacheService.invalidate_dashboard()
            data = None
        else:
            data = CacheService.get_dashboard_stats(fy_key, user=request.user)

        if not data:
            data = DashboardService.calculate_stats(financial_year=fy_key, user=request.user)
            CacheService.set_dashboard_stats(data, fy_key, user=request.user)

        return Response({"success": True, "data": data})

class SalesRepPerformanceView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    allowed_roles = {
        RoleChoices.SUPERADMIN,
        RoleChoices.ADMIN,
        RoleChoices.RFQ_TRACKER,
        RoleChoices.SALES_REP,
    }

    def get(self, request):
        if request.user.role not in self.allowed_roles:
            return Response(
                {
                    "success": False,
                    "error": "You do not have permission to view sales representative performance.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        fy = request.query_params.get('financial_year')
        fy_key = fy.strip() if fy and fy.strip().lower() != 'all' else 'all'

        filters = {}
        for param in [
            'start_date', 'end_date', 'rfq_date_from', 'rfq_date_to',
            'sales_rep', 'sales_rep_id', 'customer', 'customer_id',
            'sbu', 'sbu_id', 'division', 'division_id', 'search',
            'fg_part_no', 'aging_type', 'aging_min', 'aging_max',
        ]:
            val = request.query_params.get(param)
            if val and str(val).strip():
                filters[param] = str(val).strip()

        force_refresh = request.query_params.get('refresh', '').lower() in ('true', '1')

        if not filters:
            if force_refresh:
                data = None
            else:
                data = CacheService.get_sales_rep_performance(fy_key, user=request.user)

            if not data:
                data = DashboardService.calculate_sales_rep_performance(
                    financial_year=fy_key, user=request.user
                )
                CacheService.set_sales_rep_performance(data, fy_key, user=request.user)
        else:
            cache_key = CacheService.make_sales_rep_perf_key(request.query_params, user=request.user)
            data = None if force_refresh else cache.get(cache_key)
            if not data:
                data = DashboardService.calculate_sales_rep_performance(
                    financial_year=fy_key, user=request.user, filters=filters
                )
                cache.set(cache_key, data, timeout=600)

        return Response({"success": True, "data": data})
