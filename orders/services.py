from django.db import transaction
from django.utils import timezone

from orders.models import Order, OrderEvent
from orders.queue_client import publish_to_queue


def create_order_with_event(*, customer_name: str, amount) -> Order:
    with transaction.atomic():
        order = Order.objects.create(customer_name=customer_name, amount=amount)

        event = OrderEvent.objects.create(
            order=order,
            event_type="OrderCreated",
            payload={
                "order_id": str(order.id),
                "customer_name": order.customer_name,
                "amount": str(order.amount),
            },
            published=False,
        )

        # transaction.on_commit() schedules this function to run ONLY IF
        # the enclosing transaction actually commits successfully. If
        # anything later in this `atomic()` block raised an exception and
        # rolled back, this callback would simply never fire — meaning we
        # can never push a "phantom" event for an Order that doesn't
        # actually exist in the database. This is the exact mechanism
        # that keeps Postgres and Redis consistent with each other.
        transaction.on_commit(lambda: _publish_and_mark(event))

    return order


def _publish_and_mark(event: OrderEvent):
    """
    Runs after commit. If this succeeds, flip published=True. If it
    fails, we deliberately do nothing more right now — the row just sits
    as published=False, and Phase 6's relay job will pick it up later.
    """
    success = publish_to_queue(event)
    if success:
        event.published = True
        event.published_at = timezone.now()
        event.save(update_fields=["published", "published_at"])