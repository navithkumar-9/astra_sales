import logging
from celery import shared_task
from core.services.cache_service import CacheService
from core.services.dashboard_service import DashboardService

logger = logging.getLogger(__name__)


@shared_task
def refresh_dashboard_cache():
    """Background task to recalculate and refresh dashboard stats cache."""
    try:
        data = DashboardService.calculate_stats()
        CacheService.set_dashboard_stats(data)
    except Exception:
        logger.exception("Error refreshing dashboard cache")
