from django.contrib import admin
from orders.models import Order, OrderEvent

admin.site.register(Order)
admin.site.register(OrderEvent)