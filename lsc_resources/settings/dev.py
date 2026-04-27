"""
Development settings — used when you run `python manage.py runserver` locally.
"""
from .base import *  # noqa: F401,F403

DEBUG = True

# Development secret key. Don't reuse this in production.
SECRET_KEY = "django-insecure-dev-key-change-me-for-production"

ALLOWED_HOSTS = ["127.0.0.1", "localhost", "*"]

# Email goes to the console in dev so you don't need an SMTP server.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

try:
    from .local import *  # noqa: F401,F403
except ImportError:
    pass
