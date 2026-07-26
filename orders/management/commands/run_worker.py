import redis
from django.conf import settings
from django.core.management.base import BaseCommand

from orders.lambda_handler import handler


class Command(BaseCommand):
    help = "Polls Redis and invokes the Lambda-shaped handler for each message."

    def handle(self, *args, **options):
        client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=0,
            decode_responses=True,
            socket_timeout=None,       # disable client-side socket read timeout entirely
            socket_connect_timeout=5,  # still time out if it can't even connect
        )

        self.stdout.write(self.style.SUCCESS("Worker started. Waiting for events..."))

        try:
            while True:
                result = client.brpop(settings.ORDERS_QUEUE_NAME, timeout=0)
                if result is None:
                    continue  # shouldn't happen with timeout=0, but safe to guard

                _, message_body = result
                fake_sqs_event = {"Records": [{"body": message_body}]}

                output = handler(fake_sqs_event, context=None)
                self.stdout.write(f"  -> {output}")

        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\nWorker stopped (Ctrl+C)."))