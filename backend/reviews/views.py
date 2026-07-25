from django.db.models import Avg
from rest_framework import generics, permissions

from .models import Review
from .serializers import ReviewSerializer


class ReviewListCreateView(generics.ListCreateAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = Review.objects.select_related('booking__availability__provider').order_by('-created_at')
        provider_id = self.request.query_params.get('provider')
        if provider_id:
            queryset = queryset.filter(booking__availability__provider_id=provider_id)
        return queryset

    def perform_create(self, serializer):
        review = serializer.save()
        provider = review.booking.availability.provider
        avg = Review.objects.filter(
            booking__availability__provider=provider
        ).aggregate(Avg('rating'))['rating__avg']
        provider.avg_rating = round(avg, 2)
        provider.save(update_fields=['avg_rating'])
