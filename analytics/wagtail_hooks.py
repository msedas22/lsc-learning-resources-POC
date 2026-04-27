"""
Add an "Analytics" item to the Wagtail admin sidebar that points at our
custom dashboard view. Available to any admin user with `is_staff`.
"""

from django.urls import path, reverse
from django.utils.translation import gettext_lazy as _

from wagtail import hooks
from wagtail.admin.menu import MenuItem

from . import views


@hooks.register("register_admin_urls")
def register_admin_urls():
    return [
        path("analytics/", views.dashboard, name="analytics_dashboard"),
        path("analytics/resolve-locations/", views.resolve_locations, name="analytics_resolve"),
    ]


class AnalyticsMenuItem(MenuItem):
    def is_shown(self, request):
        return request.user.is_active and (request.user.is_staff or request.user.is_superuser)


@hooks.register("register_admin_menu_item")
def register_analytics_menu_item():
    return AnalyticsMenuItem(
        _("Analytics"),
        reverse("analytics_dashboard"),
        icon_name="site",
        order=900,
    )
