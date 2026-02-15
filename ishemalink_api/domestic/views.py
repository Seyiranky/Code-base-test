from typing import Dict, Any
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from django.shortcuts import get_object_or_404
from .models import DomesticShipment
from core.serializers import ShipmentListSerializer

@api_view(['GET'])
@permission_classes([AllowAny])
def list_domestic_shipments(req: Request) -> Response:
    ships = DomesticShipment.objects.select_related('sender', 'recipient', 'origin', 'destination')
    ser = ShipmentListSerializer(ships, many=True)
    return Response(ser.data, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([AllowAny])
def get_domestic_shipment(req: Request, tracking_number: str) -> Response:
    try:
        ship = get_object_or_404(DomesticShipment, tracking_number=tracking_number)
        ser = ShipmentListSerializer(ship)
        return Response(ser.data, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({"error": "Shipment not found", "details": str(e)}, status=status.HTTP_404_NOT_FOUND)