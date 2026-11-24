"""Helpers that create users and API clients for tests."""
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from profile_app.models import Profile

User = get_user_model()


def create_user(username, user_type=Profile.UserType.CUSTOMER):
    """Create a user with a profile of the given role."""
    user = User.objects.create_user(
        username=username,
        email=f'{username}@example.com',
        password='test-pass-123',
    )
    Profile.objects.create(user=user, type=user_type)
    return user


def authenticated_client(user):
    """Return an API client that is logged in as the given user."""
    client = APIClient()
    client.force_authenticate(user=user)
    return client
