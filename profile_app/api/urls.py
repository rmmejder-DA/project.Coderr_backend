"""URL routes for profile endpoints."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from profile_app.api.views import (
    BusinessProfileViewSet,
    CustomerProfileViewSet,
    ProfileViewSet,
)

router = DefaultRouter()
router.register(r'profile', ProfileViewSet, basename='profile')
router.register(r'profiles/business', BusinessProfileViewSet, basename='profiles-business')
router.register(r'profiles/customer', CustomerProfileViewSet, basename='profiles-customer')

urlpatterns = [
    path('', include(router.urls)),
]
