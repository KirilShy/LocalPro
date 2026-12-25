from django.urls import path
from .views import (
    ProviderProfileListView,
    ProviderProfileDetailView,
    ServiceListCreateView,
    ServiceDetailView,
    AvailabilityListCreateView,
    AvailabilityDeleteView,
)

urlpatterns = [
    path('profiles/', ProviderProfileListView.as_view(), name='provider_profile_list'),
    path('profiles/<int:pk>/', ProviderProfileDetailView.as_view(), name='provider_profile_detail'),
    path('services/', ServiceListCreateView.as_view(), name='service_list_create'),
    path('services/<int:pk>/', ServiceDetailView.as_view(), name='service_detail'),
    path('availability/', AvailabilityListCreateView.as_view(), name='availability_list'),
    path('availability/<int:pk>/', AvailabilityDeleteView.as_view(), name='availability_delete'),
]
