from django.core.exceptions import PermissionDenied
from rest_framework import viewsets, permissions
from core.models.activity import Activity
from core.models.user import RoleChoices
from core.serializers.activity import ActivitySerializer
from core.permissions import IsActivityOwnerOrAdmin
from core.services.enquiry_service import schedule_enquiry_cache_refresh


class ActivityViewSet(viewsets.ModelViewSet):
    serializer_class = ActivitySerializer
    permission_classes = [permissions.IsAuthenticated, IsActivityOwnerOrAdmin]

    def get_queryset(self):
        queryset = Activity.objects.select_related('user', 'enquiry').order_by('-created_at')
        if getattr(self.request.user, 'role', None) == RoleChoices.SALES_REP:
            queryset = queryset.filter(enquiry__sales_rep=self.request.user)
        params = getattr(self.request, 'query_params', getattr(self.request, 'GET', {}))
        enquiry_id = params.get('enquiry') or params.get('enquiry_id')
        if enquiry_id and str(enquiry_id).isdigit():
            queryset = queryset.filter(enquiry_id=int(enquiry_id))
        return queryset

    def perform_create(self, serializer):
        enquiry = serializer.validated_data.get('enquiry')
        if (
            getattr(self.request.user, 'role', None) == RoleChoices.SALES_REP
            and enquiry
            and enquiry.sales_rep_id != self.request.user.id
        ):
            raise PermissionDenied("You do not have permission to log activities on another sales rep's enquiry.")
        serializer.save(user=self.request.user)
        schedule_enquiry_cache_refresh()

    def perform_update(self, serializer):
        serializer.save()
        schedule_enquiry_cache_refresh()

    def perform_destroy(self, instance):
        instance.delete()
        schedule_enquiry_cache_refresh()
