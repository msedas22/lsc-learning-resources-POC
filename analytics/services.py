"""
Helpers shared across the analytics app: writing events and resolving IPs.

Goals:
  - Recording an event must be cheap (a single insert) and must NEVER raise
    in a way that breaks the user-facing request. We catch and log all errors.
  - IP resolution happens out-of-band via the `resolve_ip_locations` command
    so we don't sit on an external HTTP call inside the request path.
"""

import ipaddress
import json
import logging
import urllib.error
import urllib.request
from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from .middleware import get_client_ip, get_current_request
from .models import IPLocation, MediaEvent

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Event recording
# ---------------------------------------------------------------------------

def record_event(action, target, request=None, label=None):
    """
    Persist a MediaEvent and queue an IP for later location resolution.

    `target` is a Django model instance (Document, Image, Media, or ResourcePage).
    `request` is optional — if omitted we fall back to the thread-local request.
    """
    request = request or get_current_request()

    user = None
    ip = None
    user_agent = ""
    session_key = ""

    if request is not None:
        if getattr(request, "user", None) and request.user.is_authenticated:
            user = request.user
        ip = get_client_ip(request)
        user_agent = (request.META.get("HTTP_USER_AGENT") or "")[:400]
        session_key = request.session.session_key or ""

    label = label or _safe_label(target)

    try:
        ct = ContentType.objects.get_for_model(target.__class__)
        MediaEvent.objects.create(
            action=action,
            user=user,
            content_type=ct,
            object_id=target.pk,
            target_label=label,
            ip_address=ip,
            user_agent=user_agent,
            session_key=session_key,
        )
    except Exception:
        logger.exception("Failed to record %s event for %r", action, target)
        return

    if ip:
        IPLocation.objects.get_or_create(ip=ip, defaults={"status": IPLocation.PENDING})


def _safe_label(obj):
    if obj is None:
        return ""
    for attr in ("title", "name", "filename"):
        v = getattr(obj, attr, None)
        if v:
            return str(v)[:255]
    return str(obj)[:255]


# ---------------------------------------------------------------------------
# IP location resolution (used by the management command)
# ---------------------------------------------------------------------------

IP_API_URL = "http://ip-api.com/json/{ip}?fields=status,country,countryCode,regionName,city,lat,lon,query"

# ip-api.com free tier: 45 req/min from a given client IP. We cap our batches
# accordingly and the management command sleeps if asked to do more.
IP_API_BATCH_LIMIT = 40


def resolve_ip(ip):
    """Look up a single IP address. Returns the saved IPLocation row."""
    obj, _ = IPLocation.objects.get_or_create(ip=ip)

    if _is_private(ip):
        obj.status = IPLocation.PRIVATE
        obj.lookup_at = timezone.now()
        obj.save()
        return obj

    try:
        with urllib.request.urlopen(IP_API_URL.format(ip=ip), timeout=4) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        obj.status = IPLocation.FAILED
        obj.lookup_at = timezone.now()
        obj.save()
        return obj

    if payload.get("status") == "success":
        obj.country = payload.get("country") or ""
        obj.country_code = payload.get("countryCode") or ""
        obj.region = payload.get("regionName") or ""
        obj.city = payload.get("city") or ""
        obj.latitude = payload.get("lat")
        obj.longitude = payload.get("lon")
        obj.status = IPLocation.OK
    else:
        obj.status = IPLocation.FAILED

    obj.lookup_at = timezone.now()
    obj.save()
    return obj


def _is_private(ip):
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return True
    return addr.is_private or addr.is_loopback or addr.is_link_local


def pending_ips(limit=IP_API_BATCH_LIMIT):
    """Return up to `limit` IPLocation rows that still need resolution."""
    cutoff = timezone.now() - timedelta(days=30)
    return list(
        IPLocation.objects.filter(status__in=[IPLocation.PENDING, IPLocation.FAILED])
        .filter(models_or_old_failure(cutoff))
        .order_by("ip")[:limit]
    )


def models_or_old_failure(cutoff):
    """Pending OR a previously-failed lookup older than `cutoff`."""
    from django.db.models import Q

    return Q(status=IPLocation.PENDING) | (
        Q(status=IPLocation.FAILED) & (Q(lookup_at__isnull=True) | Q(lookup_at__lt=cutoff))
    )
