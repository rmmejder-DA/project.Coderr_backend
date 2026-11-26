"""URL routes for review endpoints."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from reviews_app.api.views import ReviewViewSet

router = DefaultRouter()
router.register(r'reviews', ReviewViewSet, basename='review')

urlpatterns = [
    path('', include(router.urls)),
]
