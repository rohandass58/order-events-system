"""
This module contains ONLY business logic — it never imports redis, never
knows about BRPOP or LPUSH. Shaped to be deploy-ready as a real AWS
Lambda function with an SQS trigger, with zero modification.
"""

import json
import logging

from django.db import transaction

from orders.models import Order, OrderEvent

logger = logging.getLogger(__name__)


def handler(event: dict, context=None) -> dict:
    """
    event["Records"] is exactly the shape AWS hands a Lambda function
    triggered by SQS — a list of messages. AWS can batch up to 10 SQS
    messages into a single Lambda invocation, which is why this is a
    list, not a single message.

    We process each record independently and catch exceptions per-record
    (not per-batch) — one malformed message must not prevent the other 9
    in the same batch from being processed.
    """
    processed = 0
    failed = 0

    for record in event["Records"]:
        try:
            _process_record(record)
            processed += 1
        except Exception:
            logger.exception("Failed to process record: %s", record)
            failed += 1
            # In real SQS: NOT deleting this message means it becomes
            # visible again after the visibility timeout and is retried
            # automatically. We simulate a version of that in a later phase.

    return {"processed": processed, "failed": failed}


def _process_record(record: dict):
    body = json.loads(record["body"])
    event_type = body["event_type"]
    payload = body["payload"]
    event_id = body["event_id"]

    logger.info("Processing %s (event_id=%s)", event_type, event_id)

    if event_type == "OrderCreated":
        _handle_order_created(payload)
    else:
        logger.warning("Unknown event_type: %s — ignoring", event_type)


def _handle_order_created(payload: dict):
    """
    Moves the order from PENDING to PROCESSING.
    NOTE: this uses a plain .get() for now, deliberately, WITHOUT row
    locking. In Phase 7 we will break this on purpose with a real
    concurrency test, then fix it with select_for_update() — you'll see
    exactly why the lock is necessary instead of just being told to add it.
    """
    order_id = payload["order_id"]

    with transaction.atomic():
        order = Order.objects.select_for_update().get(id=order_id)


        if order.status != Order.Status.PENDING:
            logger.info("Order %s already %s — skipping", order_id, order.status)
            return

        order.status = Order.Status.PROCESSING
        order.save(update_fields=["status", "updated_at"])

        OrderEvent.objects.create(
            order=order,
            event_type="OrderProcessing",
            payload={"order_id": str(order.id)},
            published=True,  
        )

    logger.info("Order %s moved to PROCESSING", order_id)