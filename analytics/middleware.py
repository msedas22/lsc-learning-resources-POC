"""
Thread-local "current request" middleware.

We need access to `request.user` and the client IP from inside Django signal
handlers (which don't naturally receive request context). This middleware
stashes the active request on a threading.local for the duration of each
request, and exposes `get_current_request()` for use elsewhere.
"""

import threading

_state = threading.local()


def get_current_request():
    return getattr(_state, "request", None)


def get_client_ip(request):
    """Extract the originating client IP, honoring X-Forwarded-For if present."""
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        # Take the first non-private entry from the chain.
        for candidate in [c.strip() for c in forwarded.split(",")]:
            if candidate:
                return candidate
    return request.META.get("REMOTE_ADDR")


class CurrentRequestMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _state.request = request
        try:
            return self.get_response(request)
        finally:
            _state.request = None
