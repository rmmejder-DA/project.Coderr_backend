"""Tests for login and registration."""
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from core.factories import create_user
from profile_app.models import Profile

PASSWORD = 'Str0ng-pass-987'


class LoginApiTests(APITestCase):
    """Covers token issuing for valid and invalid credentials."""

    def setUp(self):
        cache.clear()
        self.user = create_user('biz', Profile.UserType.BUSINESS)

    def test_valid_credentials_return_token(self):
        response = APIClient().post('/api/login/', {'username': 'biz', 'password': 'test-pass-123'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertIn('user_id', response.data)
        self.assertContains(response, 'token', status_code=200)

    def test_wrong_password_is_rejected(self):
        response = APIClient().post('/api/login/', {'username': 'biz', 'password': 'wrong'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_is_throttled_after_five_attempts_per_minute(self):
        client = APIClient()
        for _ in range(5):
            response = client.post('/api/login/', {'username': 'biz', 'password': 'wrong'}, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = client.post('/api/login/', {'username': 'biz', 'password': 'wrong'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)


class RegistrationApiTests(APITestCase):
    """Covers account creation and its validation rules."""

    def setUp(self):
        cache.clear()

    def payload(self, **overrides):
        data = {
            'username': 'newbie',
            'email': 'newbie@example.com',
            'password': PASSWORD,
            'repeated_password': PASSWORD,
            'type': 'customer',
        }
        data.update(overrides)
        return data

    def test_registration_creates_user_with_profile_and_token(self):
        response = APIClient().post('/api/registration/', self.payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['username'], 'newbie')
        self.assertContains(response, 'token', status_code=201)

    def test_mismatched_passwords_are_rejected(self):
        response = APIClient().post(
            '/api/registration/',
            self.payload(repeated_password='Other-pass-987'),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_username_is_rejected(self):
        create_user('newbie')
        response = APIClient().post('/api/registration/', self.payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_weak_password_is_rejected(self):
        response = APIClient().post(
            '/api/registration/',
            self.payload(password='123', repeated_password='123'),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_role_is_rejected(self):
        response = APIClient().post('/api/registration/', self.payload(type='admin'), format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registration_is_throttled_after_ten_attempts_per_hour(self):
        client = APIClient()
        weak = self.payload(password='123', repeated_password='123')
        for _ in range(10):
            response = client.post('/api/registration/', weak, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = client.post('/api/registration/', weak, format='json')
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
