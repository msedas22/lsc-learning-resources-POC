from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "analytics"
    verbose_name = "Analytics"

    def ready(self):
        # Importing signals.py wires the post_save handlers for Document/Image/Media.
        from . import signals  # noqa: F401
