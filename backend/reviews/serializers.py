from django.utils import timezone
from rest_framework import serializers

from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['id', 'booking', 'rating', 'comment', 'created_at']
        read_only_fields = ['created_at']

    def validate_booking(self, booking):
        request = self.context['request']
        if booking.client != request.user:
            raise serializers.ValidationError("You can only review your own bookings.")
        if booking.availability.end_time >= timezone.now():
            raise serializers.ValidationError(
                "You can only review a booking after its appointment time has passed."
            )
        return booking
