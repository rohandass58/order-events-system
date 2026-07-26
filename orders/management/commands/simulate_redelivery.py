"""
Manually pushes the same OrderCreated event onto Redis TWICE, simulating
SQS's at-least-once redelivery (e.g. a worker crashing after processing
but before acknowledging/deleting the message).

Usage: python manage.py shell < simulate_redelivery.py
   or just paste into `python manage.py shell` interactively
"""

import json
import redis
from django.conf import settings
from orders.models import Order

# Create a fresh PENDING order directly (bypassing the API, for speed)
order = Order.objects.create(customer_name="Redelivery Test", amount="55.00")
print(f"Created order {order.id}, status={order.status}")

client = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0, decode_responses=True)

message = json.dumps({
    "event_id": "duplicate-test-event",
    "event_type": "OrderCreated",
    "payload": {
        "order_id": str(order.id),
        "customer_name": order.customer_name,
        "amount": str(order.amount),
    },
    "created_at": order.created_at.isoformat(),
})

# Push the SAME message twice — this is the redelivery simulation
client.lpush(settings.ORDERS_QUEUE_NAME, message)
client.lpush(settings.ORDERS_QUEUE_NAME, message)
print("Pushed the same OrderCreated event twice onto the queue.")
print(f"Watch your run_worker terminal — order_id = {order.id}")