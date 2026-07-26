"""
Fires a burst of realistic-looking orders at the API rapidly, using Faker
to generate varied customer names and amounts, so you can watch the
event-driven pipeline handle real concurrent load instead of one curl
at a time.

Usage: python simulate_load.py [num_orders] [delay_between_requests]
Example: python simulate_load.py 50 0.05
"""

import sys
import time
import requests
from decimal import Decimal
from faker import Faker

fake = Faker()

API_URL = "http://localhost:8000/api/orders"


def generate_order():
    """
    A realistic-ish order payload. Faker gives us varied, human-looking
    data instead of "Test Order 1", "Test Order 2" — which matters for
    actually feeling like a real system under load, not a toy loop.
    """
    return {
        "customer_name": fake.name(),
        "amount": str(Decimal(fake.pydecimal(left_digits=3, right_digits=2, positive=True))),
    }


def main():
    num_orders = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    delay = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1

    print(f"Firing {num_orders} orders at {API_URL}, {delay}s apart...\n")

    succeeded = 0
    failed = 0
    start = time.time()

    for i in range(num_orders):
        payload = generate_order()
        try:
            resp = requests.post(API_URL, json=payload, timeout=5)
            if resp.status_code == 201:
                succeeded += 1
                data = resp.json()["data"]
                print(f"[{i+1}/{num_orders}] 201 — {data['customer_name']} — ${data['amount']} — id={data['id'][:8]}...")
            else:
                failed += 1
                print(f"[{i+1}/{num_orders}] FAILED ({resp.status_code}): {resp.text[:200]}")
        except requests.RequestException as e:
            failed += 1
            print(f"[{i+1}/{num_orders}] ERROR: {e}")

        time.sleep(delay)

    elapsed = time.time() - start
    print(f"\nDone in {elapsed:.2f}s — {succeeded} succeeded, {failed} failed")
    print(f"Throughput: {num_orders / elapsed:.1f} orders/sec")


if __name__ == "__main__":
    main()