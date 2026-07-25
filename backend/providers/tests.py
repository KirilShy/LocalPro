from rest_framework.test import APITestCase
from rest_framework import status

from users.factories import UserFactory, ProviderUserFactory
from .factories import ProviderProfileFactory, ServiceFactory, AvailabilityFactory


class ProviderProfileModelTests(APITestCase):
    def test_str_returns_business_name(self):
        profile = ProviderProfileFactory(business_name="Acme Coaching")
        self.assertEqual(str(profile), "Acme Coaching")


class ProviderProfileListCreateTests(APITestCase):
    def test_list_is_public(self):
        ProviderProfileFactory()
        response = self.client.get("/api/providers/profiles/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_client_role_cannot_create_profile(self):
        client_user = UserFactory(role="client")
        self.client.force_authenticate(client_user)
        response = self.client.post("/api/providers/profiles/", {
            "business_name": "Nope", "location": "Warsaw", "category": "x",
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_provider_role_can_create_profile(self):
        provider_user = ProviderUserFactory()
        self.client.force_authenticate(provider_user)
        response = self.client.post("/api/providers/profiles/", {
            "business_name": "Acme", "location": "Warsaw", "category": "fitness",
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"], provider_user.id)

    def test_provider_cannot_create_second_profile(self):
        profile = ProviderProfileFactory()
        self.client.force_authenticate(profile.user)
        response = self.client.post("/api/providers/profiles/", {
            "business_name": "Second", "location": "Warsaw", "category": "x",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ProviderProfileDetailTests(APITestCase):
    def test_owner_can_update(self):
        profile = ProviderProfileFactory()
        self.client.force_authenticate(profile.user)
        response = self.client.patch(f"/api/providers/profiles/{profile.id}/", {"bio": "Updated"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["bio"], "Updated")

    def test_non_owner_cannot_update(self):
        profile = ProviderProfileFactory()
        other = ProviderUserFactory()
        self.client.force_authenticate(other)
        response = self.client.patch(f"/api/providers/profiles/{profile.id}/", {"bio": "Hacked"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_cannot_update(self):
        profile = ProviderProfileFactory()
        response = self.client.patch(f"/api/providers/profiles/{profile.id}/", {"bio": "Hacked"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ServiceListCreateTests(APITestCase):
    def test_create_requires_profile(self):
        provider_user = ProviderUserFactory()
        self.client.force_authenticate(provider_user)
        response = self.client.post("/api/providers/services/", {
            "title": "Sneaky", "duration_minutes": 30, "price": "50.00",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_provider_creates_service_under_own_profile(self):
        profile = ProviderProfileFactory()
        self.client.force_authenticate(profile.user)
        response = self.client.post("/api/providers/services/", {
            "title": "1:1 Session", "duration_minutes": 60, "price": "100.00",
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["provider"], profile.id)


class ServiceDetailTests(APITestCase):
    def test_non_owner_cannot_update_service(self):
        service = ServiceFactory()
        other = ProviderUserFactory()
        self.client.force_authenticate(other)
        response = self.client.patch(f"/api/providers/services/{service.id}/", {"price": "1.00"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_update_service(self):
        service = ServiceFactory()
        self.client.force_authenticate(service.provider.user)
        response = self.client.patch(f"/api/providers/services/{service.id}/", {"price": "150.00"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["price"], "150.00")


class AvailabilityListTests(APITestCase):
    def test_excludes_booked_slots(self):
        service = ServiceFactory()
        open_slot = AvailabilityFactory(service=service)
        AvailabilityFactory(service=service, is_booked=True)
        response = self.client.get("/api/providers/availability/", {"service": service.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [slot["id"] for slot in response.data]
        self.assertEqual(ids, [open_slot.id])

    def test_filters_by_service(self):
        service_a = ServiceFactory()
        service_b = ServiceFactory()
        slot_a = AvailabilityFactory(service=service_a)
        AvailabilityFactory(service=service_b)
        response = self.client.get("/api/providers/availability/", {"service": service_a.id})
        ids = [slot["id"] for slot in response.data]
        self.assertEqual(ids, [slot_a.id])
