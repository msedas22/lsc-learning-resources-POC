"""
Base Django + Wagtail settings shared by every environment.

Environment-specific overrides live in dev.py and production.py.
"""

import os
from pathlib import Path

# BASE_DIR points at the project root (the folder that contains manage.py)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_DIR = BASE_DIR / "lsc_resources"

# ---------------------------------------------------------------------------
# Apps
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    # Local apps
    "home",
    "search",
    "resources",
    "analytics",
    "branding",

    # Wagtail core
    "wagtail.contrib.forms",
    "wagtail.contrib.redirects",
    "wagtail.contrib.routable_page",
    "wagtail.contrib.settings",
    "wagtail.embeds",
    "wagtail.sites",
    "wagtail.users",
    "wagtail.snippets",
    "wagtail.documents",
    "wagtail.images",
    "wagtail.search",
    "wagtail.admin",
    "wagtail",

    # Native Wagtail audio/video uploads
    "wagtailmedia",

    # Wagtail dependencies
    "modelcluster",
    "taggit",

    # Security: failed-login lockout
    "axes",

    # Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.security.SecurityMiddleware",

    # WhiteNoise serves static files in production without needing a CDN
    "whitenoise.middleware.WhiteNoiseMiddleware",

    "wagtail.contrib.redirects.middleware.RedirectMiddleware",

    # Stash the request on a thread-local so analytics signal handlers can
    # access user + IP from outside the view.
    "analytics.middleware.CurrentRequestMiddleware",

    # The whole site is internal — require login for every page except /admin/login/
    # and the few public auth URLs we whitelist below.
    "resources.middleware.LoginRequiredMiddleware",

    # django-axes: must be the LAST middleware so it sees the final response
    # status and can record failed logins.
    "axes.middleware.AxesMiddleware",
]

# Authentication backends — AxesStandaloneBackend MUST be first so that
# locked-out users are rejected before Django checks their password.
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

ROOT_URLCONF = "lsc_resources.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "wagtail.contrib.settings.context_processors.settings",
            ],
        },
    },
]

WSGI_APPLICATION = "lsc_resources.wsgi.application"

# ---------------------------------------------------------------------------
# Database — overridden in dev (SQLite) and production (Postgres)
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# ---------------------------------------------------------------------------
# Password validation
# ---------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"max_similarity": 0.7},
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "America/Chicago"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static & media files
# ---------------------------------------------------------------------------
STATICFILES_FINDERS = [
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
]

STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_URL = "/static/"

MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/media/"

# WhiteNoise: compressed manifest storage for cache-busted static files
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Login behavior — used by LoginRequiredMiddleware
# ---------------------------------------------------------------------------
LOGIN_URL = "/admin/login/"
LOGIN_REDIRECT_URL = "/"

# Paths that are accessible without authentication. Everything else requires login.
PUBLIC_URLS = [
    "/admin/login/",
    "/admin/password_reset/",
    "/static/",
    "/favicon.ico",
]

# ---------------------------------------------------------------------------
# Wagtail
# ---------------------------------------------------------------------------
WAGTAIL_SITE_NAME = "LSC Learning Resources"
WAGTAILADMIN_BASE_URL = "http://localhost:8000"

# Increase document upload size limit to 100 MB to accommodate large PDFs.
WAGTAILDOCS_DOCUMENT_MODEL = "wagtaildocs.Document"
WAGTAILDOCS_EXTENSIONS = ["pdf", "docx", "pptx", "xlsx", "csv", "zip", "txt"]

# wagtailmedia: allow audio + video file uploads up to 500 MB
WAGTAILMEDIA = {
    "MEDIA_MODEL": "wagtailmedia.Media",
    "MEDIA_FORM_BASE": "",
    "AUDIO_EXTENSIONS": ["mp3", "wav", "m4a"],
    "VIDEO_EXTENSIONS": ["mp4", "mov", "webm"],
}

# Allow files up to 500 MB to accommodate uploaded videos
DATA_UPLOAD_MAX_MEMORY_SIZE = 524_288_000
FILE_UPLOAD_MAX_MEMORY_SIZE = 524_288_000

# Search backend (uses the database; swap to Elasticsearch later if needed)
WAGTAILSEARCH_BACKENDS = {
    "default": {
        "BACKEND": "wagtail.search.backends.database",
    }
}

# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------

# Session security
SESSION_COOKIE_AGE = 60 * 60 * 8           # log out after 8 hours
SESSION_SAVE_EVERY_REQUEST = True          # rolling expiry on activity
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True             # JS cannot read the session cookie
SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_HTTPONLY = False               # Django's CSRF JS uses this; keep readable
CSRF_COOKIE_SAMESITE = "Lax"

# Modern security response headers (Django built-ins)
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# Permissions-Policy is set in production via a tiny middleware in production.py.

# ---------------------------------------------------------------------------
# django-axes — failed-login lockout
# ---------------------------------------------------------------------------
AXES_ENABLED = True
AXES_FAILURE_LIMIT = 5                     # 5 failed logins…
AXES_COOLOFF_TIME = 1                      # …locks the user out for 1 hour
AXES_LOCKOUT_PARAMETERS = ["username", "ip_address"]
AXES_RESET_ON_SUCCESS = True               # successful login clears the failure count
AXES_LOCKOUT_TEMPLATE = None               # use the default JSON 403 response
AXES_VERBOSE = True

# ---------------------------------------------------------------------------
# Logging — security events go to a dedicated logger so they're easy to ship
# to a log aggregator later (CloudWatch, Datadog, etc.).
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {"format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "default"},
    },
    "loggers": {
        "security": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "axes": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.security": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
