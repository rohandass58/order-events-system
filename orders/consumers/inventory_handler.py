"""
Simulates an inventory service reacting to OrderCreated — reserving
stock. This is intentionally a SEPARATE consumer from the order-status
worker (lambda_handler.py) — inventory doesn't need to know or care
whether the order status transition succeeded; it just reacts to the
fact that an order was created.
"""

import json
import logging

logger = logging.getLogger("orders")


def handler(event: dict, context=None) -> dict:
    processed = 0
    failures = []

    for record in event["Records"]:
        try:
            _process_record(record)
            processed += 1
        except Exception as e:
            logger.exception("Inventory handler failed on record: %s", record)
            failures.append({"record": record, "error": str(e)})

    return {"processed": processed, "failed": len(failures), "failures": failures}


def _process_record(record: dict):
    body = json.loads(record["body"])
    if body["event_type"] != "OrderCreated":
        return

    payload = body["payload"]
    logger.info(
        "[Inventory] Reserving stock for order %s (%s, $%s)",
        payload["order_id"], payload["customer_name"], payload["amount"],
    )
    # Real logic would live here: decrement stock counts, check
    # availability, etc. We're demonstrating the ARCHITECTURE, not
    # building a real inventory system — so this is intentionally a stub.