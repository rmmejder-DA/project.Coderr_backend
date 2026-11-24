"""Permissions for review endpoints."""
from profile_app.api.permissions import IsOwnerOrReadOnly


class IsReviewerOrReadOnly(IsOwnerOrReadOnly):
    """Allows only the reviewer to change or delete a review."""

    owner_field = 'reviewer'
