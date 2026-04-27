"""
One-shot bootstrap command run after the very first `migrate`.

It does three things:

1. Seeds the taxonomy snippets (grade levels, subjects, resource types, durations)
   with starter values so the catalog is usable immediately.
2. Replaces Wagtail's default "Welcome" homepage with our HomePage.
3. Creates a ResourceIndexPage child called "Resources" as the catalog root.

Idempotent — safe to run more than once.
"""

from django.core.management.base import BaseCommand
from django.utils.text import slugify

from wagtail.models import Page, Site

from home.models import HomePage
from resources.models import (
    Duration,
    GradeLevel,
    ResourceIndexPage,
    ResourceType,
    Subject,
)


GRADE_LEVELS = [
    ("K-2", 10),
    ("3-5", 20),
    ("6-8", 30),
    ("9-12", 40),
    ("Higher Education", 50),
]

SUBJECTS = [
    "Science",
    "Math",
    "Engineering",
    "Technology",
    "Reading",
    "Art",
    "Social Studies",
]

RESOURCE_TYPES = [
    "Lesson plan",
    "Activity",
    "Slide deck",
    "Video",
    "Worksheet",
    "Reading",
    "Assessment",
]

DURATIONS = [
    ("Under 30 min", 10),
    ("30–60 min", 20),
    ("Multi-session", 30),
]


class Command(BaseCommand):
    help = "Seed taxonomies and replace Wagtail's default homepage with the LSC HomePage."

    def handle(self, *args, **options):
        self._seed_taxonomies()
        self._bootstrap_pages()
        self.stdout.write(self.style.SUCCESS("Done. Visit http://127.0.0.1:8000/ to see your site."))

    # ----- taxonomies ----------------------------------------------------
    def _seed_taxonomies(self):
        for name, sort_order in GRADE_LEVELS:
            GradeLevel.objects.update_or_create(
                slug=slugify(name),
                defaults={"name": name, "sort_order": sort_order},
            )
        for i, name in enumerate(SUBJECTS):
            Subject.objects.update_or_create(
                slug=slugify(name),
                defaults={"name": name, "sort_order": i * 10},
            )
        for i, name in enumerate(RESOURCE_TYPES):
            ResourceType.objects.update_or_create(
                slug=slugify(name),
                defaults={"name": name, "sort_order": i * 10},
            )
        for name, sort_order in DURATIONS:
            Duration.objects.update_or_create(
                slug=slugify(name),
                defaults={"name": name, "sort_order": sort_order},
            )
        self.stdout.write(self.style.SUCCESS("Seeded grade levels, subjects, types, durations."))

    # ----- pages ---------------------------------------------------------
    def _bootstrap_pages(self):
        # If a HomePage already exists, don't recreate it.
        home = HomePage.objects.first()
        if home is None:
            root = Page.objects.get(depth=1)  # Wagtail's invisible root
            # Remove the default "Welcome" page that ships with Wagtail, if present.
            old_home = (
                Page.objects.filter(depth=2)
                .exclude(content_type__app_label="home", content_type__model="homepage")
                .first()
            )
            home = HomePage(
                title="LSC Learning Resources",
                slug="home",
                hero_heading="Learning Resources",
                hero_subheading="A growing library of lessons, activities, and media for our team.",
            )
            root.add_child(instance=home)
            home.save_revision().publish()

            # Repoint the default Site to our new home and remove the old page.
            site = Site.objects.first()
            if site:
                site.root_page = home
                site.site_name = "LSC Learning Resources"
                site.save()
            if old_home and old_home.pk != home.pk:
                old_home.delete()
            self.stdout.write(self.style.SUCCESS("Created HomePage and pointed the site at it."))
        else:
            self.stdout.write("HomePage already exists; leaving it alone.")

        # Create the ResourceIndexPage if it isn't there yet.
        if not ResourceIndexPage.objects.descendant_of(home).exists():
            index = ResourceIndexPage(
                title="Resources",
                slug="resources",
                intro="<p>Browse the full library. Filter by grade level, subject, type, or duration.</p>",
            )
            home.add_child(instance=index)
            index.save_revision().publish()
            self.stdout.write(self.style.SUCCESS("Created ResourceIndexPage at /resources/."))
        else:
            self.stdout.write("ResourceIndexPage already exists; leaving it alone.")
