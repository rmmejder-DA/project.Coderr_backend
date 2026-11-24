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

    def test_base_info_returns_all_required_fields(self):
        """Verify all documented fields are present in response."""
        response = APIClient().get('/api/base-info/')
        self.assertEqual(response.status_code, 200)
        required_fields = ['review_count', 'average_rating', 'business_profile_count', 'offer_count']
        for field in required_fields:
            self.assertIn(field, response.data, f"Field '{field}' missing from base-info response")

    def test_average_rating_is_rounded_to_one_decimal_place(self):
        """Verify average_rating is rounded to exactly one decimal place."""
        business = create_user('biz', Profile.UserType.BUSINESS)
        # Create reviews with ratings that result in .X6+ for rounding test
        Review.objects.create(business_user=business, reviewer=create_user('c1'), rating=5)
        Review.objects.create(business_user=business, reviewer=create_user('c2'), rating=5)
        Review.objects.create(business_user=business, reviewer=create_user('c3'), rating=4)
        # Average: (5 + 5 + 4) / 3 = 4.666... should round to 4.7
        response = APIClient().get('/api/base-info/')
        self.assertEqual(response.data['average_rating'], 4.7)

    def test_business_profile_count_only_includes_business_users(self):
        """Verify business_profile_count excludes customer users."""
        business1 = create_user('biz1', Profile.UserType.BUSINESS)
        business2 = create_user('biz2', Profile.UserType.BUSINESS)
        customer = create_user('cust', Profile.UserType.CUSTOMER)
        response = APIClient().get('/api/base-info/')
        self.assertEqual(response.data['business_profile_count'], 2,
                        'business_profile_count should only include BUSINESS type users')

    def test_offer_count_includes_all_offers(self):
        """Verify offer_count returns total number of offers."""
        business = create_user('biz', Profile.UserType.BUSINESS)
        Offer.objects.create(user=business, title='Offer 1')
        Offer.objects.create(user=business, title='Offer 2')
        response = APIClient().get('/api/base-info/')
        self.assertEqual(response.data['offer_count'], 2)

    def test_review_count_includes_all_reviews(self):
        """Verify review_count returns total number of reviews."""
        business = create_user('biz', Profile.UserType.BUSINESS)
        Review.objects.create(business_user=business, reviewer=create_user('c1'), rating=5)
        Review.objects.create(business_user=business, reviewer=create_user('c2'), rating=4)
        response = APIClient().get('/api/base-info/')
        self.assertEqual(response.data['review_count'], 2)

    def test_base_info_accessible_without_authentication(self):
        """Verify endpoint is accessible without token (AllowAny)."""
        # This test verifies no authentication is required
        response = APIClient().get('/api/base-info/')
        # Should succeed even without auth token
        self.assertEqual(response.status_code, 200)

    def test_base_info_response_types_are_correct(self):
        """Verify response field types are correct."""
        response = APIClient().get('/api/base-info/')
        self.assertIsInstance(response.data['review_count'], int)
        self.assertIsInstance(response.data['business_profile_count'], int)
        self.assertIsInstance(response.data['offer_count'], int)
        self.assertIsInstance(response.data['average_rating'], (int, float))
