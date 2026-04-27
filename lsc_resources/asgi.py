"""ASGI config — for async deployments (not required for the default setup)."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "lsc_resources.settings.dev")

application = get_asgi_application()
