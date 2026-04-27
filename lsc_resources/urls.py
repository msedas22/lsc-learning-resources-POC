from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path

from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.documents import urls as wagtaildocs_urls

from analytics import views_serve as analytics_serve
from search import views as search_views


urlpatterns = [
    path("django-admin/", admin.site.urls),

    # Wagtail's own admin (this is what your team will log into)
    path("admin/", include(wagtailadmin_urls)),

    # Analytics-instrumented document download URL — must come BEFORE
    # the default wagtaildocs include so it wins routing.
    re_path(
        r"^documents/(?P<document_id>\d+)/(?P<document_filename>.*)$",
        analytics_serve.serve_document,
        name="wagtaildocs_serve",
    ),
    path("documents/", include(wagtaildocs_urls)),

    path("search/", search_views.search, name="search"),
]


if settings.DEBUG:
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns

    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


urlpatterns += [
    # All other paths are handled by Wagtail (including the public-facing pages)
    path("", include(wagtail_urls)),
]
