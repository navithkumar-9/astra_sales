from rest_framework.pagination import PageNumberPagination
from core.response import success_response


class CustomPagination(PageNumberPagination):

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 1000

    def paginate_queryset(self, queryset, request, view=None):
        all_param = request.query_params.get("all", "").strip().lower()
        pagination_param = request.query_params.get("pagination", "").strip().lower()
        if all_param in ("true", "1") or pagination_param in ("none", "false", "0"):
            return None
        return super().paginate_queryset(queryset, request, view)

    def get_paginated_response(self, data):
        return success_response(
            data={
                "count": self.page.paginator.count,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "results": data,
            },
            message="Paginated list retrieved successfully."
        )
