from django.shortcuts import get_object_or_404

from common.response import ApiResponse
from orders.models import Order
from orders.serializers import OrderSerializer, OrderEventSerializer
from orders.services import create_order_with_event
from orders.views.base import BaseAPIView


class OrderCreateView(BaseAPIView):
    def get_serializer_class(self):
        return OrderSerializer

    def post(self, request):
        serializer_class = self.get_serializer_class()
        serializer = serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = create_order_with_event(
            customer_name=serializer.validated_data["customer_name"],
            amount=serializer.validated_data["amount"],
        )

        return ApiResponse.created(data=serializer_class(order).data)


class OrderDetailView(BaseAPIView):
    """GET /api/orders/<uuid>"""

    def get_serializer_class(self):
        return OrderSerializer

    def get(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        serializer_class = self.get_serializer_class()
        return ApiResponse.success(data=serializer_class(order).data)
    


class OrderEventListView(BaseAPIView):
    """GET /api/orders/<uuid>/events — the audit trail for one order."""

    def get_serializer_class(self):
        return OrderEventSerializer

    def get(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        serializer_class = self.get_serializer_class()
        events = order.events.all()
        return ApiResponse.success(data=serializer_class(events, many=True).data)