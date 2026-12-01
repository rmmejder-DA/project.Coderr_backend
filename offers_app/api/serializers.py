"""Serializers for offers and their pricing tiers."""

from django.db import transaction
from rest_framework import serializers

from offers_app.models import Offer, OfferDetail

User = __import__("django.contrib.auth", fromlist=["get_user_model"]).get_user_model()

NEW_TIER_REQUIRED_FIELDS = ("title", "revisions", "delivery_time_in_days", "price")


class OfferDetailSerializer(serializers.ModelSerializer):
    """Full representation of one pricing tier."""

    features = serializers.ListField(
        child=serializers.CharField(max_length=255), allow_empty=False
    )

    class Meta:
        model = OfferDetail
        fields = [
            "id",
            "offer_type",
            "title",
            "revisions",
            "delivery_time_in_days",
            "price",
            "features",
        ]


class OfferDetailSummarySerializer(serializers.ModelSerializer):
    """Summary representation of one pricing tier with URL only."""

    url = serializers.SerializerMethodField()

    class Meta:
        model = OfferDetail
        fields = ["id", "url"]

    def get_url(self, obj):
        """Return the absolute URL to the offer detail."""
        request = self.context.get("request")
        if request:
            return request.build_absolute_uri(f"/api/offerdetails/{obj.id}/")
        return f"/api/offerdetails/{obj.id}/"


class UserDetailsSerializer(serializers.Serializer):
    """Subset of user fields for offer listings."""

    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)


class OfferListSerializer(serializers.ModelSerializer):
    """Offer for listing with full nested details; nested details are written in the same request."""

    details = OfferDetailSerializer(many=True)
    min_price = serializers.SerializerMethodField()
    min_delivery_time = serializers.SerializerMethodField()
    user_details = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        fields = [
            "id",
            "user",
            "title",
            "description",
            "image",
            "details",
            "min_price",
            "min_delivery_time",
            "created_at",
            "updated_at",
            "user_details",
        ]
        read_only_fields = ["user", "created_at", "updated_at"]

    def get_user_details(self, obj):
        """Return first_name, last_name, username from the offer's user."""
        return {
            "first_name": obj.user.first_name,
            "last_name": obj.user.last_name,
            "username": obj.user.username,
        }

    def get_min_price(self, obj):
        """Return the lowest price among the offer's details."""
        return min((detail.price for detail in obj.details.all()), default=None)

    def get_min_delivery_time(self, obj):
        """Return the shortest delivery time among the offer's details."""
        return min(
            (detail.delivery_time_in_days for detail in obj.details.all()), default=None
        )

    def validate_details(self, value):
        """Validate details based on operation (create requires all, update is optional)."""
        if not value:
            return value
        
        # PATCH is partial, so DRF does not enforce nested required fields; check them here.
        if any("offer_type" not in detail for detail in value):
            raise serializers.ValidationError("Each detail must include an offer_type.")
        if self.instance is not None:
            existing_types = set(self.instance.details.values_list("offer_type", flat=True))
            for detail in value:
                if detail["offer_type"] in existing_types:
                    continue
                missing = [field for field in NEW_TIER_REQUIRED_FIELDS if field not in detail]
                if missing:
                    raise serializers.ValidationError(
                        f"A new {detail['offer_type']} tier requires: {', '.join(missing)}."
                    )

        offer_types = sorted(detail["offer_type"] for detail in value)
        # Check for duplicates
        if len(offer_types) != len(set(offer_types)):
            raise serializers.ValidationError(
                "Cannot have duplicate offer_type values."
            )
        
        # Only require all three tiers for create operations
        if self.instance is None:  # This is a create operation
            if offer_types != sorted(OfferDetail.OfferType.values):
                raise serializers.ValidationError(
                    "Provide exactly one detail each for basic, standard and premium."
                )
        
        return value

    @transaction.atomic
    def create(self, validated_data):
        """Create the offer together with its details."""
        details = validated_data.pop("details")
        offer = Offer.objects.create(**validated_data)
        OfferDetail.objects.bulk_create(
            [OfferDetail(offer=offer, **detail) for detail in details]
        )
        return offer

    @transaction.atomic
    def update(self, instance, validated_data):
        """Update the offer and the details matched by their offer type."""
        details = validated_data.pop("details", [])
        for attribute, value in validated_data.items():
            setattr(instance, attribute, value)
        instance.save()
        for detail in details:
            offer_type = detail.pop("offer_type")
            OfferDetail.objects.update_or_create(
                offer=instance, offer_type=offer_type, defaults=detail
            )
        return instance


class OfferDetailViewSerializer(serializers.ModelSerializer):
    """Offer for detail view with summary details (id and URL only)."""

    details = OfferDetailSummarySerializer(many=True, read_only=True)
    min_price = serializers.SerializerMethodField()
    min_delivery_time = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        fields = [
            "id",
            "user",
            "title",
            "description",
            "image",
            "details",
            "min_price",
            "min_delivery_time",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["user", "created_at", "updated_at"]

    def get_min_price(self, obj):
        """Return the lowest price among the offer's details."""
        return min((detail.price for detail in obj.details.all()), default=None)

    def get_min_delivery_time(self, obj):
        """Return the shortest delivery time among the offer's details."""
        return min(
            (detail.delivery_time_in_days for detail in obj.details.all()), default=None
        )
