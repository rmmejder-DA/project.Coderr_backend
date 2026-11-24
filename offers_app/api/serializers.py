"""Serializers for offers and their pricing tiers."""
from django.db import transaction
from rest_framework import serializers

from offers_app.models import Offer, OfferDetail


class OfferDetailSerializer(serializers.ModelSerializer):
    """Full representation of one pricing tier."""

    features = serializers.ListField(child=serializers.CharField(max_length=255), allow_empty=False)

    class Meta:
        model = OfferDetail
        fields = ['id', 'offer_type', 'title', 'revisions', 'delivery_time_in_days', 'price', 'features']


class OfferSerializer(serializers.ModelSerializer):
    """Offer with its three nested details; nested details are written in the same request."""

    details = OfferDetailSerializer(many=True)
    min_price = serializers.SerializerMethodField()
    min_delivery_time = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        fields = [
            'id', 'title', 'description', 'image', 'details', 'min_price',
            'min_delivery_time', 'user', 'created_at', 'updated_at',
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']

    def validate_details(self, value):
        """Require exactly one detail for each offer type."""
        offer_types = sorted(detail['offer_type'] for detail in value)
        if offer_types != sorted(OfferDetail.OfferType.values):
            raise serializers.ValidationError('Provide exactly one detail each for basic, standard and premium.')
        return value

    def get_min_price(self, obj):
        """Return the lowest price among the offer's details."""
        return min((detail.price for detail in obj.details.all()), default=None)

    def get_min_delivery_time(self, obj):
        """Return the shortest delivery time among the offer's details."""
        return min((detail.delivery_time_in_days for detail in obj.details.all()), default=None)

    @transaction.atomic
    def create(self, validated_data):
        """Create the offer together with its details."""
        details = validated_data.pop('details')
        offer = Offer.objects.create(**validated_data)
        OfferDetail.objects.bulk_create([OfferDetail(offer=offer, **detail) for detail in details])
        return offer

    @transaction.atomic
    def update(self, instance, validated_data):
        """Update the offer and the details matched by their offer type."""
        details = validated_data.pop('details', [])
        for attribute, value in validated_data.items():
            setattr(instance, attribute, value)
        instance.save()
        for detail in details:
            offer_type = detail.pop('offer_type')
            OfferDetail.objects.update_or_create(offer=instance, offer_type=offer_type, defaults=detail)
        return instance
