from django.urls import path
from orders.views.order_views import OrderCreateView, OrderDetailView, OrderEventListView

urlpatterns = [
    path("orders", OrderCreateView.as_view(), name="create-order"),
    path("orders/<uuid:order_id>", OrderDetailView.as_view(), name="get-order"),
    path("orders/<uuid:order_id>/events", OrderEventListView.as_view(), name="get-order-events"),
]