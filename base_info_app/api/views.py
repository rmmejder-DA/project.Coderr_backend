"""Views for the public platform statistics shown on the start page."""
from django.db.models import Avg
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from offers_app.models import Offer
from profile_app.models import Profile
from reviews_app.models import Review


class BaseInfoView(APIView):
    """Returns public counts and the average review rating."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        """Return offer, review and business counts plus the average rating rounded to one decimal."""
        average = Review.objects.aggregate(average=Avg('rating'))['average'] or 0
        return Response({
            'offer_count': Offer.objects.count(),
            'review_count': Review.objects.count(),
            'business_profile_count': Profile.objects.filter(type=Profile.UserType.BUSINESS).count(),
            'average_rating': round(average, 1),
        })
