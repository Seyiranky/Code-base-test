import logging
from decimal import Decimal
from typing import Dict, Any, Optional
from django.utils import timezone
from pricing.models import Zone, Tariff
from pricing.cache_utils import (
    get_all_tariffs_cached,
    set_tariffs_cache,
    get_tariffs_by_zone_cached,
    set_zone_tariffs_cache,
    record_cache_hit,
    record_cache_miss
)
log = logging.getLogger(__name__)


class PriceCalculator:
    @staticmethod
    def get_all_tariffs() -> Dict[str, Any]:
        cached_data = get_all_tariffs_cached()
        if cached_data is not None:
            record_cache_hit('tariffs_list')
            return cached_data
        
        record_cache_miss('tariffs_list')
        log.info("Fetching tariffs from database (cache miss)")
        tariffs = Tariff.objects.filter(
            is_active=True,
            zone__is_active=True
        ).select_related('zone').order_by('zone__code', 'min_weight')
        data = {
            'cached_at': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
            'cache_source': 'database',
            'zones': {},
            'rates': {}
        }
        for tariff in tariffs:
            zone_code = tariff.zone.code
            
            if zone_code not in data['zones']:
                data['zones'][zone_code] = {
                    'name': tariff.zone.name,
                    'description': tariff.zone.description,
                    'tariffs': []
                }
            
            tariff_data = {
                'id': tariff.id,
                'base_rate': float(tariff.base_rate),
                'per_kg_rate': float(tariff.per_kg_rate),
                'min_weight': float(tariff.min_weight),
                'max_weight': float(tariff.max_weight) if tariff.max_weight else None,
                'effective_date': tariff.effective_date.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            data['zones'][zone_code]['tariffs'].append(tariff_data)
            
            if tariff.min_weight == 0:
                data['rates'][f'{zone_code}_base'] = float(tariff.base_rate)
                data['rates'][f'{zone_code}_kg_rate'] = float(tariff.per_kg_rate)
        set_tariffs_cache(data)
        data['cache_source'] = 'database'
        return data
    
    @staticmethod
    def calculate_shipping_cost(zone_code: str, weight: Decimal, **kwargs) -> Dict[str, Any]:
        if weight < 0:
            raise ValueError("Weight cannot be negative")
        weight = Decimal(str(weight))
        
        cached_tariffs = get_tariffs_by_zone_cached(zone_code)
        cache_hit = cached_tariffs is not None
        if cache_hit:
            record_cache_hit('pricing_calculate')
        else:
            record_cache_miss('pricing_calculate')
        
        try:
            zone = Zone.objects.get(code=zone_code, is_active=True)
        except Zone.DoesNotExist:
            raise ValueError(f"Invalid or inactive zone: {zone_code}")
        tariff = Tariff.objects.filter(
            zone=zone,
            is_active=True,
            min_weight__lte=weight
        ).filter(
            models.Q(max_weight__isnull=True) | models.Q(max_weight__gte=weight)
        ).order_by('-min_weight').first()
        if not tariff:
            tariff = Tariff.objects.filter(
                zone=zone,
                is_active=True
            ).order_by('min_weight').first()
            if not tariff:
                raise ValueError(f"No active tariff found for zone {zone_code}")
        
        cost = tariff.calculate_cost(weight)
        if not cache_hit:
            zone_tariffs = {
                'zone': zone_code,
                'tariff_id': tariff.id,
                'base_rate': float(tariff.base_rate),
                'per_kg_rate': float(tariff.per_kg_rate)
            }
            set_zone_tariffs_cache(zone_code, zone_tariffs)
        return {
            'zone': zone_code,
            'zone_name': zone.name,
            'weight_kg': float(weight),
            'base_rate': float(tariff.base_rate),
            'per_kg_rate': float(tariff.per_kg_rate),
            'calculated_cost': float(cost),
            'currency': 'RWF',
            'cache_hit': cache_hit,
            'tariff_id': tariff.id,
            'calculation_timestamp': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
            'breakdown': {
                'base_fee': float(tariff.base_rate),
                'weight_charge': float(weight * tariff.per_kg_rate),
                'total': float(cost)
            }
        }
    
    @staticmethod
    def get_zone_info(zone_code: str) -> Dict[str, Any]:
        try:
            zone = Zone.objects.get(code=zone_code, is_active=True)
        except Zone.DoesNotExist:
            raise ValueError(f"Invalid or inactive zone: {zone_code}")
        tariffs = Tariff.objects.filter(
            zone=zone,
            is_active=True
        ).order_by('min_weight')
        
        return {
            'code': zone.code,
            'name': zone.name,
            'description': zone.description,
            'tariffs': [
                {
                    'base_rate': float(t.base_rate),
                    'per_kg_rate': float(t.per_kg_rate),
                    'min_weight': float(t.min_weight),
                    'max_weight': float(t.max_weight) if t.max_weight else None,
                    'effective_date': t.effective_date.strftime('%Y-%m-%d')
                }
                for t in tariffs
            ]
        }


from django.db import models
