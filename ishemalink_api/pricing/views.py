import logging
from typing import Dict, Any
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.request import Request
from django.utils import timezone
from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema, OpenApiResponse
from pricing.price_calculator import PriceCalculator
from pricing.serializers import PriceCalculationRequestSerializer, PriceCalculationResponseSerializer, CacheClearResponseSerializer, CacheStatsSerializer
from pricing.cache_utils import clear_all_pricing_cache, get_cache_stats, invalidate_tariff_cache

log = logging.getLogger(__name__)

@extend_schema(responses={200: OpenApiResponse(description='Cached tariffs')}, tags=['Pricing'])
@api_view(['GET'])
@permission_classes([AllowAny])
def get_tariffs(req: Request) -> Response:
    try:
        tariff_data = PriceCalculator.get_all_tariffs()
        cache_hit = tariff_data.get('cache_source') != 'database'
        tariff_data['cached_at'] = timezone.now().strftime('%Y-%m-%d %H:%M:%S')
        resp = Response(tariff_data, status=status.HTTP_200_OK)
        resp['Cache-Control'] = 'public, max-age=3600'
        resp['X-Cache-Hit'] = 'TRUE' if cache_hit else 'FALSE'
        resp['X-Cache-Source'] = 'server-cache' if cache_hit else 'database'
        log.info(f"Tariffs retrieved. Cache hit: {cache_hit}")
        return resp
    except Exception as e:
        log.error(f"Error fetching tariffs: {str(e)}", exc_info=True)
        return Response({'error': 'Failed to fetch tariffs', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def calculate_price(req: Request) -> Response:
    ser = PriceCalculationRequestSerializer(data=req.data)
    if not ser.is_valid():
        return Response({'error': 'Invalid req data', 'details': ser.errors}, status=status.HTTP_400_BAD_REQUEST)
    zn = ser.validated_data['zone']
    wt = ser.validated_data['weight']
    try:
        res = PriceCalculator.calculate_shipping_cost(zn, wt)
        resp = Response(res, status=status.HTTP_200_OK)
        resp['Cache-Control'] = 'private, max-age=600'
        resp['X-Cache-Hit'] = 'TRUE' if res['cache_hit'] else 'FALSE'
        log.info(f"Price calculated for {zn}, {wt}kg: {res['calculated_cost']} RWF (cache hit: {res['cache_hit']})")
        return resp
    except ValueError as e:
        log.warning(f"Price calculation error: {str(e)}")
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        log.error(f"Unexpected error in price calculation: {str(e)}", exc_info=True)
        return Response({'error': 'Failed to calculate price', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def clear_tariff_cache(req: Request) -> Response:
    try:
        new_ver = invalidate_tariff_cache()
        resp_data = {'message': 'Tariff cache cleared successfully', 'cleared_at': timezone.now(), 'new_cache_version': new_ver, 'success': True}
        ser = CacheClearResponseSerializer(resp_data)
        log.info(f"Cache cleared by admin user: {req.user.username if req.user.is_authenticated else 'Unknown'}")
        return Response(ser.data, status=status.HTTP_200_OK)
    except Exception as e:
        log.error(f"Error clearing cache: {str(e)}", exc_info=True)
        return Response({'message': 'Failed to clear cache', 'error': str(e), 'success': False}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAdminUser])
def get_cache_statistics(req: Request) -> Response:
    try:
        stats = get_cache_stats()
        return Response(stats, status=status.HTTP_200_OK)
    except Exception as e:
        log.error(f"Error fetching cache stats: {str(e)}", exc_info=True)
        return Response({'error': 'Failed to fetch cache statistics', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([AllowAny])
def get_zone_info(req: Request, zone_code: str) -> Response:
    try:
        zone_inf = PriceCalculator.get_zone_info(zone_code)
        resp = Response(zone_inf, status=status.HTTP_200_OK)
        resp['Cache-Control'] = 'public, max-age=3600'
        return resp
    except ValueError as e:
        return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        log.error(f"Error fetching zone info: {str(e)}", exc_info=True)
        return Response({'error': 'Failed to fetch zone information', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
