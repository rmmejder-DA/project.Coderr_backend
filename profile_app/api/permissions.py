"""Permission classes for role and ownership checks shared by several apps."""
from rest_framework.permissions import SAFE_METHODS, BasePermission

from profile_app.models import Profile


def user_has_type(user, user_type):
    """Return True if the user has a profile with the given role."""
    profile = getattr(user, 'profile', None)
    return profile is not None and profile.type == user_type


class IsBusinessUserOrReadOnly(BasePermission):
    """Allows writes only for users with a business profile."""

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or user_has_type(request.user, Profile.UserType.BUSINESS)


class IsCustomerUserOnCreate(BasePermission):
    """Allows creating resources only for users with a customer profile."""

    def has_permission(self, request, view):
        return request.method != 'POST' or user_has_type(request.user, Profile.UserType.CUSTOMER)


class IsOwnerOrReadOnly(BasePermission):
    """Allows writes only to the object owner; the owner is read from ``owner_field``."""

    owner_field = 'user'

    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or getattr(obj, self.owner_field) == request.user
