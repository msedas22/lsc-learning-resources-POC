"""
Models for the Learning Resources library.

Structure:
    - Snippet taxonomies: GradeLevel, Subject, ResourceType, Duration
    - ResourcePage: a single learning resource with files attached
    - ResourceIndexPage: the browsable catalog with filters
"""

from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import models

from modelcluster.contrib.taggit import ClusterTaggableManager
from modelcluster.fields import ParentalKey, ParentalManyToManyField
from taggit.models import TaggedItemBase

from wagtail.admin.panels import (
    FieldPanel,
    InlinePanel,
    MultiFieldPanel,
)
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Orderable, Page
from wagtail.search import index
from wagtail.snippets.models import register_snippet
from wagtail import blocks
from wagtail.embeds.blocks import EmbedBlock
from wagtail.images.blocks import ImageChooserBlock
from wagtail.documents.blocks import DocumentChooserBlock

from wagtailmedia.blocks import AbstractMediaChooserBlock


# ---------------------------------------------------------------------------
# Taxonomy snippets
# ---------------------------------------------------------------------------

class _NamedSlug(models.Model):
    """Shared abstract base for our taxonomy snippets."""
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True, help_text="URL-friendly identifier (auto-suggested from name)")
    sort_order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first")

    panels = [
        FieldPanel("name"),
        FieldPanel("slug"),
        FieldPanel("sort_order"),
    ]

    class Meta:
        abstract = True
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


@register_snippet
class GradeLevel(_NamedSlug):
    """e.g. K-2, 3-5, 6-8, 9-12, Higher Education"""
    class Meta(_NamedSlug.Meta):
        verbose_name = "Grade level"
        verbose_name_plural = "Grade levels"


@register_snippet
class Subject(_NamedSlug):
    """e.g. Science, Math, Engineering, Art, Reading"""


@register_snippet
class ResourceType(_NamedSlug):
    """e.g. Lesson plan, Activity, Slide deck, Video, Worksheet"""
    class Meta(_NamedSlug.Meta):
        verbose_name = "Resource type"
        verbose_name_plural = "Resource types"


@register_snippet
class Duration(_NamedSlug):
    """e.g. Under 30 min, 30-60 min, Multi-session"""


# ---------------------------------------------------------------------------
# Tags (free-form keywords)
# ---------------------------------------------------------------------------

class ResourcePageTag(TaggedItemBase):
    content_object = ParentalKey(
        "resources.ResourcePage",
        related_name="tagged_items",
        on_delete=models.CASCADE,
    )


# ---------------------------------------------------------------------------
# StreamField blocks for the body
# ---------------------------------------------------------------------------

class VideoMediaBlock(AbstractMediaChooserBlock):
    """Lets editors pick a video uploaded via wagtailmedia."""

    def render_basic(self, value, context=None):
        if not value:
            return ""
        if value.type == "video":
            return (
                f'<video controls preload="metadata" '
                f'style="max-width:100%;height:auto;">'
                f'<source src="{value.url}" type="video/{value.file_extension or "mp4"}">'
                f"Your browser does not support embedded video."
                f"</video>"
            )
        return (
            f'<audio controls preload="metadata" style="width:100%;">'
            f'<source src="{value.url}">'
            f"Your browser does not support embedded audio."
            f"</audio>"
        )


class ResourceBodyBlock(blocks.StreamBlock):
    paragraph = blocks.RichTextBlock(
        features=["h2", "h3", "bold", "italic", "ol", "ul", "link", "hr"],
        icon="pilcrow",
    )
    image = ImageChooserBlock(icon="image")
    document = DocumentChooserBlock(icon="doc-full")
    video = VideoMediaBlock(icon="media")
    embed = EmbedBlock(
        icon="media",
        help_text="Paste a YouTube or Vimeo URL to embed it",
    )

    class Meta:
        block_counts = {}


# ---------------------------------------------------------------------------
# File attachments — sit alongside the body so editors can attach extra files
# ---------------------------------------------------------------------------

class ResourceDocument(Orderable):
    page = ParentalKey("resources.ResourcePage", related_name="documents")
    document = models.ForeignKey(
        "wagtaildocs.Document",
        on_delete=models.CASCADE,
        related_name="+",
    )
    label = models.CharField(
        max_length=120,
        blank=True,
        help_text="Optional. Defaults to the document's filename if blank.",
    )

    panels = [
        FieldPanel("document"),
        FieldPanel("label"),
    ]

    @property
    def display_label(self):
        return self.label or self.document.title


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

