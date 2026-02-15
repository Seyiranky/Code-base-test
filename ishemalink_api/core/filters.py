from django_filters import rest_framework as filters
from domestic.models import DomesticShipment
from international.models import InternationalShipment
from django.db.models import Q

class ShipmentFilter(filters.FilterSet):
    status = filters.ChoiceFilter(
        field_name='status',
        choices=DomesticShipment.STATUS_OPTS,
        help_text="Filter by shipment status"
    )
    destination = filters.CharFilter(
        method='filter_destination',
        help_text="Filter by destination location/city/country name"
    )
    
    origin = filters.CharFilter(
        method='filter_origin',
        help_text="Filter by origin location/city/country name"
    )
    
    shipment_type = filters.ChoiceFilter(
        method='filter_shipment_type',
        choices=[('domestic', 'Domestic'), ('international', 'International')],
        help_text="Filter by shipment type"
    )
    
    created_after = filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte',
        help_text="Filter shipments created after this date"
    )
    
    created_before = filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte',
        help_text="Filter shipments created before this date"
    )
    
    search = filters.CharFilter(
        method='filter_search',
        help_text="Search by tracking number, sender name, or receiver name"
    )
    
    def filter_destination(self, queryset, name, value):
        return queryset.filter(
            Q(delivery_location__name__icontains=value) |
            Q(destination_city__icontains=value) |
            Q(destination_country__icontains=value)
        )
    def filter_origin(self, queryset, name, value):
        return queryset.filter(
            Q(pickup_location__name__icontains=value) |
            Q(origin_city__icontains=value) |
            Q(origin_country__icontains=value)
        )
    def filter_shipment_type(self, queryset, name, value):
        return queryset
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(tracking_number__icontains=value) |
            Q(sender_name__icontains=value) |
            Q(receiver_name__icontains=value) |
            Q(sender_phone__icontains=value) |
            Q(receiver_phone__icontains=value)
        )
    class Meta:
        model = DomesticShipment
        fields = ['status', 'destination', 'origin', 'shipment_type', 'created_after', 'created_before', 'search']


class DomesticShipmentFilter(filters.FilterSet):
    status = filters.ChoiceFilter(
        field_name='status',
        choices=DomesticShipment.STATUS_OPTS
    )
    
    transport_type = filters.ChoiceFilter(
        field_name='transport_mode',
        choices=DomesticShipment.TRANSPORT_OPTS
    )
    
    pickup_district = filters.CharFilter(
        field_name='pickup_location__name',
        lookup_expr='icontains'
    )
    
    delivery_district = filters.CharFilter(
        field_name='delivery_location__name',
        lookup_expr='icontains'
    )
    
    class Meta:
        model = DomesticShipment
        fields = ['status', 'transport_type', 'pickup_district', 'delivery_district']


class InternationalShipmentFilter(filters.FilterSet):
    status = filters.ChoiceFilter(
        field_name='status',
        choices=InternationalShipment.STATUS_OPTS
    )
    
    origin_country = filters.CharFilter(
        field_name='origin_country',
        lookup_expr='iexact'
    )
    
    destination_country = filters.CharFilter(
        field_name='destination_country',
        lookup_expr='iexact'
    )
    
    destination_city = filters.CharFilter(
        field_name='destination_city',
        lookup_expr='icontains'
    )
    
    class Meta:
        model = InternationalShipment
        fields = ['status', 'origin_country', 'destination_country', 'destination_city']
