from django.test import TestCase, override_settings
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from unittest.mock import patch, MagicMock
from django.contrib.auth import get_user_model
from pricing.models import Zone, Tariff, CacheStats
from pricing.price_calculator import PriceCalculator
from pricing.cache_utils import (
    invalidate_tariff_cache,
    get_all_tariffs_cached,
    set_tariffs_cache,
    get_cache_stats,
    TARIFF_CACHE_KEY,
    CACHE_VERSION_KEY
)

User = get_user_model()


class ZoneModelTest(TestCase):
    def test_zone_creation(self):
        zone = Zone.objects.create(
            code='zone_1',
            name='Zone 1 - Kigali',
            description='Test zone',
            is_active=True
        )
        self.assertEqual(str(zone), 'zone_1 - Zone 1 - Kigali')
        self.assertTrue(zone.is_active)

class TariffModelTest(TestCase):
    def setUp(self):
        self.zone = Zone.objects.create(
            code='zone_1',
            name='Zone 1',
            is_active=True
        )
    
    def test_tariff_creation(self):
        tariff = Tariff.objects.create(
            zone=self.zone,
            base_rate=Decimal('1500.00'),
            per_kg_rate=Decimal('150.00'),
            min_weight=Decimal('0.00'),
            effective_date=timezone.now(),
            is_active=True
        )
        self.assertEqual(tariff.base_rate, Decimal('1500.00'))
        self.assertTrue(tariff.is_active)
    def test_calculate_cost(self):
        tariff = Tariff.objects.create(
            zone=self.zone,
            base_rate=Decimal('1500.00'),
            per_kg_rate=Decimal('150.00'),
            min_weight=Decimal('0.00'),
            effective_date=timezone.now(),
            is_active=True
        )
        cost = tariff.calculate_cost(Decimal('5.00'))
        expected = Decimal('1500.00') + (Decimal('5.00') * Decimal('150.00'))
        self.assertEqual(cost, expected)
        self.assertEqual(cost, Decimal('2250.00'))

class CacheUtilsTest(TestCase):
    def setUp(self):
        cache.clear()
    
    def tearDown(self):
        cache.clear()
    
    def test_cache_invalidation(self):
        cache.set(CACHE_VERSION_KEY, 1)
        new_version = invalidate_tariff_cache()
        self.assertEqual(new_version, 2)
        self.assertEqual(cache.get(CACHE_VERSION_KEY), 2)
    
    def test_cache_set_and_get(self):
        test_data = {'rates': {'zone_1_base': 1500}}
        set_tariffs_cache(test_data, ttl=300)
        cached = get_all_tariffs_cached()
        
        self.assertIsNotNone(cached)
        self.assertEqual(cached['rates']['zone_1_base'], 1500)
    
    def test_cache_miss(self):
        cached = get_all_tariffs_cached()
        self.assertIsNone(cached)

class PriceCalculatorTest(TestCase):
    def setUp(self):
        cache.clear()
        
        self.zone1 = Zone.objects.create(
            code='zone_1',
            name='Zone 1 - Kigali',
            is_active=True
        )
        self.tariff1 = Tariff.objects.create(
            zone=self.zone1,
            base_rate=Decimal('1500.00'),
            per_kg_rate=Decimal('150.00'),
            min_weight=Decimal('0.00'),
            effective_date=timezone.now(),
            is_active=True
        )
    
    def tearDown(self):
        cache.clear()
    
    def test_get_all_tariffs_from_database(self):
        cache.clear()
        tariffs = PriceCalculator.get_all_tariffs()
        
        self.assertIn('zones', tariffs)
        self.assertIn('rates', tariffs)
        self.assertIn('zone_1', tariffs['zones'])
        self.assertEqual(tariffs['rates']['zone_1_base'], 1500.0)
    
    def test_calculate_shipping_cost(self):
        result = PriceCalculator.calculate_shipping_cost('zone_1', Decimal('5.00'))
        self.assertEqual(result['zone'], 'zone_1')
        self.assertEqual(result['weight_kg'], 5.0)
        self.assertEqual(result['base_rate'], 1500.0)
        self.assertEqual(result['per_kg_rate'], 150.0)
        self.assertEqual(result['calculated_cost'], 2250.0)
        self.assertIn('cache_hit', result)
    
    def test_calculate_cost_invalid_zone(self):
        with self.assertRaises(ValueError):
            PriceCalculator.calculate_shipping_cost('invalid_zone', Decimal('5.00'))
    def test_calculate_cost_negative_weight(self):
        with self.assertRaises(ValueError):
            PriceCalculator.calculate_shipping_cost('zone_1', Decimal('-1.00'))

