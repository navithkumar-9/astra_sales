from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from core.models.user import RoleChoices
from core.services.cache_service import CacheService
from core.services.dashboard_service import DashboardService


class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        fy = request.query_params.get('financial_year')
        # Cache-Aside Pattern with user-scoped FY key
        data = CacheService.get_dashboard_stats(fy, user=request.user)
        if not data:
            data = DashboardService.calculate_stats(financial_year=fy, user=request.user)
            CacheService.set_dashboard_stats(data, fy, user=request.user)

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
        return Response(
            {
                "success": True,
                "data": DashboardService.calculate_sales_rep_performance(
                    financial_year=fy, user=request.user
                ),
            }
        )
