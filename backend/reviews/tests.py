from datetime import timedelta

from rest_framework import status
from rest_framework.test import APITestCase

from bookings.services import create_booking
from providers.factories import AvailabilityFactory, ServiceFactory
from users.factories import UserFactory
from .models import Review


class ReviewListCreateTests(APITestCase):
    def _completed_booking(self, client_user=None, provider=None):
        client_user = client_user or UserFactory(role="client")
        kwargs = {"service": ServiceFactory(provider=provider)} if provider else {}
        availability = AvailabilityFactory(**kwargs)
        booking = create_booking(client_user, availability.id)
        # Only future slots can be booked, so book first and then let time pass.
        availability.start_time -= timedelta(days=60)
        availability.end_time -= timedelta(days=60)
        availability.save(update_fields=["start_time", "end_time"])
        booking.refresh_from_db()
        return booking, client_user

    def _upcoming_booking(self, client_user=None):
        client_user = client_user or UserFactory(role="client")
        availability = AvailabilityFactory()
        booking = create_booking(client_user, availability.id)
        return booking, client_user

    def test_client_can_review_completed_booking(self):
        booking, client_user = self._completed_booking()
        self.client.force_authenticate(client_user)
        response = self.client.post("/api/reviews/", {"booking": booking.id, "rating": 5, "comment": "Great!"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 1)

    def test_cannot_review_upcoming_booking(self):
        booking, client_user = self._upcoming_booking()
        self.client.force_authenticate(client_user)
        response = self.client.post("/api/reviews/", {"booking": booking.id, "rating": 5})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_review_someone_elses_booking(self):
        booking, _owner = self._completed_booking()
        other_user = UserFactory(role="client")
        self.client.force_authenticate(other_user)
        response = self.client.post("/api/reviews/", {"booking": booking.id, "rating": 1})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_review_same_booking_twice(self):
        booking, client_user = self._completed_booking()
        self.client.force_authenticate(client_user)
        self.client.post("/api/reviews/", {"booking": booking.id, "rating": 4})
        response = self.client.post("/api/reviews/", {"booking": booking.id, "rating": 2})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Review.objects.count(), 1)

    def test_rating_out_of_range_rejected(self):
        booking, client_user = self._completed_booking()
        self.client.force_authenticate(client_user)
        response = self.client.post("/api/reviews/", {"booking": booking.id, "rating": 6})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_creating_review_updates_provider_avg_rating(self):
        booking_a, client_a = self._completed_booking()
        provider = booking_a.availability.provider
        booking_b, client_b = self._completed_booking(provider=provider)

        self.client.force_authenticate(client_a)
        self.client.post("/api/reviews/", {"booking": booking_a.id, "rating": 5})
        self.client.force_authenticate(client_b)
        self.client.post("/api/reviews/", {"booking": booking_b.id, "rating": 3})

        provider.refresh_from_db()
        self.assertEqual(float(provider.avg_rating), 4.0)

    def test_list_is_public_and_filterable_by_provider(self):
        booking, client_user = self._completed_booking()
        provider = booking.availability.provider
        self.client.force_authenticate(client_user)
        self.client.post("/api/reviews/", {"booking": booking.id, "rating": 5})

        response = self.client.get("/api/reviews/", {"provider": provider.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_requires_authentication_to_create(self):
        booking, _ = self._completed_booking()
        response = self.client.post("/api/reviews/", {"booking": booking.id, "rating": 5})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
