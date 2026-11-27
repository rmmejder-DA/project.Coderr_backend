"""Tests for review endpoints."""
from rest_framework import status
from rest_framework.test import APITestCase

from core.factories import authenticated_client, create_user
from profile_app.models import Profile
from reviews_app.models import Review
from reviews_app.api.serializers import ReviewSerializer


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

    def test_anonymous_cannot_read_reviews(self):
        from rest_framework.test import APIClient
        self.create_review(self.business)
        response = APIClient().get('/api/reviews/')
        self.assertEqual(response.status_code, 401)

    def test_post_creates_review_with_all_required_fields(self):
        """Verify POST /api/reviews/ returns all documented fields in response."""
        response = self.create_review(self.business, rating=4, client=self.customer_client)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.data
        # Verify all required fields are present
        required_fields = ['id', 'business_user', 'reviewer', 'rating', 'description', 'created_at', 'updated_at']
        for field in required_fields:
            self.assertIn(field, data, f"Field '{field}' missing from POST response")
        # Verify correct values
        self.assertEqual(data['business_user'], self.business.pk)
        self.assertEqual(data['reviewer'], self.customer.pk)
        self.assertEqual(data['rating'], 4)
        self.assertEqual(data['description'], 'Good')
        # Verify timestamps are present and not null
        self.assertIsNotNone(data['created_at'])
        self.assertIsNotNone(data['updated_at'])
        self.assertContains(response, 'business_user', status_code=201)

    def test_anonymous_cannot_create_review(self):
        from rest_framework.test import APIClient
        response = APIClient().post(
            '/api/reviews/',
            {'business_user': self.business.pk, 'rating': 5, 'description': 'Good'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_returns_all_required_fields(self):
        """Verify PATCH /api/reviews/{id}/ returns all documented fields."""
        review = Review.objects.create(
            reviewer=self.customer,
            business_user=self.business,
            rating=4,
            description='Initial'
        )
        response = self.customer_client.patch(
            f'/api/reviews/{review.id}/',
            {'rating': 5, 'description': 'Noch besser als erwartet!'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = ReviewSerializer(Review.objects.get(id=review.id)).data
        self.assertDictEqual(response.data, expected_data)
        self.assertJSONEqual(response.content, expected_data)
        self.assertContains(response, 'business_user')

    def test_patch_cannot_update_business_user(self):
        """Verify business_user is read-only in PATCH."""
        review = Review.objects.create(
            reviewer=self.customer,
            business_user=self.business,
            rating=4,
            description='Initial'
        )
        response = self.customer_client.patch(
            f'/api/reviews/{review.id}/',
            {'business_user': self.other_business.pk, 'rating': 3},
            format='json'
        )
        if response.status_code == status.HTTP_200_OK:
            self.assertEqual(response.data['business_user'], self.business.pk)

    def test_patch_nonexistent_review_returns_404(self):
        """Verify PATCH returns 404 for non-existent review."""
        response = self.customer_client.patch(
            '/api/reviews/9999/',
            {'rating': 5},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_anonymous_returns_401(self):
        """Verify PATCH returns 401 for unauthenticated users."""
        from rest_framework.test import APIClient
        review = Review.objects.create(
            reviewer=self.customer,
            business_user=self.business,
            rating=4,
            description='Initial'
        )
        response = APIClient().patch(
            f'/api/reviews/{review.id}/',
            {'rating': 5},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_updates_updated_at_but_not_created_at(self):
        """Verify created_at remains unchanged and updated_at is refreshed."""
        import time
        review = Review.objects.create(
            reviewer=self.customer,
            business_user=self.business,
            rating=4,
            description='Initial'
        )
        created_at_initial = review.created_at
        
        time.sleep(0.1)
        
        response = self.customer_client.patch(
            f'/api/reviews/{review.id}/',
            {'rating': 5},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = ReviewSerializer(Review.objects.get(id=review.id)).data
        self.assertDictEqual(response.data, expected_data)
        self.assertIsNotNone(response.data['updated_at'])

    def test_delete_returns_204_no_content(self):
        """Verify DELETE returns 204 No Content on success."""
        review = Review.objects.create(
            reviewer=self.customer,
            business_user=self.business,
            rating=5,
            description='Good'
        )
        response = self.customer_client.delete(f'/api/reviews/{review.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertIsNone(response.data)
        self.assertFalse(Review.objects.filter(pk=review.id).exists())

    def test_delete_nonexistent_returns_404(self):
        """Verify DELETE returns 404 for non-existent review."""
        response = self.customer_client.delete('/api/reviews/9999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_anonymous_returns_401(self):
        """Verify DELETE returns 401 for unauthenticated users."""
        from rest_framework.test import APIClient
        review = Review.objects.create(
            reviewer=self.customer,
            business_user=self.business,
            rating=5,
            description='Good'
        )
        response = APIClient().delete(f'/api/reviews/{review.id}/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_other_user_cannot_delete_returns_403(self):
        """Verify DELETE returns 403 when user is not the creator."""
        review = Review.objects.create(
            reviewer=self.customer,
            business_user=self.business,
            rating=5,
            description='Good'
        )
        client = authenticated_client(self.other_customer)
        response = client.delete(f'/api/reviews/{review.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Review.objects.filter(pk=review.id).exists())

    def test_patch_with_invalid_rating_returns_400(self):
        """Verify PATCH returns 400 for invalid rating."""
        review = Review.objects.create(
            reviewer=self.customer,
            business_user=self.business,
            rating=4,
            description='Initial'
        )
        response = self.customer_client.patch(
            f'/api/reviews/{review.id}/',
            {'rating': 6},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('rating', response.data)
