from rest_framework import generics, permissions as drf_permissions
from rest_framework.exceptions import ValidationError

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


class AvailabilityListView(generics.ListAPIView):
    serializer_class = AvailabilitySerializer

    def get_queryset(self):
        queryset = Availability.objects.filter(is_booked=False)
        service_id = self.request.query_params.get('service')
        if service_id:
            queryset = queryset.filter(service_id=service_id)
        return queryset
