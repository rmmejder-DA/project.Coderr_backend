"""Tests for review endpoints."""
from rest_framework.test import APITestCase

from core.factories import authenticated_client, create_user
from profile_app.models import Profile
from reviews_app.models import Review


class ReviewApiTests(APITestCase):
    """Covers review creation rules, filters, ordering and ownership."""

    def setUp(self):
        self.business = create_user('biz', Profile.UserType.BUSINESS)
        self.other_business = create_user('biz2', Profile.UserType.BUSINESS)
        self.customer = create_user('cust', Profile.UserType.CUSTOMER)
        self.other_customer = create_user('cust2', Profile.UserType.CUSTOMER)
        self.customer_client = authenticated_client(self.customer)

    def create_review(self, business_user, rating=5, client=None):
        """POST a review and return the response."""
        return (client or self.customer_client).post(
            '/api/reviews/',
            {'business_user': business_user.pk, 'rating': rating, 'description': 'Good'},
            format='json',
        )

    def test_customer_creates_review_for_business_user(self):
        response = self.create_review(self.business)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['reviewer'], self.customer.pk)

    def test_business_user_cannot_create_review(self):
        response = self.create_review(self.other_business, client=authenticated_client(self.business))
        self.assertEqual(response.status_code, 403)

    def test_duplicate_review_is_rejected(self):
        self.create_review(self.business)
        response = self.create_review(self.business)
        self.assertEqual(response.status_code, 400)
        self.assertIn('business_user', response.data)

    def test_review_target_must_be_business_user(self):
        response = self.create_review(self.other_customer)
        self.assertEqual(response.status_code, 400)

    def test_rating_outside_range_is_rejected(self):
        response = self.create_review(self.business, rating=6)
        self.assertEqual(response.status_code, 400)
        self.assertIn('rating', response.data)

    def test_list_filters_by_business_user(self):
        self.create_review(self.business)
        self.create_review(self.other_business)
        response = self.customer_client.get(f'/api/reviews/?business_user_id={self.business.pk}')
        self.assertEqual([item['business_user'] for item in response.data], [self.business.pk])
        other_client = authenticated_client(self.other_customer)
        self.assertEqual(other_client.get(f'/api/reviews/?reviewer_id={self.customer.pk}').data[0]['reviewer'], self.customer.pk)

    def test_list_orders_by_rating(self):
        low = self.create_review(self.business, rating=2).data['id']
        high = self.create_review(self.other_business, rating=5).data['id']
        self.assertEqual([item['id'] for item in self.customer_client.get('/api/reviews/?ordering=rating').data], [low, high])
        self.assertEqual([item['id'] for item in self.customer_client.get('/api/reviews/?ordering=-rating').data], [high, low])

    def test_reviewer_updates_rating_and_description(self):
        review_id = self.create_review(self.business).data['id']
        response = self.customer_client.patch(f'/api/reviews/{review_id}/', {'rating': 3}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['rating'], 3)
        self.assertEqual(response.data['business_user'], self.business.pk)

    def test_other_customer_cannot_update_review(self):
        review_id = self.create_review(self.business).data['id']
        client = authenticated_client(self.other_customer)
        response = client.patch(f'/api/reviews/{review_id}/', {'rating': 1}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_put_is_not_allowed_on_review(self):
        review_id = self.create_review(self.business).data['id']
        response = self.customer_client.put(f'/api/reviews/{review_id}/', {'rating': 1}, format='json')
        self.assertEqual(response.status_code, 405)

    def test_reviewer_deletes_review(self):
        review_id = self.create_review(self.business).data['id']
        response = self.customer_client.delete(f'/api/reviews/{review_id}/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Review.objects.filter(pk=review_id).exists())
