from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from users.factories import UserFactory, ProviderUserFactory
from .factories import ProviderProfileFactory, ServiceFactory, AvailabilityFactory
from .models import Availability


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

    def test_excludes_past_slots(self):
        slot = AvailabilityFactory()
        Availability.objects.filter(pk=slot.pk).update(
            start_time=timezone.now() - timedelta(hours=2), end_time=timezone.now() - timedelta(hours=1)
        )
        self.assertEqual(self.client.get("/api/providers/availability/").data, [])

    def test_rejects_a_service_filter_that_is_not_an_id(self):
        response = self.client.get("/api/providers/availability/", {"service": "abc"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AvailabilityCreateTests(APITestCase):
    def setUp(self):
        self.service = ServiceFactory()
        self.start = timezone.now() + timedelta(days=1)

    def publish(self, start=None, minutes=60, service=None):
        start = start or self.start
        return self.client.post("/api/providers/availability/", {
            "service": (service or self.service).id,
            "start_time": start.isoformat(),
            "end_time": (start + timedelta(minutes=minutes)).isoformat(),
        })

    def test_provider_publishes_a_slot(self):
        self.client.force_authenticate(self.service.provider.user)
        response = self.publish()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["provider"], self.service.provider.id)
        self.assertFalse(response.data["is_booked"])

    def test_requires_authentication(self):
        self.assertEqual(self.publish().status_code, status.HTTP_401_UNAUTHORIZED)

    def test_client_role_cannot_publish(self):
        self.client.force_authenticate(UserFactory(role="client"))
        self.assertEqual(self.publish().status_code, status.HTTP_403_FORBIDDEN)

    def test_provider_cannot_publish_for_someone_elses_service(self):
        self.client.force_authenticate(ProviderProfileFactory().user)
        self.assertEqual(self.publish().status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Availability.objects.count(), 0)

    def test_rejects_past_and_backwards_slots(self):
        self.client.force_authenticate(self.service.provider.user)
        past = self.publish(start=timezone.now() - timedelta(hours=1))
        backwards = self.publish(minutes=-30)
        self.assertEqual(past.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(backwards.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_overlap_across_services_but_allows_back_to_back(self):
        self.client.force_authenticate(self.service.provider.user)
        other_service = ServiceFactory(provider=self.service.provider)
        self.assertEqual(self.publish().status_code, status.HTTP_201_CREATED)
        overlapping = self.publish(start=self.start + timedelta(minutes=30), service=other_service)
        adjacent = self.publish(start=self.start + timedelta(minutes=60), service=other_service)
        self.assertEqual(overlapping.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(adjacent.status_code, status.HTTP_201_CREATED)

    def test_database_itself_refuses_overlap(self):
        slot = AvailabilityFactory(service=self.service)
        with self.assertRaises(IntegrityError), transaction.atomic():
            AvailabilityFactory(service=self.service, start_time=slot.start_time + timedelta(minutes=10))


class AvailabilityDeleteTests(APITestCase):
    def delete(self, slot):
        return self.client.delete(f"/api/providers/availability/{slot.id}/")

    def test_owner_can_withdraw_an_open_slot(self):
        slot = AvailabilityFactory()
        self.client.force_authenticate(slot.provider.user)
        self.assertEqual(self.delete(slot).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Availability.objects.exists())

    def test_booked_slot_stays(self):
        slot = AvailabilityFactory(is_booked=True)
        self.client.force_authenticate(slot.provider.user)
        self.assertEqual(self.delete(slot).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Availability.objects.exists())

    def test_other_provider_gets_404(self):
        slot = AvailabilityFactory()
        self.client.force_authenticate(ProviderProfileFactory().user)
        self.assertEqual(self.delete(slot).status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Availability.objects.exists())
