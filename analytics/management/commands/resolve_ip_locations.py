"""
Resolve any IP addresses we've recorded but haven't looked up yet.

Run on a schedule (cron, ECS scheduled task, etc.):

    python manage.py resolve_ip_locations

By default it resolves up to 200 IPs per run, sleeping 1.5s between calls
to stay under ip-api.com's free-tier rate limit (45 req/min).
"""

import time

from django.core.management.base import BaseCommand

from analytics.services import pending_ips, resolve_ip


class Command(BaseCommand):
    help = "Resolve pending IP addresses to country/city via ip-api.com."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=200)
        parser.add_argument("--sleep", type=float, default=1.5)

    def handle(self, *args, **options):
        limit = options["limit"]
        sleep_for = options["sleep"]

        resolved = 0
        while resolved < limit:
            batch = pending_ips(limit=min(40, limit - resolved))
            if not batch:
                break
            for loc in batch:
                resolve_ip(loc.ip)
                resolved += 1
                time.sleep(sleep_for)

        self.stdout.write(self.style.SUCCESS(f"Resolved {resolved} IP(s)."))
