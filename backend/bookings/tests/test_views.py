from rest_framework.test import APITestCase
from rest_framework import status

from users.factories import UserFactory
from providers.factories import AvailabilityFactory
from bookings.models import Booking
from bookings.services import create_booking


class CreateBookingViewTests(APITestCase):
    def test_requires_authentication(self):
        availability = AvailabilityFactory()
        response = self.client.post("/api/bookings/create/", {"availability_id": availability.id})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_creates_booking_for_open_slot(self):
        availability = AvailabilityFactory()
        client_user = UserFactory(role="client")
        self.client.force_authenticate(client_user)
        response = self.client.post("/api/bookings/create/", {"availability_id": availability.id})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(response.data["service_title"], availability.service.title)

    def test_rejects_already_booked_slot(self):
        availability = AvailabilityFactory(is_booked=True)
        client_user = UserFactory(role="client")
        self.client.force_authenticate(client_user)
        response = self.client.post("/api/bookings/create/", {"availability_id": availability.id})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_availability_returns_404(self):
        client_user = UserFactory(role="client")
        self.client.force_authenticate(client_user)
        response = self.client.post("/api/bookings/create/", {"availability_id": 999999})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class MyBookingsViewTests(APITestCase):
    def test_returns_only_callers_bookings(self):
        availability = AvailabilityFactory()
        other_availability = AvailabilityFactory()
        client_user = UserFactory(role="client")
        other_user = UserFactory(role="client")
        create_booking(client_user, availability.id)
        create_booking(other_user, other_availability.id)

        self.client.force_authenticate(client_user)
        response = self.client.get("/api/bookings/mine/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["availability"], availability.id)

    def test_requires_authentication(self):
        response = self.client.get("/api/bookings/mine/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
