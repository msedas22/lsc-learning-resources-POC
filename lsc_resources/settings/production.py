"""
Production settings — used when DJANGO_SETTINGS_MODULE=lsc_resources.settings.production.

Reads configuration from environment variables so secrets stay out of the codebase.
Designed for deployment on AWS (Elastic Beanstalk, ECS, App Runner, or Lightsail Containers).
"""

import os

from .base import *  # noqa: F401,F403

DEBUG = False

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")

# ---------------------------------------------------------------------------
# Content Security Policy (django-csp)
# ---------------------------------------------------------------------------
# Limits where the browser will load scripts, styles, frames, etc. Keeps
# attackers from injecting scripts that exfiltrate data even if they
# sneak content through the editor.
MIDDLEWARE = [
    "csp.middleware.CSPMiddleware",  # must be early to attach the header
] + MIDDLEWARE  # noqa: F405

CSP_DEFAULT_SRC = ("'self'",)
CSP_SCRIPT_SRC = ("'self'", "https://cdn.jsdelivr.net")  # Chart.js loads from jsdelivr
CSP_STYLE_SRC = ("'self'", "'unsafe-inline'")  # admin uses inline styles
CSP_IMG_SRC = ("'self'", "data:", "blob:", "https:")
CSP_MEDIA_SRC = ("'self'", "blob:", "https:")
CSP_FRAME_ANCESTORS = ("'none'",)  # block being framed by other sites
CSP_CONNECT_SRC = ("'self'",)
CSP_OBJECT_SRC = ("'none'",)
CSP_BASE_URI = ("'self'",)

# Permissions-Policy: turn off browser features we never use.
SECURE_PERMISSIONS_POLICY = (
    "geolocation=(),"
    "microphone=(),"
    "camera=(),"
    "payment=(),"
    "usb=(),"
    "magnetometer=(),"
    "accelerometer=(),"
    "gyroscope=()"
)

# ---------------------------------------------------------------------------
# Database — Postgres on RDS
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ["DB_HOST"],
        "PORT": os.environ.get("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
    }
}

# ---------------------------------------------------------------------------
# Media storage on S3 — uploaded PDFs, photos, videos live in a bucket
# ---------------------------------------------------------------------------
AWS_STORAGE_BUCKET_NAME = os.environ["AWS_STORAGE_BUCKET_NAME"]
AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME", "us-east-1")
AWS_S3_FILE_OVERWRITE = False
AWS_DEFAULT_ACL = None
AWS_QUERYSTRING_AUTH = True  # signed URLs so internal media isn't world-readable

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": AWS_STORAGE_BUCKET_NAME,
            "region_name": AWS_S3_REGION_NAME,
            "default_acl": None,
            "querystring_auth": True,
        },
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# Tighter session timeout in production: log out after 4 hours of inactivity.
SESSION_COOKIE_AGE = 60 * 60 * 4

X_FRAME_OPTIONS = "DENY"

WAGTAILADMIN_BASE_URL = os.environ.get("WAGTAILADMIN_BASE_URL", "https://example.com")
