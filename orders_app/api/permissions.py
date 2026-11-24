"""Permissions for order endpoints."""
from rest_framework.permissions import BasePermission


class IsOrderBusinessUser(BasePermission):
    """Allows only the business user of an order to change it."""

    def has_object_permission(self, request, view, obj):
        return obj.business_user_id == request.user.id
