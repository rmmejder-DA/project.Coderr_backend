"""Views for orders and order counts."""
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from orders_app.api.permissions import IsOrderBusinessUser
from orders_app.api.serializers import OrderSerializer, OrderStatusSerializer
from orders_app.models import Order
from profile_app.api.permissions import IsCustomerUserOnCreate


class OrderListView(generics.ListCreateAPIView):
    """Lists the orders the user is involved in; only customers may place orders."""

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsCustomerUserOnCreate]

    def get_queryset(self):
        user = self.request.user
        return Order.objects.filter(Q(customer_user=user) | Q(business_user=user))


class OrderDetailView(generics.UpdateAPIView):
    """Lets the business user of an order change its status; only PATCH is allowed."""

    queryset = Order.objects.all()
    serializer_class = OrderStatusSerializer
    permission_classes = [IsAuthenticated, IsOrderBusinessUser]
    http_method_names = ['patch', 'options']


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
