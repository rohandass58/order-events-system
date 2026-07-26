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
            logger.exception("Analytics handler failed on record: %s", record)
            failures.append({"record": record, "error": str(e)})

    return {"processed": processed, "failed": len(failures), "failures": failures}


def _process_record(record: dict):
    body = json.loads(record["body"])
    payload = body["payload"]
    logger.info(
        "[Analytics] Logging metric: order_created amount=$%s",
        payload.get("amount", "?"),
    )