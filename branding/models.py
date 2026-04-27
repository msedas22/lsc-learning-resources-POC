"""
Branding settings — a Wagtail "site setting" so admins can edit the site
name, logo, favicon, theme, accent color, and footer text without touching
code.

Find it in the Wagtail admin under: Settings → Branding.

The chosen theme + accent color are emitted as CSS custom properties on
<body> so styles cascade naturally without rebuilding the stylesheet.
"""

from django.core.validators import RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting


HEX_COLOR_VALIDATOR = RegexValidator(
    regex=r"^#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$",
    message="Enter a hex color code like #1f6feb or #abc.",
)


# Coordinated palettes. Each one defines every CSS variable the stylesheet
# uses, so picking a preset gives a consistent look without per-color tweaking.
# `accent` here is a default — the admin can override it via accent_color.
THEME_PRESETS = {
    "minimal": {
        "label": "Minimal (default)",
        "vars": {
            "bg": "#ffffff",
            "bg-alt": "#f7f7f8",
            "bg-soft": "#f0f1f3",
            "border": "#e5e7eb",
            "border-strong": "#d1d5db",
            "text": "#111418",
            "text-soft": "#4b5563",
            "text-muted": "#6b7280",
            "accent": "#1f6feb",
            "accent-soft": "#e8f0fe",
        },
    },
    "warm": {
        "label": "Warm (cream + terracotta)",
        "vars": {
            "bg": "#fdfaf6",
            "bg-alt": "#f6efe5",
            "bg-soft": "#ede2d3",
            "border": "#e3d7c2",
            "border-strong": "#cab69a",
            "text": "#2a211a",
            "text-soft": "#5b4a3c",
            "text-muted": "#8a7561",
            "accent": "#b8533c",
            "accent-soft": "#f5e0d8",
        },
    },
    "forest": {
        "label": "Forest (off-white + deep green)",
        "vars": {
            "bg": "#fbfbf8",
            "bg-alt": "#f0f4ee",
            "bg-soft": "#e3eadd",
            "border": "#d6dccf",
            "border-strong": "#b3bca5",
            "text": "#16221a",
            "text-soft": "#3a4d3f",
            "text-muted": "#6b7e6f",
            "accent": "#2f6f4a",
            "accent-soft": "#dbeadd",
        },
    },
    "dark": {
        "label": "Dark",
        "vars": {
            "bg": "#0f1115",
            "bg-alt": "#161922",
            "bg-soft": "#1f2330",
            "border": "#2c3140",
            "border-strong": "#3a4153",
            "text": "#f3f4f6",
            "text-soft": "#cbd2dc",
            "text-muted": "#8e95a3",
            "accent": "#60a5fa",
            "accent-soft": "rgba(96, 165, 250, 0.18)",
        },
    },
}

THEME_CHOICES = [(key, preset["label"]) for key, preset in THEME_PRESETS.items()]


@register_setting(icon="palette")
class BrandingSettings(BaseSiteSetting):
    """Per-site branding. There's one of these per Wagtail Site."""

    class Meta:
        verbose_name = "Branding"

    # ----- identity -------------------------------------------------------
    site_name = models.CharField(
        max_length=80,
        default="LSC Learning Resources",
        help_text=_("Shown in the browser tab and as fallback when no logo is uploaded."),
    )
    tagline = models.CharField(
        max_length=160,
        blank=True,
        default="A growing library of lessons, activities, and media for our team.",
        help_text=_("Subheading on the home page hero."),
    )

    logo = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text=_("Used in the site header. SVG or transparent PNG works best. About 200×40 pixels."),
    )
    favicon = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text=_("Tab icon. A square 256×256 PNG works best."),
    )

    # ----- theme ----------------------------------------------------------
    theme_preset = models.CharField(
        max_length=24,
        choices=THEME_CHOICES,
        default="minimal",
        help_text=_("Pick a coordinated palette."),
    )
    accent_color = models.CharField(
        max_length=7,
        blank=True,
        validators=[HEX_COLOR_VALIDATOR],
        help_text=_("Optional. Hex code like #1f6feb. If set, overrides the preset's accent color."),
    )

    # ----- footer ---------------------------------------------------------
    footer_text = models.CharField(
        max_length=160,
        blank=True,
        default="Internal use only",
        help_text=_("Plain text shown at the bottom of every page."),
    )

    panels = [
        MultiFieldPanel(
            [FieldPanel("site_name"), FieldPanel("tagline")],
            heading=_("Identity"),
        ),
        MultiFieldPanel(
            [FieldPanel("logo"), FieldPanel("favicon")],
            heading=_("Images"),
        ),
        MultiFieldPanel(
            [FieldPanel("theme_preset"), FieldPanel("accent_color")],
            heading=_("Theme"),
        ),
        FieldPanel("footer_text"),
    ]

    # ---------------------------------------------------------------------
    # Computed helpers — used by base.html to render the <style> override
    # ---------------------------------------------------------------------
    def get_theme_vars(self):
        """Return a dict of {css-variable-name: value} for the chosen preset,
        with the admin's accent_color override applied if set."""
        preset = THEME_PRESETS.get(self.theme_preset, THEME_PRESETS["minimal"])
        css_vars = dict(preset["vars"])
        if self.accent_color:
            css_vars["accent"] = self.accent_color
            css_vars["accent-soft"] = _accent_soft(self.accent_color)
        return css_vars

    @property
    def theme_css(self):
        """Render the chosen palette as a `:root { ... }` block.
        The home/template just outputs `<style>{{ branding.theme_css }}</style>`.
        """
        vars_ = self.get_theme_vars()
        rules = "; ".join(f"--{k}: {v}" for k, v in vars_.items())
        return f":root {{ {rules}; }}"


def _accent_soft(hex_color: str) -> str:
    """Build a soft, low-opacity version of a hex color for the 'accent-soft' var."""
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return "rgba(31, 111, 235, 0.12)"
    return f"rgba({r}, {g}, {b}, 0.12)"
