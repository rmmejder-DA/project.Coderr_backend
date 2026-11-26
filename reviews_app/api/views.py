"""Views for reviews."""
from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from core.mixins import ExampleDataMixin
from core.utils import parse_int_param, parse_ordering
from profile_app.api.permissions import IsCustomerUserOnCreate
from reviews_app.api.permissions import IsReviewerOrReadOnly
from reviews_app.api.serializers import ReviewSerializer, ReviewUpdateSerializer
from reviews_app.models import Review

ORDERING_FIELDS = {'updated_at': 'updated_at', 'rating': 'rating'}


class ReviewViewSet(ExampleDataMixin, viewsets.ModelViewSet):
    """Lists reviews with optional filters; only customers may create reviews."""

    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated, IsCustomerUserOnCreate, IsReviewerOrReadOnly]
    http_method_names = ['get', 'post', 'patch', 'delete', 'options']

    def get_queryset(self):
        params = self.request.query_params
        queryset = Review.objects.all()
        business_user_id = parse_int_param(params, 'business_user_id')
        if business_user_id is not None:
            queryset = queryset.filter(business_user_id=business_user_id)
        reviewer_id = parse_int_param(params, 'reviewer_id')
        if reviewer_id is not None:
            queryset = queryset.filter(reviewer_id=reviewer_id)
        ordering = parse_ordering(params.get('ordering', ''), ORDERING_FIELDS, '-updated_at')
        return queryset.order_by(ordering, 'id')

    def get_serializer_class(self):
        """Use ReviewUpdateSerializer for PATCH/DELETE, ReviewSerializer otherwise."""
        if self.request.method in ('PATCH', 'DELETE'):
            return ReviewUpdateSerializer
        return ReviewSerializer

    def perform_create(self, serializer):
        serializer.save(reviewer=self.request.user)

    def get_initial_data(self):
        """Return example data for BrowsableAPI forms."""
        if self.request.method == 'POST':
            return {
                'business_user': 1,
                'rating': 5,
                'description': 'Excellent service, highly recommended!',
            }
        elif self.request.method == 'PATCH':
            return {
                'rating': 5,
                'description': 'Even better than expected!',
            }
        return {}
