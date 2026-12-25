from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from providers.models import Availability
from .models import Booking


def create_booking(client, availability_id):
    """Book a slot for a client.

    The row lock makes simultaneous requests for one slot queue up: the first
    marks it booked, and the next one reads that before deciding.
    """
    with transaction.atomic():
        slot = (
            Availability.objects.select_for_update(of=('self',))
            .select_related('provider')
            .get(id=availability_id)
        )

        if slot.is_booked:
            raise ValidationError("Slot is already booked")
        if slot.start_time <= timezone.now():
            raise ValidationError("Slot has already started")
        if slot.provider.user_id == client.id:
            raise ValidationError("You can't book your own slot")

        slot.is_booked = True
        slot.save(update_fields=['is_booked'])

        return Booking.objects.create(client=client, availability=slot)
