from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status

from .models import User
from .factories import UserFactory, ProviderUserFactory


class UserModelTests(TestCase):
    def test_default_role_is_client(self):
        user = UserFactory()
        self.assertEqual(user.role, User.Role.CLIENT)

    def test_str_includes_role(self):
        user = UserFactory(username="alice", role=User.Role.PROVIDER)
        self.assertEqual(str(user), "alice (provider)")

    def test_provider_user_factory_sets_provider_role(self):
        user = ProviderUserFactory()
        self.assertEqual(user.role, User.Role.PROVIDER)


class RegisterViewTests(APITestCase):
    def test_creates_user_with_hashed_password(self):
        response = self.client.post("/api/users/register/", {
            "username": "newuser", "email": "n@example.com",
            "password": "testpass123", "role": "client",
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="newuser")
        self.assertNotEqual(user.password, "testpass123")
        self.assertTrue(user.check_password("testpass123"))

    def test_rejects_short_password(self):
        response = self.client.post("/api/users/register/", {
            "username": "shortpw", "email": "s@example.com",
            "password": "short", "role": "client",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_duplicate_username(self):
        UserFactory(username="dupe")
        response = self.client.post("/api/users/register/", {
            "username": "dupe", "email": "d@example.com",
            "password": "testpass123", "role": "client",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class TokenObtainViewTests(APITestCase):
    def test_valid_credentials_return_tokens(self):
        UserFactory(username="logintest", password="testpass123")
        response = self.client.post("/api/token/", {
            "username": "logintest", "password": "testpass123",
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_wrong_password_rejected(self):
        UserFactory(username="logintest", password="testpass123")
        response = self.client.post("/api/token/", {
            "username": "logintest", "password": "wrongpass",
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
