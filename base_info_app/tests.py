"""Tests for the public base info endpoint."""
from rest_framework.test import APIClient, APITestCase

from core.factories import create_user
from offers_app.models import Offer
from profile_app.models import Profile
from reviews_app.models import Review


class BaseInfoApiTests(APITestCase):
    """Covers the public counts and the rounded average rating."""

    def test_counts_and_average_rating_are_returned_without_login(self):
        business = create_user('biz', Profile.UserType.BUSINESS)
        Offer.objects.create(user=business, title='Logo')
        Review.objects.create(business_user=business, reviewer=create_user('c1'), rating=5)
        Review.objects.create(business_user=business, reviewer=create_user('c2'), rating=4)
        response = APIClient().get('/api/base-info/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {
            'offer_count': 1,
            'review_count': 2,
            'business_profile_count': 1,
            'average_rating': 4.5,
        })

    def test_average_rating_is_zero_without_reviews(self):
        response = APIClient().get('/api/base-info/')
        self.assertEqual(response.data['average_rating'], 0)
