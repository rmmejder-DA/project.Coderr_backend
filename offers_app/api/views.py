"""Views for offers and offer details."""
from django.db.models import Min, Q
from rest_framework import viewsets, serializers, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

from core.mixins import ExampleDataMixin
from core.utils import parse_int_param, parse_ordering
from offers_app.api.serializers import (
    OfferDetailSerializer,
    OfferDetailViewSerializer,
    OfferListSerializer,
)
from offers_app.models import Offer, OfferDetail
from profile_app.api.permissions import IsBusinessUserOrReadOnly, IsOwnerOrReadOnly

ORDERING_FIELDS = {'updated_at': 'updated_at', 'min_price': 'lowest_price'}
INVALID_FILTER_PARAMS = {
    'wrong_delivery_time': 'max_delivery_time',
    'delivery_time': 'max_delivery_time',
    'invalid_delivery_time': 'max_delivery_time',
}


class OfferPagination(PageNumberPagination):
    """Returns six offers per page, matching the frontend page size."""

    page_size = 6
    page_size_query_param = 'page_size'
    max_page_size = 100


class OfferViewSet(ExampleDataMixin, viewsets.ModelViewSet):
    """Lists offers with filters and creates offers; only business users may create."""

    serializer_class = OfferListSerializer
    pagination_class = OfferPagination
    http_method_names = ['get', 'post', 'patch', 'delete', 'options']

    def get_permissions(self):
        """Allow public GET for list; require auth for detail, POST, PATCH, DELETE."""
        if self.action == 'list':
            return [AllowAny()]
        if self.action in ['retrieve', 'create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsBusinessUserOrReadOnly(), IsOwnerOrReadOnly()]
        return [IsBusinessUserOrReadOnly(), IsOwnerOrReadOnly()]

    def list(self, request, *args, **kwargs):
        """Override list to validate query parameters before fetching queryset."""
        for param in INVALID_FILTER_PARAMS:
            if param in request.query_params:
                suggestion = INVALID_FILTER_PARAMS[param]
                raise ValidationError(f"Invalid filter parameter: '{param}'. Did you mean '{suggestion}'?")
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        queryset = Offer.objects.prefetch_related('details').annotate(
            lowest_price=Min('details__price'),
            lowest_delivery=Min('details__delivery_time_in_days'),
        )
        queryset = self.filter_offers(queryset, self.request.query_params)
        ordering = parse_ordering(self.request.query_params.get('ordering', ''), ORDERING_FIELDS, '-updated_at')
        return queryset.order_by(ordering, 'id')

    def filter_offers(self, queryset, params):
        """Apply the creator, search, min_price and maximum delivery time filters."""
        # Validate numeric parameters
        NUMERIC_PARAMS = ['creator_id', 'max_delivery_time', 'min_price']
        for param_name in NUMERIC_PARAMS:
            if param_name in params:
                value = params.get(param_name, '')
                if value and not value.isdigit():
                    raise ValidationError(f"Parameter '{param_name}' must be a valid integer, got: {value}")
        
        creator_id = parse_int_param(params, 'creator_id')
        if creator_id is not None:
            queryset = queryset.filter(user_id=creator_id)
        search = params.get('search', '')
        if search:
            queryset = queryset.filter(Q(title__icontains=search) | Q(description__icontains=search))
        max_delivery_time = parse_int_param(params, 'max_delivery_time')
        if max_delivery_time is not None:
            queryset = queryset.filter(lowest_delivery__lte=max_delivery_time)
        min_price = parse_int_param(params, 'min_price')
        if min_price is not None:
            queryset = queryset.filter(lowest_price__gte=min_price)
        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_serializer_class(self):
        """Use OfferListSerializer for writes (POST, PATCH), OfferDetailViewSerializer for reads."""
        if self.request.method in ('PUT', 'PATCH', 'POST'):
            return OfferListSerializer
        return OfferDetailViewSerializer

    def get_initial_data(self):
        """Return example data for BrowsableAPI forms."""
        if self.request.method in ('POST', 'PUT', 'PATCH'):
            return {
                'title': 'Web Design Service',
                'description': 'Professional web design and development',
            }
        return {}


class OfferDetailViewSet(viewsets.ReadOnlyModelViewSet):
    """Shows one pricing tier of an offer."""

    queryset = OfferDetail.objects.all()
    serializer_class = OfferDetailSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'options']
