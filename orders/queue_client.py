"""
The only module that talks to Redis for publishing. Now fans out to
multiple queues instead of pushing to one — simulating SNS topic ->
multiple SQS subscriber queues.
"""

import json
import logging

import redis
from django.conf import settings

logger = logging.getLogger("orders")

_redis_client = None


def get_redis_client():
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=0,
            decode_responses=True,
        )
    return _redis_client


def publish_to_queue(event) -> bool:
    """
    Fans this event out to every subscriber queue. Returns True only if
    ALL pushes succeeded — a partial fan-out (2 out of 3 queues got it)
    is still a failure state we want the outbox's published=False path
    to catch and retry, same as before.

    This mirrors a real limitation of SNS fan-out too, worth knowing:
    SNS delivers to each subscriber independently, and a failure to one
    subscriber doesn't roll back delivery to the others — so "exactly
    which subscribers got it" can genuinely differ in real systems.
    We keep it simple here: all-or-nothing from the outbox's perspective,
    logging individual failures for visibility.
    """
    client = get_redis_client()

    message = json.dumps({
        "event_id": str(event.id),
        "event_type": event.event_type,
        "payload": event.payload,
        "created_at": event.created_at.isoformat(),
        "retry_count": 0,
    })

    all_succeeded = True
    for subscriber_name, queue_name in settings.ORDER_EVENT_SUBSCRIBERS.items():
        try:
            client.lpush(queue_name, message)
        except redis.RedisError:
            logger.error(
                "Failed to push event %s to subscriber '%s' (%s)",
                event.id, subscriber_name, queue_name, exc_info=True,
            )
            all_succeeded = False

    return all_succeeded