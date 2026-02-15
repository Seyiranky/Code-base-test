import logging
from django.core.cache import cache
from django.conf import settings
from django.utils import timezone
from typing import Optional, Dict, Any
from decimal import Decimal

log = logging.getLogger(__name__)

TARIFF_CACHE_KEY = "pricing:tariffs:all"
ZONE_CACHE_KEY = "pricing:zones:all"
TARIFF_BY_ZONE_KEY = "pricing:tariffs:zone:{zone_code}"
CACHE_VERSION_KEY = "pricing:cache:version"
TARIFF_CACHE_TTL = getattr(settings, 'TARIFF_CACHE_TTL', 3600)

def get_cache_key_with_version(base_key: str) -> str:
    version = cache.get(CACHE_VERSION_KEY, 1)
    return f"{base_key}:v{version}"

def invalidate_tariff_cache():
    current_version = cache.get(CACHE_VERSION_KEY, 1)
    new_version = current_version + 1
    cache.set(CACHE_VERSION_KEY, new_version, timeout=None)
    log.info(f"Tariff cache invalidated. Version: {current_version} -> {new_version}")
    return new_version


def get_all_tariffs_cached() -> Optional[Dict[str, Any]]:
    cache_key = get_cache_key_with_version(TARIFF_CACHE_KEY)
    cached_data = cache.get(cache_key)
    if cached_data is not None:
        log.debug(f"Cache HIT: {cache_key}")
        return cached_data
    
    log.debug(f"Cache MISS: {cache_key}")
    return None


def set_tariffs_cache(data: Dict[str, Any], ttl: Optional[int] = None):
    if ttl is None:
        ttl = TARIFF_CACHE_TTL
    cache_key = get_cache_key_with_version(TARIFF_CACHE_KEY)
    cache.set(cache_key, data, timeout=ttl)
    log.info(f"Tariffs cached with TTL: {ttl}s")


def get_tariffs_by_zone_cached(zone_code: str) -> Optional[Dict[str, Any]]:
    cache_key = get_cache_key_with_version(TARIFF_BY_ZONE_KEY.format(zone_code=zone_code))
    cached_data = cache.get(cache_key)
    if cached_data is not None:
        log.debug(f"Cache HIT: Zone {zone_code}")
        return cached_data
    
    log.debug(f"Cache MISS: Zone {zone_code}")
    return None


def set_zone_tariffs_cache(zone_code: str, data: Dict[str, Any], ttl: Optional[int] = None):
    if ttl is None:
        ttl = TARIFF_CACHE_TTL
    cache_key = get_cache_key_with_version(TARIFF_BY_ZONE_KEY.format(zone_code=zone_code))
    cache.set(cache_key, data, timeout=ttl)
    log.debug(f"Zone {zone_code} tariffs cached")


def get_all_zones_cached() -> Optional[list]:
    cache_key = get_cache_key_with_version(ZONE_CACHE_KEY)
    cached_data = cache.get(cache_key)
    if cached_data is not None:
        log.debug("Cache HIT: Zones")
        return cached_data
    
    log.debug("Cache MISS: Zones")
    return None


def set_zones_cache(data: list, ttl: Optional[int] = None):
    if ttl is None:
        ttl = TARIFF_CACHE_TTL
    cache_key = get_cache_key_with_version(ZONE_CACHE_KEY)
    cache.set(cache_key, data, timeout=ttl)
    log.info(f"Zones cached with TTL: {ttl}s")


def clear_all_pricing_cache():
    invalidate_tariff_cache()
    log.info("All pricing cache cleared")

def get_cache_stats() -> Dict[str, Any]:
    from pricing.models import CacheStats
    stats = CacheStats.objects.all()
    total_hits = sum(s.cache_hits for s in stats)
    total_misses = sum(s.cache_misses for s in stats)
    total_requests = total_hits + total_misses
    
    return {
        'total_hits': total_hits,
        'total_misses': total_misses,
        'total_requests': total_requests,
        'hit_rate': (total_hits / total_requests * 100) if total_requests > 0 else 0,
        'cache_version': cache.get(CACHE_VERSION_KEY, 1),
        'endpoints': [
            {
                'endpoint': s.endpoint,
                'hits': s.cache_hits,
                'misses': s.cache_misses,
                'hit_rate': s.hit_rate,
                'last_accessed': s.last_accessed
            }
            for s in stats
        ]
    }


def record_cache_hit(endpoint: str):
    from pricing.models import CacheStats
    stat, created = CacheStats.objects.get_or_create(
        endpoint=endpoint,
        defaults={'cache_hits': 0, 'cache_misses': 0}
    )
    if not created:
        stat.cache_hits += 1
        stat.save()


def record_cache_miss(endpoint: str):
    from pricing.models import CacheStats
    stat, created = CacheStats.objects.get_or_create(
        endpoint=endpoint,
        defaults={'cache_hits': 0, 'cache_misses': 0}
    )
    if not created:
        stat.cache_misses += 1
        stat.save()
