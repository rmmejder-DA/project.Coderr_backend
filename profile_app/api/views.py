"""Views for user profiles."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated, AllowAny

from core.mixins import ExampleDataMixin
from profile_app.api.permissions import IsOwnerOrReadOnly
from profile_app.api.serializers import ProfileListSerializer, ProfileSerializer
from profile_app.models import Profile


class ProfileViewSet(ExampleDataMixin, viewsets.ModelViewSet):
    """Shows a profile looked up by user id; only the owner may change it."""

    queryset = Profile.objects.select_related('user')
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    lookup_field = 'user__pk'
    lookup_url_kwarg = 'pk'
    http_method_names = ['get', 'patch', 'options']

    def get_serializer_class(self):
        """Use ProfileListSerializer for lists, ProfileSerializer for detail."""
        if self.action == 'list':
            return ProfileListSerializer
        return ProfileSerializer

    def get_initial_data(self):
        """Return example data for BrowsableAPI forms."""
        if self.request.method in ('PATCH', 'PUT'):
            return {
                'phone': '+1 234 567 8900',
                'location': 'New York, USA',
                'description': 'Professional service provider',
            }
        return {}


class BusinessProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """Lists business profiles."""

    serializer_class = ProfileListSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'options']

    def get_queryset(self):
        return Profile.objects.select_related('user').filter(type=Profile.UserType.BUSINESS)


class CustomerProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """Lists customer profiles."""

    serializer_class = ProfileListSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'options']

    def get_queryset(self):
        return Profile.objects.select_related('user').filter(type=Profile.UserType.CUSTOMER)
