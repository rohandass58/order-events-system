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
            logger.exception("Email handler failed on record: %s", record)
            failures.append({"record": record, "error": str(e)})

    return {"processed": processed, "failed": len(failures), "failures": failures}


def _process_record(record: dict):
    body = json.loads(record["body"])
    if body["event_type"] != "OrderCreated":
        return

    payload = body["payload"]
    logger.info(
        "[Email] Sending confirmation to %s for order %s",
        payload["customer_name"], payload["order_id"],
    )