import hashlib
import time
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
    def _get_version(version_key: str) -> int:
        try:
            return cache.get_or_set(version_key, 1, timeout=None)
        except Exception:
            return 1

    @staticmethod
    def _bump_version(version_key: str) -> None:
        try:
            cache.incr(version_key)
        except Exception:
            try:
                # Use millisecond epoch fallback so evicted/restarted Redis never collides with stale v2 keys.
                cache.set(version_key, max(2, int(time.time() * 1000)), timeout=None)
            except Exception:
                pass

    @staticmethod
    def _get_user_scope(user=None, default_scope: str = "global") -> str:
        if user and getattr(user, "is_authenticated", False) and getattr(user, "role", "") == "SALES_REP":
            return f"rep_{user.id}"
        return default_scope

    @staticmethod
    def _normalize_fy(fy=None) -> str:
        return str(fy).strip() if fy and str(fy).lower() != "all" else "all"

    @staticmethod
    def _hash_query_params(query_params) -> str:
        params_dict = {}
        for key in query_params:
            val = query_params.getlist(key) if hasattr(query_params, "getlist") else [query_params[key]]
            params_dict[key] = tuple(sorted(val)) if len(val) > 1 else val[0]
        sorted_items = sorted(params_dict.items())
        return hashlib.md5(str(sorted_items).encode("utf-8")).hexdigest()

    @classmethod
    def get_enquiries_version(cls) -> int:
        return cls._get_version(cls.ENQUIRIES_VERSION_KEY)

    @classmethod
    def get_dashboard_version(cls) -> int:
        return cls._get_version(cls.DASHBOARD_VERSION_KEY)

    @classmethod
    def _build_dashboard_key(cls, prefix: str, fy=None, user=None) -> str:
        ver = cls.get_dashboard_version()
        user_scope = cls._get_user_scope(user, default_scope="global")
        return f"{prefix}:v{ver}:{user_scope}:{cls._normalize_fy(fy)}"

    @classmethod
    def get_dashboard_stats(cls, fy=None, user=None):
        return cache.get(cls._build_dashboard_key(cls.DASHBOARD_CACHE_KEY, fy=fy, user=user))

    @classmethod
    def set_dashboard_stats(cls, data, fy=None, user=None, timeout=86400):
        cache.set(cls._build_dashboard_key(cls.DASHBOARD_CACHE_KEY, fy=fy, user=user), data, timeout=timeout)

    @classmethod
    def get_sales_rep_performance(cls, fy=None, user=None):
        return cache.get(cls._build_dashboard_key(cls.SALES_REP_PERF_CACHE_PREFIX, fy=fy, user=user))

    @classmethod
    def make_sales_rep_perf_key(cls, query_params, user=None) -> str:
        ver = cls.get_dashboard_version()
        user_scope = cls._get_user_scope(user, default_scope="global")
        return f"{cls.SALES_REP_PERF_CACHE_PREFIX}:v{ver}:{user_scope}:{cls._hash_query_params(query_params)}"

    @classmethod
    def set_sales_rep_performance(cls, data, fy=None, user=None, timeout=86400):
        cache.set(cls._build_dashboard_key(cls.SALES_REP_PERF_CACHE_PREFIX, fy=fy, user=user), data, timeout=timeout)

    @classmethod
    def get_enquiry_counts(cls, fy=None, user=None):
        return cache.get(cls._build_dashboard_key(cls.ENQUIRY_COUNTS_CACHE_PREFIX, fy=fy, user=user))

    @classmethod
    def set_enquiry_counts(cls, data, fy=None, user=None, timeout=86400):
        cache.set(cls._build_dashboard_key(cls.ENQUIRY_COUNTS_CACHE_PREFIX, fy=fy, user=user), data, timeout=timeout)

    @classmethod
    def get_available_financial_years(cls):
        return cache.get(f"{cls.FINANCIAL_YEARS_CACHE_KEY}:v{cls.get_dashboard_version()}")

    @classmethod
    def set_available_financial_years(cls, data, timeout=86400):
        cache.set(f"{cls.FINANCIAL_YEARS_CACHE_KEY}:v{cls.get_dashboard_version()}", data, timeout=timeout)

    @classmethod
    def make_enquiries_key(cls, query_params, user=None) -> str:
        ver = cls.get_enquiries_version()
        user_scope = cls._get_user_scope(user, default_scope="all")
        return f"{cls.ENQUIRIES_CACHE_PREFIX}:v{ver}:{user_scope}:{cls._hash_query_params(query_params)}"

    @staticmethod
    def get_enquiries(key):
        return cache.get(key)

    @staticmethod
    def set_enquiries(key, data, timeout=3600):
        cache.set(key, data, timeout=timeout)

    @classmethod
    def invalidate_all_enquiries(cls):
        cls._bump_version(cls.ENQUIRIES_VERSION_KEY)

    @classmethod
    def invalidate_dashboard(cls):
        cls._bump_version(cls.DASHBOARD_VERSION_KEY)

    @classmethod
    def invalidate_enquiry_dependencies(cls):
        cls.invalidate_dashboard()
        cls.invalidate_all_enquiries()

    @staticmethod
    def refresh_enquiry_dependencies_async():
        current_app.send_task("core.tasks.cache_tasks.refresh_dashboard_cache")
