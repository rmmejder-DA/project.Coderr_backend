"""Views for user profiles."""
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from profile_app.api.permissions import IsOwnerOrReadOnly
from profile_app.api.serializers import ProfileListSerializer, ProfileSerializer
from profile_app.models import Profile


class ProfileDetailView(generics.RetrieveUpdateAPIView):
    """Shows a profile looked up by user id; only the owner may change it."""

    queryset = Profile.objects.select_related('user')
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    lookup_field = 'user__pk'
    lookup_url_kwarg = 'pk'


class ProfileListView(generics.ListAPIView):
    """Lists the profiles of one role as a plain array."""

    serializer_class = ProfileListSerializer
    permission_classes = [IsAuthenticated]
    profile_type = None

    def get_queryset(self):
        return Profile.objects.select_related('user').filter(type=self.profile_type)


class BusinessProfileListView(ProfileListView):
    """Lists business profiles."""

    profile_type = Profile.UserType.BUSINESS


class CustomerProfileListView(ProfileListView):
    """Lists customer profiles."""

    profile_type = Profile.UserType.CUSTOMER
