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
    start_time = factory.LazyFunction(lambda: timezone.now() + timedelta(days=1))
    end_time = factory.LazyFunction(lambda: timezone.now() + timedelta(days=1, hours=1))
