"""URL routes for order endpoints."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from orders_app.api.views import CompletedOrderCountView, OrderCountView, OrderViewSet

router = DefaultRouter()
router.register(r'orders', OrderViewSet, basename='order')

urlpatterns = [
    path('', include(router.urls)),
    path('order-count/<int:pk>/', OrderCountView.as_view(), name='order-count'),
    path('completed-order-count/<int:pk>/', CompletedOrderCountView.as_view(), name='completed-order-count'),
]
