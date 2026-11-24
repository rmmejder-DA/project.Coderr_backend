"""Serializers for orders."""
from django.db import transaction
from rest_framework import serializers

from offers_app.models import OfferDetail
from orders_app.models import Order

ORDER_FIELDS = [
    'id', 'title', 'revisions', 'delivery_time_in_days', 'price', 'features', 'status',
    'customer_user', 'business_user', 'created_at', 'updated_at', 'offer_type',
]


class OrderSerializer(serializers.ModelSerializer):
    """Order with a snapshot of the offer detail taken at purchase time."""

    offer_detail_id = serializers.PrimaryKeyRelatedField(
        queryset=OfferDetail.objects.all(),
        source='offer_detail',
        write_only=True,
    )
    offer_type = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ORDER_FIELDS + ['offer_detail_id']
        read_only_fields = [
            'title', 'revisions', 'delivery_time_in_days', 'price', 'features',
            'status', 'customer_user', 'business_user', 'created_at', 'updated_at', 'offer_type',
        ]

    def get_offer_type(self, obj):
        """Return the offer_type from the linked offer_detail if available."""
        return obj.offer_detail.offer_type if obj.offer_detail else None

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

    offer_type = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ORDER_FIELDS
        read_only_fields = [field for field in ORDER_FIELDS if field != 'status']

    def get_offer_type(self, obj):
        """Return the offer_type from the linked offer_detail if available."""
        return obj.offer_detail.offer_type if obj.offer_detail else None
