from django.db import models

from wagtail.admin.panels import FieldPanel
from wagtail.fields import RichTextField
from wagtail.models import Page


class HomePage(Page):
    """Landing page for the LSC Learning Resources library."""

    hero_heading = models.CharField(
        max_length=120,
        default="Learning Resources",
    )
    hero_subheading = models.CharField(
        max_length=300,
        blank=True,
        default="A growing library of lessons, activities, and media for our team.",
    )
    intro = RichTextField(
        blank=True,
        features=["bold", "italic", "link"],
    )

    content_panels = Page.content_panels + [
        FieldPanel("hero_heading"),
        FieldPanel("hero_subheading"),
        FieldPanel("intro"),
    ]

    subpage_types = ["resources.ResourceIndexPage"]

    def get_context(self, request, *args, **kwargs):
        from resources.models import GradeLevel, ResourceIndexPage, ResourcePage

        context = super().get_context(request, *args, **kwargs)
        context["grade_levels"] = GradeLevel.objects.all()
        context["resource_index"] = (
            ResourceIndexPage.objects.live().descendant_of(self).first()
        )
        context["recent_resources"] = (
            ResourcePage.objects.live()
            .descendant_of(self)
            .order_by("-first_published_at")[:6]
        )
        return context
