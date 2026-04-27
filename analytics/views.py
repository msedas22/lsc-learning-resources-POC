"""
Analytics dashboard — aggregates the MediaEvent table for the admin UI.

Surfaced metrics:
  - Top-line totals: uploads, downloads, page views, unique users (selectable window)
  - Daily activity time series (uploads / downloads / views) — fed to a Chart.js line chart
  - Top resources (by downloads + views combined)
  - Most active contributors (by uploads)
  - Most active consumers (by downloads + views)
  - Geographic breakdown by country and city
  - Recent activity feed
"""

import json
from datetime import timedelta

from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.utils import timezone

from .models import AuthEvent, IPLocation, MediaEvent
from .services import IP_API_BATCH_LIMIT, pending_ips, resolve_ip


WINDOW_CHOICES = {
    "7": ("Last 7 days", 7),
    "30": ("Last 30 days", 30),
    "90": ("Last 90 days", 90),
    "365": ("Last 12 months", 365),
    "all": ("All time", None),
}


def _staff_required(user):
    if not user.is_active:
        return False
    if user.is_superuser:
        return True
    # Anyone allowed into the Wagtail admin can see analytics.
    return user.has_perm("wagtailadmin.access_admin")


@login_required
@user_passes_test(_staff_required)
def dashboard(request):
    window_key = request.GET.get("window", "30")
    if window_key not in WINDOW_CHOICES:
        window_key = "30"
    window_label, window_days = WINDOW_CHOICES[window_key]

    events = MediaEvent.objects.all()
    if window_days is not None:
        cutoff = timezone.now() - timedelta(days=window_days)
        events = events.filter(timestamp__gte=cutoff)

    # ---- top line totals ------------------------------------------------
    by_action = dict(events.values_list("action").annotate(c=Count("id")).values_list("action", "c"))
    totals = {
        "uploads": by_action.get(MediaEvent.UPLOAD, 0),
        "downloads": by_action.get(MediaEvent.DOWNLOAD, 0),
        "views": by_action.get(MediaEvent.VIEW, 0),
    }
    totals["total"] = sum(totals.values())

    unique_users = events.exclude(user__isnull=True).values("user_id").distinct().count()
    unique_visitors = (
        events.values("ip_address").exclude(ip_address__isnull=True).distinct().count()
    )
    unique_anonymous_sessions = (
        events.filter(user__isnull=True).exclude(session_key="").values("session_key").distinct().count()
    )

    # ---- time series (daily counts per action) --------------------------
    series_qs = (
        events.annotate(day=TruncDate("timestamp"))
        .values("day", "action")
        .annotate(c=Count("id"))
        .order_by("day")
    )
    series_map = {}
    for row in series_qs:
        day = row["day"].isoformat() if row["day"] else None
        if not day:
            continue
        bucket = series_map.setdefault(day, {"upload": 0, "download": 0, "view": 0})
        bucket[row["action"]] = row["c"]
    series_days = sorted(series_map.keys())
    chart_data = {
        "labels": series_days,
        "uploads": [series_map[d]["upload"] for d in series_days],
        "downloads": [series_map[d]["download"] for d in series_days],
        "views": [series_map[d]["view"] for d in series_days],
    }

    # ---- top resources ---------------------------------------------------
    top_resources = list(
        events.filter(action__in=[MediaEvent.DOWNLOAD, MediaEvent.VIEW])
        .exclude(target_label="")
        .values("target_label", "content_type__model")
        .annotate(
            downloads=Count("id", filter=Q(action=MediaEvent.DOWNLOAD)),
            views=Count("id", filter=Q(action=MediaEvent.VIEW)),
            total=Count("id"),
        )
        .order_by("-total")[:15]
    )

    # ---- top contributors (uploads) -------------------------------------
    top_uploaders = list(
        events.filter(action=MediaEvent.UPLOAD, user__isnull=False)
        .values("user__username", "user__first_name", "user__last_name")
        .annotate(c=Count("id"))
        .order_by("-c")[:10]
    )

    # ---- top consumers (downloads + views) ------------------------------
    top_consumers = list(
        events.filter(action__in=[MediaEvent.DOWNLOAD, MediaEvent.VIEW], user__isnull=False)
        .values("user__username", "user__first_name", "user__last_name")
        .annotate(
            downloads=Count("id", filter=Q(action=MediaEvent.DOWNLOAD)),
            views=Count("id", filter=Q(action=MediaEvent.VIEW)),
            total=Count("id"),
        )
        .order_by("-total")[:10]
    )

    # ---- geographic breakdown -------------------------------------------
    locations = {loc.ip: loc for loc in IPLocation.objects.all()}
    country_counts = {}
    city_counts = {}
    unresolved = 0
    for row in events.values("ip_address").annotate(c=Count("id")):
        ip = row["ip_address"]
        count = row["c"]
        loc = locations.get(ip) if ip else None
        if loc and loc.status == IPLocation.OK:
            country_counts[loc.country or "Unknown"] = country_counts.get(loc.country or "Unknown", 0) + count
            city = f"{loc.city}, {loc.country}" if loc.city else (loc.country or "Unknown")
            city_counts[city] = city_counts.get(city, 0) + count
        elif loc and loc.status == IPLocation.PRIVATE:
            country_counts["Internal network"] = country_counts.get("Internal network", 0) + count
        else:
            unresolved += count

    countries = sorted(country_counts.items(), key=lambda kv: -kv[1])[:10]
    cities = sorted(city_counts.items(), key=lambda kv: -kv[1])[:10]

    # ---- recent activity -------------------------------------------------
    recent = list(
        events.select_related("user", "content_type")
        .order_by("-timestamp")[:25]
    )
    for ev in recent:
        ev.location = locations.get(ev.ip_address).display_location if ev.ip_address and ev.ip_address in locations else "—"

    pending_count = IPLocation.objects.filter(status__in=[IPLocation.PENDING, IPLocation.FAILED]).count()

    # ---- security audit log -------------------------------------------------
    auth_events_qs = AuthEvent.objects.all()
    if window_days is not None:
        auth_events_qs = auth_events_qs.filter(timestamp__gte=cutoff)

    auth_summary = dict(
        auth_events_qs.values_list("kind").annotate(c=Count("id")).values_list("kind", "c")
    )
    recent_auth = list(auth_events_qs.select_related("user").order_by("-timestamp")[:25])
    for ev in recent_auth:
        ev.location = (
            locations.get(ev.ip_address).display_location
            if ev.ip_address and ev.ip_address in locations
            else "—"
        )

    return render(
        request,
        "analytics/dashboard.html",
        {
            "window_key": window_key,
            "window_label": window_label,
            "window_choices": [(k, v[0]) for k, v in WINDOW_CHOICES.items()],
            "totals": totals,
            "unique_users": unique_users,
            "unique_visitors": unique_visitors,
            "unique_anonymous_sessions": unique_anonymous_sessions,
            "chart_data": json.dumps(chart_data),
            "top_resources": top_resources,
            "top_uploaders": top_uploaders,
            "top_consumers": top_consumers,
            "countries": countries,
            "cities": cities,
            "unresolved_event_count": unresolved,
            "pending_ip_count": pending_count,
            "recent": recent,
            "auth_summary": {
                "logins": auth_summary.get(AuthEvent.LOGIN_SUCCESS, 0),
                "failures": auth_summary.get(AuthEvent.LOGIN_FAILURE, 0),
                "lockouts": auth_summary.get(AuthEvent.LOCKOUT, 0),
                "logouts": auth_summary.get(AuthEvent.LOGOUT, 0),
            },
            "recent_auth": recent_auth,
        },
    )


@login_required
@user_passes_test(_staff_required)
def resolve_locations(request):
    """Triggered by the 'Resolve locations' button on the dashboard.

    Resolves up to IP_API_BATCH_LIMIT pending IPs synchronously (~30 seconds)
    and redirects back to the dashboard.
    """
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")

    targets = pending_ips(limit=IP_API_BATCH_LIMIT)
    for loc in targets:
        resolve_ip(loc.ip)

    return redirect("analytics_dashboard")
