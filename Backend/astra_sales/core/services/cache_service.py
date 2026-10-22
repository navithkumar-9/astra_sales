import hashlib
from django.core.cache import cache
from celery import current_app


class CacheService:
    DASHBOARD_CACHE_KEY = "dashboard_stats_data"
    ENQUIRIES_CACHE_PREFIX = "enquiries_list"
    ENQUIRIES_VERSION_KEY = "enquiries_cache_ver"
    DASHBOARD_VERSION_KEY = "dashboard_cache_ver"

    @staticmethod
    def get_enquiries_version():
        """Retrieve current version for enquiry list caches."""
        try:
            return cache.get_or_set(CacheService.ENQUIRIES_VERSION_KEY, 1, timeout=None)
        except Exception:
            return 1

    @staticmethod
    def get_dashboard_version():
        """Retrieve current version for dashboard cache."""
        try:
            return cache.get_or_set(CacheService.DASHBOARD_VERSION_KEY, 1, timeout=None)
        except Exception:
            return 1

    @staticmethod
    def get_dashboard_stats(fy=None, user=None):
        """Retrieve dashboard stats from cache using versioned key scoped by role/user."""
        ver = CacheService.get_dashboard_version()
        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == 'SALES_REP':
            user_scope = f"rep_{user.id}"
        else:
            user_scope = "global"
        fy_norm = fy if fy and str(fy).lower() != 'all' else 'all'
        key = f"{CacheService.DASHBOARD_CACHE_KEY}:v{ver}:{user_scope}:{fy_norm}"
        return cache.get(key)

    @staticmethod
    def set_dashboard_stats(data, fy=None, user=None, timeout=86400):
        """Set dashboard stats in cache using versioned key scoped by role/user."""
        ver = CacheService.get_dashboard_version()
        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == 'SALES_REP':
            user_scope = f"rep_{user.id}"
        else:
            user_scope = "global"
        fy_norm = fy if fy and str(fy).lower() != 'all' else 'all'
        key = f"{CacheService.DASHBOARD_CACHE_KEY}:v{ver}:{user_scope}:{fy_norm}"
        cache.set(key, data, timeout=timeout)

    @staticmethod
    def make_enquiries_key(query_params, user=None):
        """Generate a deterministic cache key including cache version and user scope."""
        params_dict = {}
        for key in query_params:
            val = query_params.getlist(key)
            params_dict[key] = tuple(sorted(val)) if len(val) > 1 else val[0]
            
        sorted_items = sorted(params_dict.items())
        params_str = str(sorted_items)
        params_hash = hashlib.md5(params_str.encode('utf-8')).hexdigest()

        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == 'SALES_REP':
            user_scope = f"rep_{user.id}"
        else:
            user_scope = "all"

        ver = CacheService.get_enquiries_version()
        return f"{CacheService.ENQUIRIES_CACHE_PREFIX}:v{ver}:{user_scope}:{params_hash}"

    @staticmethod
    def get_enquiries(key):
        """Retrieve enquiries list from cache."""
        return cache.get(key)

    @staticmethod
    def set_enquiries(key, data, timeout=3600):
        """Set enquiries list in cache."""
        cache.set(key, data, timeout=timeout)

    @staticmethod
    def invalidate_all_enquiries():
        """
        Invalidate all cached enquiry lists in O(1) time complexity.
        Increments the version counter. Never blocks Redis with KEYS * and NEVER flushes DB.
        """
        try:
            cache.incr(CacheService.ENQUIRIES_VERSION_KEY)
        except Exception:
            try:
                cache.set(CacheService.ENQUIRIES_VERSION_KEY, 2, timeout=None)
            except Exception:
                pass

    @staticmethod
    def invalidate_dashboard():
        """
        Invalidate dashboard cache in O(1) time complexity.
        """
        try:
            cache.incr(CacheService.DASHBOARD_VERSION_KEY)
        except Exception:
            try:
                cache.set(CacheService.DASHBOARD_VERSION_KEY, 2, timeout=None)
            except Exception:
                pass

    @staticmethod
    def invalidate_enquiry_dependencies():
        """Invalidate caches whose data can change when enquiry-related records change."""
        CacheService.invalidate_dashboard()
        CacheService.invalidate_all_enquiries()

    @staticmethod
    def refresh_enquiry_dependencies_async():
        """Refresh dashboard cache in the background after invalidation."""
        current_app.send_task("core.tasks.cache_tasks.refresh_dashboard_cache")
