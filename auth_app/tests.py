"""Tests for login and registration."""
from rest_framework.test import APIClient, APITestCase

from core.factories import create_user
from profile_app.models import Profile

PASSWORD = 'Str0ng-pass-987'


class LoginApiTests(APITestCase):
    """Covers token issuing for valid and invalid credentials."""

    def setUp(self):
        self.user = create_user('biz', Profile.UserType.BUSINESS)

    def test_valid_credentials_return_token(self):
        response = APIClient().post('/api/login/', {'username': 'biz', 'password': 'test-pass-123'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['user_id'], self.user.pk)
        self.assertEqual(response.data['username'], 'biz')
        self.assertEqual(response.data['email'], self.user.email)
        self.assertIn('token', response.data)

    def test_wrong_password_is_rejected(self):
        response = APIClient().post('/api/login/', {'username': 'biz', 'password': 'wrong'}, format='json')
        self.assertEqual(response.status_code, 400)


class RegistrationApiTests(APITestCase):
    """Covers account creation and its validation rules."""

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
        self.assertEqual(response.status_code, 201)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['username'], 'newbie')
        self.assertEqual(response.data['email'], 'newbie@example.com')
        self.assertEqual(Profile.objects.get(user__username='newbie').type, Profile.UserType.CUSTOMER)

    def test_mismatched_passwords_are_rejected(self):
        response = APIClient().post(
            '/api/registration/',
            self.payload(repeated_password='Other-pass-987'),
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('repeated_password', response.data)

    def test_duplicate_username_is_rejected(self):
        create_user('newbie')
        response = APIClient().post('/api/registration/', self.payload(), format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('username', response.data)

    def test_weak_password_is_rejected(self):
        response = APIClient().post(
            '/api/registration/',
            self.payload(password='123', repeated_password='123'),
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('password', response.data)

    def test_unknown_role_is_rejected(self):
        response = APIClient().post('/api/registration/', self.payload(type='admin'), format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('type', response.data)
