"""Serializers for reviews."""
from django.contrib.auth import get_user_model
from rest_framework import serializers

from profile_app.api.permissions import user_has_type
from profile_app.models import Profile
from reviews_app.models import Review


class ReviewSerializer(serializers.ModelSerializer):
    """Review written by the requesting customer about a business user."""

    business_user = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.all())

    class Meta:
        model = Review
        fields = ['id', 'business_user', 'reviewer', 'rating', 'description', 'created_at', 'updated_at']
        read_only_fields = ['reviewer', 'created_at', 'updated_at']

    def validate_business_user(self, value):
        """Reject non-business targets and a second review of the same business by the same reviewer."""
        if not user_has_type(value, Profile.UserType.BUSINESS):
            raise serializers.ValidationError('Reviews can only be written for business users.')
        reviewer = self.context['request'].user
        if Review.objects.filter(reviewer=reviewer, business_user=value).exists():
            raise serializers.ValidationError('You have already reviewed this business user.')
        return value


class ReviewUpdateSerializer(ReviewSerializer):
    """Only rating and description can change; the target business user is fixed."""

    business_user = serializers.PrimaryKeyRelatedField(read_only=True)
