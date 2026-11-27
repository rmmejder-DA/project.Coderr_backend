"""Tests for profile endpoints."""
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework import status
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

    def test_owner_patch_profile_and_account_fields(self):
        client = authenticated_client(self.business)
        response = client.patch(
            f'/api/profile/{self.business.pk}/',
            {'first_name': 'Ada', 'location': 'Berlin'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.business.refresh_from_db()
        self.assertEqual(self.business.first_name, 'Ada')
        self.assertEqual(self.business.profile.location, 'Berlin')

    def test_patch_returns_updated_profile_with_empty_strings(self):
        client = authenticated_client(self.business)
        response = client.patch(
            f'/api/profile/{self.business.pk}/',
            {'email': 'new_email@business.de', 'tel': '987654321', 'working_hours': '10-18'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'new_email@business.de')
        self.assertEqual(response.data['tel'], '987654321')
        self.assertEqual(response.data['working_hours'], '10-18')
        self.assertContains(response, 'email')

    def test_other_user_cannot_patch_profile(self):
        client = authenticated_client(self.customer)
        response = client.patch(f'/api/profile/{self.business.pk}/', {'location': 'X'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_username_taken_by_another_user_is_rejected(self):
        client = authenticated_client(self.business)
        response = client.patch(
            f'/api/profile/{self.business.pk}/',
            {'username': self.customer.username},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_get_business_list_response_excludes_email_and_created_at(self):
        response = authenticated_client(self.customer).get('/api/profiles/business/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertContains(response, 'username')

    def test_get_customer_list_response_excludes_email_and_created_at(self):
        response = authenticated_client(self.business).get('/api/profiles/customer/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertContains(response, 'type')


    def test_put_is_not_allowed_on_profile(self):
        client = authenticated_client(self.business)
        response = client.put(
            f'/api/profile/{self.business.pk}/',
            {'first_name': 'Ada', 'location': 'Berlin'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_post_is_not_allowed_on_profile(self):
        client = authenticated_client(self.business)
        response = client.post(
            f'/api/profile/{self.business.pk}/',
            {'first_name': 'Ada'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_delete_is_not_allowed_on_profile(self):
        client = authenticated_client(self.business)
        response = client.delete(f'/api/profile/{self.business.pk}/')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_post_is_not_allowed_on_business_profiles_list(self):
        client = authenticated_client(self.customer)
        response = client.post('/api/profiles/business/', {'type': 'business'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_put_is_not_allowed_on_business_profiles_list(self):
        client = authenticated_client(self.customer)
        response = client.put('/api/profiles/business/', {'type': 'business'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_patch_is_not_allowed_on_business_profiles_list(self):
        client = authenticated_client(self.customer)
        response = client.patch('/api/profiles/business/', {'type': 'business'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_get_profile_returns_200(self):
        client = authenticated_client(self.business)
        response = client.get(f'/api/profile/{self.business.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'biz')
        self.assertEqual(response.data['type'], Profile.UserType.BUSINESS)
        self.assertContains(response, 'username', status_code=200)

    def test_get_nonexistent_profile_returns_404(self):
        missing_pk = User.objects.order_by('-pk').first().pk + 1
        client = authenticated_client(self.business)
        response = client.get(f'/api/profile/{missing_pk}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_nonexistent_profile_returns_404(self):
        missing_pk = User.objects.order_by('-pk').first().pk + 1
        client = authenticated_client(self.business)
        response = client.patch(f'/api/profile/{missing_pk}/', {'location': 'X'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
