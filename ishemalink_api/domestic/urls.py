from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.response import Response
from core.async_views import (
    update_domestic_shipment_status,
    get_domestic_tracking_history
)
from .views import list_domestic_shipments, get_domestic_shipment

@api_view(['GET'])
def domestic_root(req):
    return Response({
        'message': 'Domestic Shipments API',
        'transport_modes': ['MOTO', 'BUS'],
        'coverage': '30 Districts, 416 Sectors in Rwanda',
        'features': [
            'Last-mile connectivity to rural areas',
            'Offline tracking support',
            'Agent-assisted delivery',
            'Perishable goods handling'
        ]
    })

urlpatterns = [
    path('', domestic_root, name='domestic-root'),
    
    path('shipments/', list_domestic_shipments, name='domestic-list'),
    path('shipments/<str:tracking_number>/', get_domestic_shipment, name='domestic-detail'),
    path(
        'shipments/<str:tracking_number>/update-status/',
        update_domestic_shipment_status,
        name='domestic-update-status'
    ),
    path(
        'shipments/<str:tracking_number>/tracking/',
        get_domestic_tracking_history,
        name='domestic-tracking-history'
    ),
]
