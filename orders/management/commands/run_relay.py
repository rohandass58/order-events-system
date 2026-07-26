"""
Run with: python manage.py run_relay

Finds OrderEvent rows that were durably written to Postgres but never
successfully reached Redis (published=False) — e.g. because Redis was
down at the moment we tried to publish — and retries them.

This is what makes the outbox pattern actually self-healing, not just
"data isn't lost." Without this, a Redis outage at the wrong moment
would silently strand orders in PENDING forever.

In a real production deployment, this would typically run as a
scheduled job (a Kubernetes CronJob, a Celery Beat task, or an AWS
EventBridge-triggered Lambda) every N seconds/minutes — not a
永久 while-True loop like we're using for local simplicity here.
"""

import time
import logging

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from orders.models import OrderEvent
from orders.queue_client import publish_to_queue

logger = logging.getLogger("orders")


class Command(BaseCommand):
    help = "Retries publishing any OrderEvent rows stuck at published=False."

    def add_arguments(self, parser):
        parser.add_argument(
            "--interval",
            type=int,
            default=10,
            help="Seconds between relay sweeps (default: 10).",
        )
        parser.add_argument(
            "--once",
            action="store_true",
            help="Run a single sweep and exit, instead of looping forever.",
        )

    def handle(self, *args, **options):
        interval = options["interval"]
        run_once = options["once"]

        self.stdout.write(self.style.SUCCESS("Relay started."))

        try:
            while True:
                self._sweep()
                if run_once:
                    break
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\nRelay stopped (Ctrl+C)."))

    def _sweep(self):
        stranded = OrderEvent.objects.filter(published=False).order_by("created_at")
        count = stranded.count()

        if count == 0:
            logger.info("Relay sweep: no stranded events.")
            return

        logger.info("Relay sweep: found %d stranded event(s). Retrying...", count)

        recovered = 0
        for event in stranded:
            success = publish_to_queue(event)
            if success:
                event.published = True
                event.published_at = timezone.now()
                event.save(update_fields=["published", "published_at"])
                recovered += 1
                logger.info("Relay: recovered event %s (%s)", event.id, event.event_type)
            else:
                logger.warning("Relay: still failing to publish event %s", event.id)

        logger.info("Relay sweep complete: %d/%d recovered.", recovered, count)