"""
Run with:
    python manage.py run_consumer inventory
    python manage.py run_consumer email
    python manage.py run_consumer analytics

One generic polling loop, parameterized by which subscriber queue to
drain and which handler module to invoke. This mirrors how, in real
AWS, you'd deploy the SAME kind of Lambda-polling infrastructure for
each subscriber, just pointed at a different queue and function.
"""

import importlib
import json
import logging

import redis
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

logger = logging.getLogger("orders")

HANDLER_MODULES = {
    "inventory": "orders.consumers.inventory_handler",
    "email": "orders.consumers.email_handler",
    "analytics": "orders.consumers.analytics_handler",
}


class Command(BaseCommand):
    help = "Runs a named subscriber's consumer loop against its own queue."

    def add_arguments(self, parser):
        parser.add_argument(
            "subscriber",
            choices=list(HANDLER_MODULES.keys()),
            help="Which subscriber to run (inventory, email, analytics).",
        )

    def handle(self, *args, **options):
        subscriber = options["subscriber"]
        queue_name = settings.ORDER_EVENT_SUBSCRIBERS[subscriber]
        handler_module = importlib.import_module(HANDLER_MODULES[subscriber])
        handler = handler_module.handler

        client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=0,
            decode_responses=True,
            socket_timeout=None,
            socket_connect_timeout=5,
        )

        self.stdout.write(self.style.SUCCESS(
            f"Consumer '{subscriber}' started, watching '{queue_name}'..."
        ))

        try:
            while True:
                _, message_body = client.brpop(queue_name, timeout=0)
                fake_sqs_event = {"Records": [{"body": message_body}]}
                result = handler(fake_sqs_event, context=None)
                self.stdout.write(f"  [{subscriber}] -> {result}")
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING(f"\nConsumer '{subscriber}' stopped (Ctrl+C)."))