"""Tests for profile endpoints."""
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework.test import APIClient, APITestCase

from core.factories import authenticated_client, create_user
from profile_app.api.serializers import ProfileSerializer
from profile_app.models import Profile

User = get_user_model()


class ProfileSerializerTests(SimpleTestCase):
    """Covers the response shape the frontend relies on."""

    def test_null_text_fields_are_serialized_as_empty_strings(self):
        profile = Profile(
            type=Profile.UserType.BUSINESS,
            user=User(username='biz', first_name=None, last_name=None),
            location=None,
            tel=None,
            description=None,
            working_hours=None,
        )
        data = ProfileSerializer(profile).data
        for field in ['first_name', 'last_name', 'location', 'tel', 'description', 'working_hours']:
            self.assertEqual(data[field], '')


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

    def test_patch_returns_updated_profile_with_empty_strings_for_blank_fields(self):
        client = authenticated_client(self.business)
        response = client.patch(
            f'/api/profile/{self.business.pk}/',
            {'email': 'new_email@business.de', 'tel': '987654321', 'working_hours': '10-18'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['email'], 'new_email@business.de')
        self.assertEqual(response.data['tel'], '987654321')
        self.assertEqual(response.data['working_hours'], '10-18')
        self.assertEqual(response.data['last_name'], '')
        self.business.refresh_from_db()
        self.assertEqual(self.business.email, 'new_email@business.de')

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

    def test_business_list_response_excludes_email_and_created_at(self):
        response = authenticated_client(self.customer).get('/api/profiles/business/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        item = response.data[0]
        self.assertEqual(item['user'], self.business.pk)
        self.assertNotIn('email', item)
        self.assertNotIn('created_at', item)
        self.assertIn('username', item)
        self.assertIn('description', item)

    def test_customer_list_response_excludes_email_and_created_at(self):
        response = authenticated_client(self.business).get('/api/profiles/customer/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        item = response.data[0]
        self.assertNotIn('email', item)
        self.assertNotIn('created_at', item)


    def test_anonymous_user_cannot_read_profile(self):
        response = APIClient().get(f'/api/profile/{self.business.pk}/')
        self.assertEqual(response.status_code, 401)
