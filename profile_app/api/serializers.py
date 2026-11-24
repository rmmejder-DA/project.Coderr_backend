"""Serializers for user profiles."""
from django.contrib.auth import get_user_model
from rest_framework import serializers

from profile_app.models import Profile

User = get_user_model()


class ProfileListSerializer(serializers.ModelSerializer):
    """Profile list representation without email and created_at for privacy."""

    user = serializers.IntegerField(source='user.pk', read_only=True)
    username = serializers.CharField(source='user.username', max_length=150, required=False)
    first_name = serializers.CharField(source='user.first_name', max_length=150, allow_blank=True, required=False)
    last_name = serializers.CharField(source='user.last_name', max_length=150, allow_blank=True, required=False)

    class Meta:
        model = Profile
        fields = [
            'user', 'username', 'first_name', 'last_name', 'file', 'type',
            'description', 'tel', 'location', 'working_hours',
        ]
        read_only_fields = ['type']

    BLANK_IF_NULL_FIELDS = ['first_name', 'last_name', 'location', 'tel', 'description', 'working_hours']

    def to_representation(self, instance):
        """Send text fields as empty strings instead of null."""
        data = super().to_representation(instance)
        for field in self.BLANK_IF_NULL_FIELDS:
            if data.get(field) is None:
                data[field] = ''
        return data


class ProfileSerializer(serializers.ModelSerializer):
    """Flat profile representation; account fields are written to the linked user."""

    user = serializers.IntegerField(source='user.pk', read_only=True)
    username = serializers.CharField(source='user.username', max_length=150, required=False)
    first_name = serializers.CharField(source='user.first_name', max_length=150, allow_blank=True, required=False)
    last_name = serializers.CharField(source='user.last_name', max_length=150, allow_blank=True, required=False)
    email = serializers.EmailField(source='user.email', allow_blank=True, required=False)

    class Meta:
        model = Profile
        fields = [
            'user', 'username', 'first_name', 'last_name', 'email', 'file', 'type',
            'description', 'tel', 'location', 'working_hours', 'created_at',
        ]
        read_only_fields = ['type', 'created_at']

    BLANK_IF_NULL_FIELDS = ['first_name', 'last_name', 'location', 'tel', 'description', 'working_hours']

    def to_representation(self, instance):
        """Send text fields as empty strings instead of null."""
        data = super().to_representation(instance)
        for field in self.BLANK_IF_NULL_FIELDS:
            if data.get(field) is None:
                data[field] = ''
        return data

    def validate_username(self, value):
        """Reject a username that belongs to another account."""
        if User.objects.filter(username=value).exclude(pk=self.instance.user_id).exists():
            raise serializers.ValidationError('This username is already taken.')
        return value

    def update(self, instance, validated_data):
        """Write account fields to the user and profile fields to the profile."""
        user_data = validated_data.pop('user', {})
        for attribute, value in user_data.items():
            setattr(instance.user, attribute, value)
        instance.user.save()
        return super().update(instance, validated_data)

