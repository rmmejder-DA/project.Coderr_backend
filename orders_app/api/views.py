"""Views for orders and order counts."""
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.mixins import ExampleDataMixin
from orders_app.api.permissions import IsOrderBusinessUser
from orders_app.api.serializers import OrderSerializer, OrderStatusSerializer
from orders_app.models import Order
from profile_app.api.permissions import IsCustomerUserOnCreate


class OrderViewSet(ExampleDataMixin, viewsets.ModelViewSet):
    """Lists the orders the user is involved in; only customers may place orders."""

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsCustomerUserOnCreate]
    http_method_names = ['get', 'post', 'patch', 'options']

    def get_queryset(self):
        user = self.request.user
        return Order.objects.filter(Q(customer_user=user) | Q(business_user=user))

    def get_serializer_class(self):
        """Use OrderStatusSerializer for PATCH, OrderSerializer otherwise."""
        if self.request.method == 'PATCH':
            return OrderStatusSerializer
        return OrderSerializer

    def get_permissions(self):
        """Apply IsOrderBusinessUser only for PATCH."""
        if self.request.method == 'PATCH':
            return [IsAuthenticated(), IsOrderBusinessUser()]
        return super().get_permissions()

    def get_initial_data(self):
        """Return example data for BrowsableAPI forms."""
        if self.request.method == 'POST':
            return {
                'offer_id': 1,
            }
        elif self.request.method == 'PATCH':
            return {
                'status': 'in_progress',
            }
        return {}


class OrderCountView(APIView):
    """Counts a business user's orders in a given status."""

    permission_classes = [IsAuthenticated]
    status_value = Order.Status.IN_PROGRESS
    count_key = 'order_count'

    def get(self, request, pk):
        """Return the number of orders with the configured status for the business user."""
        business_user = get_object_or_404(get_user_model(), pk=pk)
        count = Order.objects.filter(business_user=business_user, status=self.status_value).count()
        return Response({self.count_key: count})


class CompletedOrderCountView(OrderCountView):
    """Counts a business user's completed orders."""

    status_value = Order.Status.COMPLETED
    count_key = 'completed_order_count'

