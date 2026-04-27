"""
Analytics data model.

We use one wide event table (`MediaEvent`) for everything — uploads, downloads,
and resource-page views — keyed by an action enum. Aggregating by action keeps
the dashboard queries straightforward and avoids juggling several tables.

A separate `IPLocation` table caches geo lookups so we never hit the external
API more than once per IP.
"""

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class MediaEvent(models.Model):
    """A single recorded interaction with a media asset or a resource page."""

    UPLOAD = "upload"
    DOWNLOAD = "download"
    VIEW = "view"
    ACTION_CHOICES = [
        (UPLOAD, "Upload"),
        (DOWNLOAD, "Download"),
        (VIEW, "View"),
    ]

    action = models.CharField(max_length=16, choices=ACTION_CHOICES, db_index=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="media_events",
    )

    # Generic foreign key — points at a Document, Image, Media, or ResourcePage.
    content_type = models.ForeignKey(
        ContentType,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    target = GenericForeignKey("content_type", "object_id")

    # Cached display name — preserved even if the underlying object is deleted.
    target_label = models.CharField(max_length=255, blank=True)

    ip_address = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    user_agent = models.CharField(max_length=400, blank=True)

    # Captured at the time of the event so we can de-duplicate "unique users"
    # for anonymous traffic by session, not just by user account.
    session_key = models.CharField(max_length=64, blank=True, db_index=True)

    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["action", "-timestamp"]),
            models.Index(fields=["user", "-timestamp"]),
            models.Index(fields=["content_type", "object_id"]),
        ]

    def __str__(self):
        who = self.user.username if self.user else "anonymous"
        return f"{self.get_action_display()} by {who} — {self.target_label}"


class IPLocation(models.Model):
    """Cached IP → location lookup. Populated by the resolve_ip_locations command."""

    OK = "ok"
    PRIVATE = "private"
    FAILED = "failed"
    PENDING = "pending"
    STATUS_CHOICES = [
        (OK, "Resolved"),
        (PRIVATE, "Private / loopback"),
        (FAILED, "Lookup failed"),
        (PENDING, "Not yet resolved"),
    ]

    ip = models.GenericIPAddressField(primary_key=True)
    country = models.CharField(max_length=80, blank=True)
    country_code = models.CharField(max_length=2, blank=True)
    region = models.CharField(max_length=80, blank=True)
    city = models.CharField(max_length=120, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=PENDING)
    lookup_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        if self.status == self.OK:
            return f"{self.ip} → {self.city or '?'}, {self.country or '?'}"
        return f"{self.ip} ({self.get_status_display()})"

    @property
    def display_location(self):
        """Human-friendly label for dashboards."""
        if self.status == self.PRIVATE:
            return "Internal network"
        if self.status != self.OK:
            return "Unknown"
        bits = [b for b in [self.city, self.region, self.country] if b]
        return ", ".join(bits) if bits else "Unknown"


class AuthEvent(models.Model):
    """Security audit log of auth-relevant actions."""

    LOGIN_SUCCESS = "login"
    LOGIN_FAILURE = "login_failed"
    LOGOUT = "logout"
    LOCKOUT = "lockout"
    PASSWORD_CHANGE = "password_change"

    KIND_CHOICES = [
        (LOGIN_SUCCESS, "Login success"),
        (LOGIN_FAILURE, "Login failure"),
        (LOGOUT, "Logout"),
        (LOCKOUT, "Account locked"),
        (PASSWORD_CHANGE, "Password change"),
    ]

    kind = models.CharField(max_length=24, choices=KIND_CHOICES, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="auth_events",
    )
    username_attempted = models.CharField(max_length=150, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    user_agent = models.CharField(max_length=400, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [models.Index(fields=["kind", "-timestamp"])]

    def __str__(self):
        who = self.user.username if self.user else (self.username_attempted or "anonymous")
        return f"{self.get_kind_display()} — {who} @ {self.timestamp:%Y-%m-%d %H:%M}"
