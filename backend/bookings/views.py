from rest_framework import views, generics, permissions, status as http_status
from rest_framework.response import Response
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema

from providers.models import Availability
from .models import Booking
from .serializers import BookingSerializer, CreateBookingSerializer
from .services import create_booking


class CreateBookingView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=CreateBookingSerializer, responses={201: BookingSerializer})
    def post(self, request):
        data = CreateBookingSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            booking = create_booking(request.user, data.validated_data['availability_id'])
        except ValidationError as e:
            return Response({'detail': e.message}, status=http_status.HTTP_400_BAD_REQUEST)
        except Availability.DoesNotExist:
            return Response({'detail': "Slot not found"}, status=http_status.HTTP_404_NOT_FOUND)

        serializer = BookingSerializer(booking)
        return Response(serializer.data, status=http_status.HTTP_201_CREATED)


class MyBookingsView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Booking.objects.none()
        return Booking.objects.filter(
            client=self.request.user
        ).select_related('availability__provider', 'availability__service', 'review').order_by('-created_at')