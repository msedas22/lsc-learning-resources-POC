"""
LoginRequiredMiddleware
-----------------------
Redirects unauthenticated visitors to the Wagtail admin login page for every
URL except those listed in settings.PUBLIC_URLS. This makes the entire site
internal-only by default.
"""
from django.conf import settings
from django.shortcuts import redirect
from django.urls import resolve, Resolver404


class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.public_prefixes = tuple(getattr(settings, "PUBLIC_URLS", ()))

    def __call__(self, request):
        if request.user.is_authenticated:
            return self.get_response(request)

        path = request.path_info

        # Allow paths that match any public prefix.
        if path.startswith(self.public_prefixes):
            return self.get_response(request)

        # Allow Wagtail's password reset flow specifically (admin/password_reset/...
        # is already in PUBLIC_URLS, but the confirm step uses /admin/password_reset_confirm/).
        if path.startswith("/admin/") and "password_reset" in path:
            return self.get_response(request)

        # Otherwise redirect to login, preserving the requested path.
        login_url = getattr(settings, "LOGIN_URL", "/admin/login/")
        return redirect(f"{login_url}?next={path}")
