"""Tests for profile endpoints."""
from rest_framework.test import APIClient, APITestCase

from core.factories import authenticated_client, create_user
from profile_app.models import Profile


class ProfileApiTests(APITestCase):
    """Covers profile updates, ownership and the role-filtered lists."""

    def setUp(self):
        self.business = create_user('biz', Profile.UserType.BUSINESS)
        self.customer = create_user('cust', Profile.UserType.CUSTOMER)

    def test_owner_updates_profile_and_account_fields(self):
        client = authenticated_client(self.business)
        response = client.patch(
            f'/api/profile/{self.business.pk}/',
            {'first_name': 'Ada', 'location': 'Berlin'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertEqual(self.business.first_name, 'Ada')
        self.assertEqual(self.business.profile.location, 'Berlin')

    def test_other_user_cannot_update_profile(self):
        client = authenticated_client(self.customer)
        response = client.patch(f'/api/profile/{self.business.pk}/', {'location': 'X'}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_username_taken_by_another_user_is_rejected(self):
        client = authenticated_client(self.business)
        response = client.patch(
            f'/api/profile/{self.business.pk}/',
            {'username': self.customer.username},
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('username', response.data)

    def test_business_list_contains_only_business_profiles(self):
        response = authenticated_client(self.customer).get('/api/profiles/business/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['user'] for item in response.data], [self.business.pk])

    def test_customer_list_contains_only_customer_profiles(self):
        response = authenticated_client(self.business).get('/api/profiles/customer/')
        self.assertEqual([item['user'] for item in response.data], [self.customer.pk])

    def test_anonymous_user_cannot_read_profile(self):
        response = APIClient().get(f'/api/profile/{self.business.pk}/')
        self.assertEqual(response.status_code, 401)
