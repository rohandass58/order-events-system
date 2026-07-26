"""
FOR DEMONSTRATION ONLY — not part of the real event pipeline.
Run with:
    python manage.py demo_race_condition            (broken version)
    python manage.py demo_race_condition --fixed     (fixed version)

Simulates two workers both picking up an event for the SAME order at
nearly the same instant, using threads to force the race deterministically
instead of hoping it happens naturally.
"""

import threading
import time

from django.core.management.base import BaseCommand
from django.db import transaction

from orders.models import Order, OrderEvent


def broken_process(order_id, worker_name):
    """
    Deliberately missing select_for_update(). The time.sleep(0.5) stands
    in for real work that would naturally create this gap in production —
    a payment gateway call, another DB query, anything. The gap itself is
    the point, not the sleep().
    """
    order = Order.objects.get(id=order_id)  # plain read, no lock
    print(f"[{worker_name}] read status = {order.status}")

    if order.status != Order.Status.PENDING:
        print(f"[{worker_name}] already {order.status} — skipping")
        return

    time.sleep(0.5)  # simulated work happening between read and write

    order.status = Order.Status.PROCESSING
    order.save(update_fields=["status"])
    print(f"[{worker_name}] wrote status = PROCESSING")

    OrderEvent.objects.create(
        order=order,
        event_type="OrderProcessing",
        payload={"handled_by": worker_name},
        published=True,
    )


def fixed_process(order_id, worker_name):
    """
    Same logic, but the SELECT and the UPDATE are wrapped in one atomic
    transaction, and the SELECT uses select_for_update() to take a row
    lock. The second worker's SELECT will physically block here until
    the first worker's transaction commits — so it can never read a
    stale PENDING status.
    """
    with transaction.atomic():
        print(f"[{worker_name}] attempting to acquire lock...")
        order = Order.objects.select_for_update().get(id=order_id)
        print(f"[{worker_name}] lock acquired, read status = {order.status}")

        if order.status != Order.Status.PENDING:
            print(f"[{worker_name}] already {order.status} — skipping")
            return

        time.sleep(0.5)  # same simulated work, now happening WHILE holding the lock

        order.status = Order.Status.PROCESSING
        order.save(update_fields=["status"])
        print(f"[{worker_name}] wrote status = PROCESSING")

        OrderEvent.objects.create(
            order=order,
            event_type="OrderProcessing",
            payload={"handled_by": worker_name},
            published=True,
        )
    # lock is released here, automatically, when the `with` block exits
    # and the transaction commits


class Command(BaseCommand):
    help = "Demonstrates a race condition, and its fix, with two 'workers' processing the same order concurrently."

    def add_arguments(self, parser):
        parser.add_argument(
            "--fixed",
            action="store_true",
            help="Use the select_for_update() version instead of the broken one.",
        )

    def handle(self, *args, **options):
        order = Order.objects.create(customer_name="Race Test", amount="10.00")
        print(f"Created order {order.id}, status=PENDING\n")

        target = fixed_process if options["fixed"] else broken_process
        label = "FIXED (select_for_update)" if options["fixed"] else "BROKEN (no lock)"
        print(f"--- Running {label} version ---\n")

        t1 = threading.Thread(target=target, args=(order.id, "Worker-A"))
        t2 = threading.Thread(target=target, args=(order.id, "Worker-B"))

        t1.start()
        t2.start()
        t1.join()
        t2.join()

        count = order.events.filter(event_type="OrderProcessing").count()
        print(f"\nOrderProcessing events created for this ONE order: {count}")
        if count == 1:
            print("Correct — only one worker actually processed it.")
        else:
            print("BUG — both workers processed it. This is the race condition.")