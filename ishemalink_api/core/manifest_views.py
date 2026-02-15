import logging
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Q, Prefetch
from django.core.paginator import Paginator, EmptyPage
from itertools import chain
from domestic.models import DomesticShipment
from international.models import InternationalShipment
from core.serializers import ShipmentListSerializer, ShipmentDetailSerializer
from core.pagination import StandardResultsSetPagination, ShipmentCursorPagination
from core.filters import ShipmentFilter, DomesticShipmentFilter, InternationalShipmentFilter

log = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([AllowAny])
def list_all_shipments(req):
    page_number = int(req.query_params.get('page', 1))
    page_size = min(int(req.query_params.get('size', 20)), 100)
    status_filter = req.query_params.get('status', None)
    destination_filter = req.query_params.get('destination', None)
    origin_filter = req.query_params.get('origin', None)
    shipment_type = req.query_params.get('shipment_type', None)
    search_query = req.query_params.get('search', None)
    created_after = req.query_params.get('created_after', None)
    created_before = req.query_params.get('created_before', None)
    domestic_qs = DomesticShipment.objects.select_related(
        'origin',
        'destination',
        'sender',
        'recipient'
    ).order_by('-created_at')
    international_qs = InternationalShipment.objects.select_related(
        'sender',
        'recipient'
    ).order_by('-created_at')
    
    if status_filter:
        domestic_qs = domestic_qs.filter(status=status_filter)
        international_qs = international_qs.filter(status=status_filter)
    if destination_filter:
        domestic_qs = domestic_qs.filter(
            Q(destination__name__icontains=destination_filter)
        )
        international_qs = international_qs.filter(
            Q(destination_city__icontains=destination_filter) |
            Q(destination_country__icontains=destination_filter)
        )
    
    if origin_filter:
        domestic_qs = domestic_qs.filter(
            Q(origin__name__icontains=origin_filter)
        )
        international_qs = international_qs.filter(
            Q(origin_city__icontains=origin_filter) |
            Q(origin_country__icontains=origin_filter)
        )
    
    if search_query:
        search_q = Q(tracking_number__icontains=search_query)
        domestic_qs = domestic_qs.filter(search_q)
        international_qs = international_qs.filter(search_q)
    
    if created_after:
        domestic_qs = domestic_qs.filter(created_at__gte=created_after)
        international_qs = international_qs.filter(created_at__gte=created_after)
    
    if created_before:
        domestic_qs = domestic_qs.filter(created_at__lte=created_before)
        international_qs = international_qs.filter(created_at__lte=created_before)
    
    if shipment_type == 'domestic':
        all_shipments = list(domestic_qs)
    elif shipment_type == 'international':
        all_shipments = list(international_qs)
    else:
        all_shipments = sorted(
            chain(domestic_qs, international_qs),
            key=lambda x: x.created_at,
            reverse=True
        )
    paginator = Paginator(all_shipments, page_size)
    try:
        page_obj = paginator.page(page_number)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    
    ser = ShipmentListSerializer(page_obj.object_list, many=True)
    request_path = req.build_absolute_uri(req.path)
    query_params = req.query_params.copy()
    next_link = None
    if page_obj.has_next():
        query_params['page'] = page_obj.next_page_number()
        next_link = f"{request_path}?{query_params.urlencode()}"
    
    previous_link = None
    if page_obj.has_previous():
        query_params['page'] = page_obj.previous_page_number()
        previous_link = f"{request_path}?{query_params.urlencode()}"
    
    response_data = {
        'meta': {
            'total_count': paginator.count,
            'current_page': page_obj.number,
            'total_pages': paginator.num_pages,
            'page_size': page_size,
            'next_link': next_link,
            'previous_link': previous_link,
        },
        'data': ser.data
    }
    log.info(f"Shipments list: page={page_number}, size={page_size}, total={paginator.count}")
    
    return Response(response_data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def list_domestic_shipments(req):
    queryset = DomesticShipment.objects.select_related(
        'origin',
        'destination',
        'sender',
        'recipient'
    ).order_by('-created_at')
    filterset = DomesticShipmentFilter(req.GET, queryset=queryset)
    if not filterset.is_valid():
        return Response(
            {'error': 'Invalid filter parameters', 'details': filterset.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    filtered_qs = filterset.qs
    
    search_query = req.query_params.get('search', None)
    if search_query:
        filtered_qs = filtered_qs.filter(
            Q(tracking_number__icontains=search_query) |
            Q(sender__first_name__icontains=search_query) |
            Q(recipient__first_name__icontains=search_query)
        )
    paginator = StandardResultsSetPagination()
    page = paginator.paginate_queryset(filtered_qs, req)
    if page is not None:
        ser = ShipmentListSerializer(page, many=True)
        return paginator.get_paginated_response(ser.data)
    
    ser = ShipmentListSerializer(filtered_qs, many=True)
    return Response({'data': ser.data})


@api_view(['GET'])
@permission_classes([AllowAny])
def list_international_shipments(req):
    queryset = InternationalShipment.objects.select_related(
        'sender',
        'recipient'
    ).order_by('-created_at')
    filterset = InternationalShipmentFilter(req.GET, queryset=queryset)
    if not filterset.is_valid():
        return Response(
            {'error': 'Invalid filter parameters', 'details': filterset.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    filtered_qs = filterset.qs
    
    search_query = req.query_params.get('search', None)
    if search_query:
        filtered_qs = filtered_qs.filter(
            Q(tracking_number__icontains=search_query) |
            Q(sender__first_name__icontains=search_query) |
            Q(recipient__first_name__icontains=search_query)
        )
    paginator = StandardResultsSetPagination()
    page = paginator.paginate_queryset(filtered_qs, req)
    if page is not None:
        ser = ShipmentListSerializer(page, many=True)
        return paginator.get_paginated_response(ser.data)
    
    ser = ShipmentListSerializer(filtered_qs, many=True)
    return Response({'data': ser.data})


@api_view(['GET'])
@permission_classes([AllowAny])
def get_shipment_detail(req, tracking_number):
    try:
        shipment = DomesticShipment.objects.select_related(
            'pickup_location',
            'delivery_location',
            'sender',
            'receiver'
        ).get(tracking_number=tracking_number)
    except DomesticShipment.DoesNotExist:
        try:
            shipment = InternationalShipment.objects.select_related(
                'sender',
                'receiver'
            ).get(tracking_number=tracking_number)
        except InternationalShipment.DoesNotExist:
            return Response(
                {'error': f'Shipment with tracking number {tracking_number} not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    ser = ShipmentDetailSerializer(shipment)
    return Response(ser.data, status=status.HTTP_200_OK)
