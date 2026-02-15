from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.response import Response
from core.async_views import (
    update_international_shipment_status,
    get_international_tracking_history
)
from .views import list_international_shipments, get_international_shipment

@api_view(['GET'])
def international_root(req):
    return Response({
        'message': 'International Shipments API',
        'transport_mode': 'TRUCK',
        'destinations': {
            'Uganda': 'Kampala',
            'Kenya': 'Nairobi',
            'DRC': 'Goma'
        },
        'required_documents': [
            'TIN (Tax Identification Number)',
            'Passport',
            'Export Permit',
            'Import Permit',
            'Customs Declaration',
            'Commercial Invoice'
        ],
        'features': [
            'Customs clearance support',
            'Border checkpoint tracking',
            'Document verification',
            'EAC trade facilitation'
        ]
    })

urlpatterns = [
    path('', international_root, name='international-root'),
    
    path('shipments/', list_international_shipments, name='international-list'),
    path('shipments/<str:tracking_number>/', get_international_shipment, name='international-detail'),
    path(
        'shipments/<str:tracking_number>/update-status/',
        update_international_shipment_status,
        name='international-update-status'
    ),
    path(
        'shipments/<str:tracking_number>/tracking/',
        get_international_tracking_history,
        name='international-tracking-history'
    ),
]
