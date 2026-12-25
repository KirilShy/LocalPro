from datetime import timedelta

import factory
from django.utils import timezone

from users.factories import ProviderUserFactory
from .models import ProviderProfile, Service, Availability


class ProviderProfileFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ProviderProfile

    user = factory.SubFactory(ProviderUserFactory)
    business_name = factory.Sequence(lambda n: f"Business {n}")
    location = "Warsaw"
    category = "fitness"


class ServiceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Service

    provider = factory.SubFactory(ProviderProfileFactory)
    title = "1:1 Session"
    duration_minutes = 60
    price = "100.00"


class AvailabilityFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Availability

    provider = factory.SelfAttribute("service.provider")
    service = factory.SubFactory(ServiceFactory)
    # One slot per hour, because a provider's slots can't overlap.
    start_time = factory.Sequence(lambda n: timezone.now() + timedelta(days=1, hours=n))
    end_time = factory.LazyAttribute(lambda slot: slot.start_time + timedelta(hours=1))
