from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from core.metrics import register_collectors
from core.views.auth_views import LoginView, LogoutView
from core.views.user_views import UserListView, UserDetailView, ProfileView
from core.views.master_data_views import (
    SBUViewSet,
    DivisionViewSet,
    FGViewSet,
    RFQViewSet,
    CustomerViewSet,
    MailViewSet,
    MailCCViewSet,
    OfficialHolidayViewSet,
    FinancialYearView,
)
from core.views.enquiry_views import EnquiryViewSet
from core.views.activity_views import ActivityViewSet
from core.views.export_views import ExportJobAPIView, ExportJobDetailAPIView, ExportJobDownloadAPIView
from core.views.import_views import (
    TemplateDownloadView,
    ImportUploadView,
    ImportStatusView,
    ImportErrorsDownloadView,
)
from core.views.email_views import (
    EmailTemplateViewSet,
    EmailCampaignViewSet,
    EmailLogViewSet,
    EmailAnalyticsView,
)
from core.views.dashboard_views import DashboardStatsView, SalesRepPerformanceView

register_collectors()

router = DefaultRouter()
router.register('sbus', SBUViewSet, basename='sbu')
router.register('divisions', DivisionViewSet, basename='division')
router.register('fgs', FGViewSet, basename='fg')
router.register('rfqs', RFQViewSet, basename='rfq')
router.register('customers', CustomerViewSet, basename='customer')
router.register('mails', MailViewSet, basename='mail')
router.register('mail-ccs', MailCCViewSet, basename='mail-cc')
router.register('official-holidays', OfficialHolidayViewSet, basename='official-holiday')
router.register('enquiries', EnquiryViewSet, basename='enquiry')
router.register('activities', ActivityViewSet, basename='activity')
router.register('email-templates', EmailTemplateViewSet, basename='email-template')
router.register('email-campaigns', EmailCampaignViewSet, basename='email-campaign')
router.register('email-logs', EmailLogViewSet, basename='email-log')

urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('auth/login/', LoginView.as_view(), name='auth_login'),
    path('auth/logout/', LogoutView.as_view(), name='auth_logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('users/', UserListView.as_view(), name='users_list_create'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='users_detail'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('dashboard/', DashboardStatsView.as_view(), name='dashboard_stats_root'),
    path('dashboard/stats/', DashboardStatsView.as_view(), name='dashboard_stats'),
    path('dashboard/sales-rep-performance/', SalesRepPerformanceView.as_view(), name='sales_rep_performance'),
    path('email-analytics/', EmailAnalyticsView.as_view(), name='email_analytics'),
    path('financial-years/', FinancialYearView.as_view(), name='financial_years'),
    path('exports/', ExportJobAPIView.as_view(), name='exports_list_create'),
    path('exports/<int:pk>/', ExportJobDetailAPIView.as_view(), name='exports_detail'),
    path('exports/<int:pk>/download/', ExportJobDownloadAPIView.as_view(), name='exports_download'),
    path('imports/template/', TemplateDownloadView.as_view(), name='imports_template'),
    path('imports/upload/', ImportUploadView.as_view(), name='imports_upload'),
    path('imports/<int:pk>/status/', ImportStatusView.as_view(), name='imports_status'),
    path('imports/<int:pk>/errors/', ImportErrorsDownloadView.as_view(), name='imports_errors'),
    path('', include(router.urls)),
]
