from .settings import *

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = "memory://"

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}

AUTO_MAIL_LOG_DIR = None
LOGGING = {
    **LOGGING,
    "handlers": {
        "console": LOGGING["handlers"]["console"],
    },
    "loggers": {
        name: {**cfg, "handlers": ["console"]}
        for name, cfg in LOGGING.get("loggers", {}).items()
    },
}
