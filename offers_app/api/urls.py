"""URL routes for offer endpoints."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from offers_app.api.views import OfferDetailViewSet, OfferViewSet

router = DefaultRouter()
router.register(r'offers', OfferViewSet, basename='offer')
router.register(r'offerdetails', OfferDetailViewSet, basename='offerdetail')

urlpatterns = [
    path('', include(router.urls)),
]
