import hashlib
from django.core.cache import cache
from celery import current_app

class CacheService:
    DASHBOARD_CACHE_KEY = "dashboard_stats_data"
    SALES_REP_PERF_CACHE_PREFIX = "sales_rep_perf"
    ENQUIRY_COUNTS_CACHE_PREFIX = "enquiry_counts"
    FINANCIAL_YEARS_CACHE_KEY = "available_financial_years"
    ENQUIRIES_CACHE_PREFIX = "enquiries_list"
    ENQUIRIES_VERSION_KEY = "enquiries_cache_ver"
    DASHBOARD_VERSION_KEY = "dashboard_cache_ver"

    @staticmethod
    def get_enquiries_version():
        try:
            return cache.get_or_set(CacheService.ENQUIRIES_VERSION_KEY, 1, timeout=None)
        except Exception:
            return 1

    @staticmethod
    def get_dashboard_version():
        try:
            return cache.get_or_set(CacheService.DASHBOARD_VERSION_KEY, 1, timeout=None)
        except Exception:
            return 1

    @staticmethod
    def get_dashboard_stats(fy=None, user=None):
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
        ver = CacheService.get_dashboard_version()
        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == 'SALES_REP':
            user_scope = f"rep_{user.id}"
        else:
            user_scope = "global"
        fy_norm = fy if fy and str(fy).lower() != 'all' else 'all'
        key = f"{CacheService.DASHBOARD_CACHE_KEY}:v{ver}:{user_scope}:{fy_norm}"
        cache.set(key, data, timeout=timeout)

    @staticmethod
    def get_sales_rep_performance(fy=None, user=None):
        ver = CacheService.get_dashboard_version()
        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == 'SALES_REP':
            user_scope = f"rep_{user.id}"
        else:
            user_scope = "global"
        fy_norm = fy if fy and str(fy).lower() != 'all' else 'all'
        key = f"{CacheService.SALES_REP_PERF_CACHE_PREFIX}:v{ver}:{user_scope}:{fy_norm}"
        return cache.get(key)

    @staticmethod
    def make_sales_rep_perf_key(query_params, user=None):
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
            user_scope = "global"
        ver = CacheService.get_dashboard_version()
        return f"{CacheService.SALES_REP_PERF_CACHE_PREFIX}:v{ver}:{user_scope}:{params_hash}"

    @staticmethod
    def set_sales_rep_performance(data, fy=None, user=None, timeout=86400):
        ver = CacheService.get_dashboard_version()
        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == 'SALES_REP':
            user_scope = f"rep_{user.id}"
        else:
            user_scope = "global"
        fy_norm = fy if fy and str(fy).lower() != 'all' else 'all'
        key = f"{CacheService.SALES_REP_PERF_CACHE_PREFIX}:v{ver}:{user_scope}:{fy_norm}"
        cache.set(key, data, timeout=timeout)

    @staticmethod
    def get_enquiry_counts(fy=None, user=None):
        ver = CacheService.get_dashboard_version()
        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == 'SALES_REP':
            user_scope = f"rep_{user.id}"
        else:
            user_scope = "global"
        fy_norm = fy if fy and str(fy).lower() != 'all' else 'all'
        key = f"{CacheService.ENQUIRY_COUNTS_CACHE_PREFIX}:v{ver}:{user_scope}:{fy_norm}"
        return cache.get(key)

    @staticmethod
    def set_enquiry_counts(data, fy=None, user=None, timeout=86400):
        ver = CacheService.get_dashboard_version()
        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == 'SALES_REP':
            user_scope = f"rep_{user.id}"
        else:
            user_scope = "global"
        fy_norm = fy if fy and str(fy).lower() != 'all' else 'all'
        key = f"{CacheService.ENQUIRY_COUNTS_CACHE_PREFIX}:v{ver}:{user_scope}:{fy_norm}"
        cache.set(key, data, timeout=timeout)

    @staticmethod
    def get_available_financial_years():
        ver = CacheService.get_dashboard_version()
        key = f"{CacheService.FINANCIAL_YEARS_CACHE_KEY}:v{ver}"
        return cache.get(key)

    @staticmethod
    def set_available_financial_years(data, timeout=86400):
        ver = CacheService.get_dashboard_version()
        key = f"{CacheService.FINANCIAL_YEARS_CACHE_KEY}:v{ver}"
        cache.set(key, data, timeout=timeout)

    @staticmethod
    def make_enquiries_key(query_params, user=None):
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
        return cache.get(key)

    @staticmethod
    def set_enquiries(key, data, timeout=3600):
        cache.set(key, data, timeout=timeout)

    @staticmethod
    def invalidate_all_enquiries():
        try:
            cache.incr(CacheService.ENQUIRIES_VERSION_KEY)
        except Exception:
            try:
                cache.set(CacheService.ENQUIRIES_VERSION_KEY, 2, timeout=None)
            except Exception:
                pass

    @staticmethod
    def invalidate_dashboard():
        try:
            cache.incr(CacheService.DASHBOARD_VERSION_KEY)
        except Exception:
            try:
                cache.set(CacheService.DASHBOARD_VERSION_KEY, 2, timeout=None)
            except Exception:
                pass

    @staticmethod
    def invalidate_enquiry_dependencies():
        CacheService.invalidate_dashboard()
        CacheService.invalidate_all_enquiries()

    @staticmethod
    def refresh_enquiry_dependencies_async():
        current_app.send_task("core.tasks.cache_tasks.refresh_dashboard_cache")
