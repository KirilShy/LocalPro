from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions as drf_permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import ProviderProfile, Service, Availability
from .serializers import ProviderProfileSerializer, ServiceSerializer, AvailabilitySerializer
from .permissions import IsProviderRole, IsProfileOwnerOrReadOnly, IsServiceOwnerOrReadOnly


class ProviderProfileListView(generics.ListCreateAPIView):
    queryset = ProviderProfile.objects.all()
    serializer_class = ProviderProfileSerializer
    permission_classes = [drf_permissions.IsAuthenticatedOrReadOnly, IsProviderRole]

    def perform_create(self, serializer):
        if ProviderProfile.objects.filter(user=self.request.user).exists():
            raise ValidationError("You already have a provider profile.")
        serializer.save(user=self.request.user)


class ProviderProfileDetailView(generics.RetrieveUpdateAPIView):
    queryset = ProviderProfile.objects.all()
    serializer_class = ProviderProfileSerializer
    permission_classes = [drf_permissions.IsAuthenticatedOrReadOnly, IsProfileOwnerOrReadOnly]


class ServiceListCreateView(generics.ListCreateAPIView):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [drf_permissions.IsAuthenticatedOrReadOnly, IsProviderRole]

    def perform_create(self, serializer):
        try:
            profile = self.request.user.provider_profile
        except ProviderProfile.DoesNotExist:
            raise ValidationError("You must create a provider profile before adding services.")
        serializer.save(provider=profile)


class ServiceDetailView(generics.RetrieveUpdateAPIView):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [drf_permissions.IsAuthenticatedOrReadOnly, IsServiceOwnerOrReadOnly]


class AvailabilityListCreateView(generics.ListCreateAPIView):
    """Open, upcoming slots for everyone; publishing for the provider who owns the service."""

    serializer_class = AvailabilitySerializer
    permission_classes = [drf_permissions.IsAuthenticatedOrReadOnly, IsProviderRole]

    def get_queryset(self):
        queryset = Availability.objects.filter(
            is_booked=False, service__is_active=True, start_time__gt=timezone.now()
        )
        service_id = self.request.query_params.get('service')
        if service_id:
            if not service_id.isdigit():
                raise ValidationError({'service': "Must be a service id."})
            queryset = queryset.filter(service_id=service_id)
        return queryset

    def perform_create(self, serializer):
        try:
            # The savepoint keeps the outer transaction usable after the constraint fires.
            with transaction.atomic():
                serializer.save(provider=serializer.validated_data['service'].provider)
        except IntegrityError as exc:
            raise ValidationError("This overlaps another of your slots.") from exc


class AvailabilityDeleteView(generics.DestroyAPIView):
    """A provider can withdraw a slot until someone books it."""

    serializer_class = AvailabilitySerializer
    permission_classes = [drf_permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Availability.objects.none()
        return Availability.objects.filter(provider__user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            # The same row lock as in create_booking, so a slot can't be booked
            # between the check and the delete.
            slot = get_object_or_404(self.get_queryset().select_for_update(), pk=kwargs['pk'])
            if slot.is_booked:
                raise ValidationError("A booked slot can't be removed.")
            slot.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
