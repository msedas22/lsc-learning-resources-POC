"""
Wire upload events to Django's post_save signal for Document, Image, and Media.
Also records auth events (login / logout / failure / lockout / password change)
to the AuthEvent table for the security audit log.

We use post_save with `created=True` so we only count the initial upload,
not subsequent edits to the same record.
"""

import logging

from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.db.models.signals import post_save
from django.dispatch import receiver

from .middleware import get_client_ip
from .models import AuthEvent, MediaEvent
from .services import record_event

logger = logging.getLogger("security")


def _connect():
    """Resolve model classes lazily so we don't blow up at import time
    if optional apps (wagtailmedia) are missing."""
    from wagtail.documents import get_document_model
    from wagtail.images import get_image_model

    Document = get_document_model()
    Image = get_image_model()

    @receiver(post_save, sender=Document, weak=False, dispatch_uid="analytics_doc_upload")
    def _on_document_save(sender, instance, created, **kwargs):
        if created:
            record_event(MediaEvent.UPLOAD, instance)

    @receiver(post_save, sender=Image, weak=False, dispatch_uid="analytics_image_upload")
    def _on_image_save(sender, instance, created, **kwargs):
        if created:
            record_event(MediaEvent.UPLOAD, instance)

    try:
        from wagtailmedia.models import get_media_model
    except ImportError:
        return

    Media = get_media_model()

    @receiver(post_save, sender=Media, weak=False, dispatch_uid="analytics_media_upload")
    def _on_media_save(sender, instance, created, **kwargs):
        if created:
            record_event(MediaEvent.UPLOAD, instance)


_connect()


# ---------------------------------------------------------------------------
# Auth audit log
# ---------------------------------------------------------------------------

def _record_auth_event(kind, request=None, user=None, username=""):
    ip = get_client_ip(request) if request is not None else None
    ua = (request.META.get("HTTP_USER_AGENT") or "")[:400] if request is not None else ""
    try:
        AuthEvent.objects.create(
            kind=kind,
            user=user,
            username_attempted=(username or (user.username if user else ""))[:150],
            ip_address=ip,
            user_agent=ua,
        )
    except Exception:
        logger.exception("Failed to write AuthEvent")
    logger.info("auth.%s user=%s ip=%s", kind, (user.username if user else username), ip)


@receiver(user_logged_in, dispatch_uid="security_user_logged_in")
def _on_login(sender, request, user, **kwargs):
    _record_auth_event(AuthEvent.LOGIN_SUCCESS, request=request, user=user)


@receiver(user_logged_out, dispatch_uid="security_user_logged_out")
def _on_logout(sender, request, user, **kwargs):
    _record_auth_event(AuthEvent.LOGOUT, request=request, user=user)


@receiver(user_login_failed, dispatch_uid="security_user_login_failed")
def _on_login_failed(sender, credentials, request=None, **kwargs):
    username = (credentials or {}).get("username", "")
    _record_auth_event(AuthEvent.LOGIN_FAILURE, request=request, username=username)


# ---------------------------------------------------------------------------
# django-axes lockout signal — fires when an account is locked.
# We connect this lazily; if axes isn't installed yet, no-op.
# ---------------------------------------------------------------------------
try:
    from axes.signals import user_locked_out  # type: ignore

    @receiver(user_locked_out, dispatch_uid="security_user_locked_out")
    def _on_lockout(sender, request, username, ip_address, **kwargs):
        ip = ip_address or (get_client_ip(request) if request else None)
        ua = (request.META.get("HTTP_USER_AGENT") or "")[:400] if request else ""
        try:
            AuthEvent.objects.create(
                kind=AuthEvent.LOCKOUT,
                username_attempted=(username or "")[:150],
                ip_address=ip,
                user_agent=ua,
            )
        except Exception:
            logger.exception("Failed to write lockout AuthEvent")
        logger.warning("auth.lockout username=%s ip=%s", username, ip)
except ImportError:
    pass
