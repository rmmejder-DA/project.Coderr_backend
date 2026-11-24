"""Serializers for orders."""
from django.db import transaction
from rest_framework import serializers

from offers_app.models import OfferDetail
from orders_app.models import Order

ORDER_FIELDS = [
    'id', 'title', 'revisions', 'delivery_time_in_days', 'price', 'features', 'status',
    'customer_user', 'business_user', 'created_at', 'updated_at',
]


class OrderSerializer(serializers.ModelSerializer):
    """Order with a snapshot of the offer detail taken at purchase time."""

    offer_detail_id = serializers.PrimaryKeyRelatedField(
        queryset=OfferDetail.objects.all(),
        source='offer_detail',
        write_only=True,
    )

    class Meta:
        model = Order
        fields = ORDER_FIELDS + ['offer_detail_id']
        read_only_fields = [
            'title', 'revisions', 'delivery_time_in_days', 'price', 'features',
            'status', 'customer_user', 'business_user', 'created_at', 'updated_at',
        ]

    @transaction.atomic
    def create(self, validated_data):
        """Copy the chosen offer detail into a new order for the requesting customer."""
        detail = validated_data.pop('offer_detail')
        return Order.objects.create(
            customer_user=self.context['request'].user,
            business_user=detail.offer.user,
            offer_detail=detail,
            title=detail.title,
            revisions=detail.revisions,
            delivery_time_in_days=detail.delivery_time_in_days,
            price=detail.price,
            features=detail.features,
        )


class OrderStatusSerializer(serializers.ModelSerializer):
    """Exposes only the status as writable; the rest of the order is returned read-only."""

    class Meta:
        model = Order
        fields = ORDER_FIELDS
        read_only_fields = [field for field in ORDER_FIELDS if field != 'status']
