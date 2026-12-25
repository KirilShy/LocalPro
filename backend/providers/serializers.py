from django.utils import timezone
from rest_framework import serializers

from .models import ProviderProfile, Service, Availability


class AvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Availability
        fields = [
            'id', 'provider', 'service', 'start_time', 'end_time', 'is_booked',
        ]
        read_only_fields = ['provider', 'is_booked']

    def validate_service(self, service):
        if service.provider.user != self.context['request'].user:
            raise serializers.ValidationError("You can only publish times for your own services.")
        return service

    def validate_start_time(self, start_time):
        if start_time <= timezone.now():
            raise serializers.ValidationError("A slot must start in the future.")
        return start_time

    def validate(self, attrs):
        if attrs['end_time'] <= attrs['start_time']:
            raise serializers.ValidationError({'end_time': "A slot must end after it starts."})
        return attrs


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = [
            'id', 'provider', 'title', 'description', 'duration_minutes', 'price', 'is_active'
        ]
        read_only_fields = ['provider']


class ProviderProfileSerializer(serializers.ModelSerializer):
    services = ServiceSerializer(many=True, read_only=True)

    class Meta:
        model = ProviderProfile
        fields = [
            'id', 'user', 'business_name', 'bio', 'location', 'category', 'avg_rating', 'services', 'created_at'
        ]
        read_only_fields = ['user', 'created_at', 'avg_rating']