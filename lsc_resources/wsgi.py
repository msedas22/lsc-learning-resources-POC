"""WSGI config — used by gunicorn / Elastic Beanstalk / App Runner."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "lsc_resources.settings.dev")

application = get_wsgi_application()