class PricingAPITest(APITestCase):
    def setUp(self):
        cache.clear()
        
        self.zone1 = Zone.objects.create(
            code='zone_1',
            name='Zone 1 - Kigali',
            is_active=True
        )
        self.zone2 = Zone.objects.create(
            code='zone_2',
            name='Zone 2 - Provinces',
            is_active=True
        )
        
        Tariff.objects.create(
            zone=self.zone1,
            base_rate=Decimal('1500.00'),
            per_kg_rate=Decimal('150.00'),
            min_weight=Decimal('0.00'),
            effective_date=timezone.now(),
            is_active=True
        )
        
        Tariff.objects.create(
            zone=self.zone2,
            base_rate=Decimal('2500.00'),
            per_kg_rate=Decimal('200.00'),
            min_weight=Decimal('0.00'),
            effective_date=timezone.now(),
            is_active=True
        )
        
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@test.com',
            password='admin123'
        )
    def tearDown(self):
        cache.clear()
    
    def test_get_tariffs_endpoint(self):
        response = self.client.get('/api/pricing/tariffs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('zones', response.data)
        self.assertIn('rates', response.data)
        self.assertIn('cached_at', response.data)
        
        self.assertIn('Cache-Control', response)
        self.assertIn('X-Cache-Hit', response)
    def test_get_tariffs_cache_hit(self):
        response1 = self.client.get('/api/pricing/tariffs/')
        cache_hit1 = response1['X-Cache-Hit']
        response2 = self.client.get('/api/pricing/tariffs/')
        cache_hit2 = response2['X-Cache-Hit']
        self.assertEqual(response1.status_code, status.HTTP_200_OK)
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
    def test_calculate_price_endpoint(self):
        data = {
            'zone': 'zone_1',
            'weight': 5.5
        }
        response = self.client.post('/api/pricing/calculate/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['zone'], 'zone_1')
        self.assertEqual(response.data['weight_kg'], 5.5)
        self.assertIn('calculated_cost', response.data)
        self.assertIn('breakdown', response.data)
        self.assertIn('cache_hit', response.data)
        
        self.assertIn('Cache-Control', response)
        self.assertIn('X-Cache-Hit', response)
    def test_calculate_price_invalid_data(self):
        response = self.client.post('/api/pricing/calculate/', {'weight': 5.0}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.post('/api/pricing/calculate/', {'zone': 'zone_1'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.client.post('/api/pricing/calculate/', {'zone': 'zone_1', 'weight': -1}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    def test_clear_cache_requires_admin(self):
        response = self.client.post('/api/pricing/admin/cache/clear-tariffs/')
        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])
    def test_clear_cache_endpoint(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/pricing/admin/cache/clear-tariffs/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('message', response.data)
        self.assertIn('cleared_at', response.data)
        self.assertIn('new_cache_version', response.data)
        self.assertTrue(response.data['success'])
    
    def test_get_cache_stats_requires_admin(self):
        response = self.client.get('/api/pricing/admin/cache/stats/')
        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])
    def test_get_cache_stats_endpoint(self):
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/pricing/admin/cache/stats/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_hits', response.data)
        self.assertIn('total_misses', response.data)
        self.assertIn('hit_rate', response.data)


class CacheInvalidationSignalTest(TestCase):
    def setUp(self):
        cache.clear()
        cache.set(CACHE_VERSION_KEY, 1)
        
        self.zone = Zone.objects.create(
            code='zone_1',
            name='Zone 1',
            is_active=True
        )
    
    def tearDown(self):
        cache.clear()
    
    def test_cache_invalidated_on_tariff_create(self):
        initial_version = cache.get(CACHE_VERSION_KEY)
        Tariff.objects.create(
            zone=self.zone,
            base_rate=Decimal('1500.00'),
            per_kg_rate=Decimal('150.00'),
            min_weight=Decimal('0.00'),
            effective_date=timezone.now(),
            is_active=True
        )
        
        new_version = cache.get(CACHE_VERSION_KEY)
        self.assertGreater(new_version, initial_version)
    
    def test_cache_invalidated_on_tariff_update(self):
        tariff = Tariff.objects.create(
            zone=self.zone,
            base_rate=Decimal('1500.00'),
            per_kg_rate=Decimal('150.00'),
            min_weight=Decimal('0.00'),
            effective_date=timezone.now(),
            is_active=True
        )
        initial_version = cache.get(CACHE_VERSION_KEY)
        
        tariff.base_rate = Decimal('2000.00')
        tariff.save()
        
        new_version = cache.get(CACHE_VERSION_KEY)
        self.assertGreater(new_version, initial_version)


class StaleDataHandlingTest(TestCase):
    def setUp(self):
        cache.clear()
        
        self.zone = Zone.objects.create(
            code='zone_1',
            name='Zone 1',
            is_active=True
        )
        
        Tariff.objects.create(
            zone=self.zone,
            base_rate=Decimal('1500.00'),
            per_kg_rate=Decimal('150.00'),
            min_weight=Decimal('0.00'),
            effective_date=timezone.now(),
            is_active=True
        )
    
    def tearDown(self):
        cache.clear()
    
    def test_fallback_to_database_on_empty_cache(self):
        cache.clear()
        result = PriceCalculator.get_all_tariffs()
        self.assertIsNotNone(result)
        self.assertIn('zones', result)
        self.assertEqual(result['cache_source'], 'database')
    
    def test_recache_after_invalidation(self):
        result1 = PriceCalculator.get_all_tariffs()
        invalidate_tariff_cache()
        result2 = PriceCalculator.get_all_tariffs()
        self.assertIsNotNone(result2)
        self.assertIn('zones', result2)