class ResourcePage(Page):
    """A single learning resource."""

    intro = models.CharField(
        max_length=300,
        blank=True,
        help_text="One-sentence summary shown on listing pages",
    )

    cover_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    grade_levels = ParentalManyToManyField(
        "resources.GradeLevel",
        blank=True,
        related_name="resources",
    )
    subjects = ParentalManyToManyField(
        "resources.Subject",
        blank=True,
        related_name="resources",
    )
    resource_type = models.ForeignKey(
        "resources.ResourceType",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resources",
    )
    duration = models.ForeignKey(
        "resources.Duration",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resources",
    )

    tags = ClusterTaggableManager(through=ResourcePageTag, blank=True)

    body = StreamField(ResourceBodyBlock(), blank=True, use_json_field=True)

    # Wagtail admin layout
    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        FieldPanel("cover_image"),
        MultiFieldPanel(
            [
                FieldPanel("grade_levels"),
                FieldPanel("subjects"),
                FieldPanel("resource_type"),
                FieldPanel("duration"),
                FieldPanel("tags"),
            ],
            heading="Categorization",
        ),
        FieldPanel("body"),
        InlinePanel("documents", label="Attached files (PDFs, etc.)"),
    ]

    search_fields = Page.search_fields + [
        index.SearchField("intro"),
        index.SearchField("body"),
        index.RelatedFields("subjects", [index.SearchField("name")]),
        index.RelatedFields("grade_levels", [index.SearchField("name")]),
        index.RelatedFields("resource_type", [index.SearchField("name")]),
    ]

    parent_page_types = ["resources.ResourceIndexPage"]
    subpage_types = []

    def serve(self, request, *args, **kwargs):
        # Record a VIEW event before rendering. Wrapped in try/except via
        # the analytics service so failures here can never break the page.
        from analytics.models import MediaEvent
        from analytics.services import record_event

        record_event(MediaEvent.VIEW, self, request=request, label=self.title)
        return super().serve(request, *args, **kwargs)


# ---------------------------------------------------------------------------
# ResourceIndexPage — the browse / filter view
# ---------------------------------------------------------------------------

class ResourceIndexPage(Page):
    """A listing page that shows all child ResourcePages with filters."""

    intro = RichTextField(blank=True, features=["bold", "italic", "link"])

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
    ]

    parent_page_types = ["home.HomePage"]
    subpage_types = ["resources.ResourcePage"]

    PER_PAGE = 18

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)

        resources = (
            ResourcePage.objects.live()
            .descendant_of(self)
            .select_related("resource_type", "duration", "cover_image")
            .prefetch_related("grade_levels", "subjects", "tags")
            .order_by("-first_published_at")
        )

        # Filter parameters from the querystring
        grade = request.GET.get("grade", "").strip()
        subject = request.GET.get("subject", "").strip()
        rtype = request.GET.get("type", "").strip()
        dur = request.GET.get("duration", "").strip()
        tag = request.GET.get("tag", "").strip()
        q = request.GET.get("q", "").strip()

        if grade:
            resources = resources.filter(grade_levels__slug=grade)
        if subject:
            resources = resources.filter(subjects__slug=subject)
        if rtype:
            resources = resources.filter(resource_type__slug=rtype)
        if dur:
            resources = resources.filter(duration__slug=dur)
        if tag:
            resources = resources.filter(tags__slug=tag)
        if q:
            resources = resources.search(q)
            # search() returns a queryset-like object that we still paginate
        else:
            resources = resources.distinct()

        paginator = Paginator(resources, self.PER_PAGE)
        page_number = request.GET.get("page", 1)
        try:
            page_obj = paginator.page(page_number)
        except PageNotAnInteger:
            page_obj = paginator.page(1)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages)

        context.update(
            {
                "resources": page_obj.object_list,
                "page_obj": page_obj,
                "paginator": paginator,
                "grade_levels": GradeLevel.objects.all(),
                "subjects": Subject.objects.all(),
                "resource_types": ResourceType.objects.all(),
                "durations": Duration.objects.all(),
                "active_filters": {
                    "grade": grade,
                    "subject": subject,
                    "type": rtype,
                    "duration": dur,
                    "tag": tag,
                    "q": q,
                },
            }
        )
        return context
