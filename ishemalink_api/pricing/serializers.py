from rest_framework import serializers
from pricing.models import Zone, Tariff, CacheStats
from decimal import Decimal

class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields = ['id', 'code', 'name', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class TariffSerializer(serializers.ModelSerializer):
    zone_code = serializers.CharField(source='zone.code', read_only=True)
    zone_name = serializers.CharField(source='zone.name', read_only=True)
    class Meta:
        model = Tariff
        fields = [
            'id', 'zone', 'zone_code', 'zone_name',
            'base_rate', 'per_kg_rate', 'min_weight', 'max_weight',
            'effective_date', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PriceCalculationRequestSerializer(serializers.Serializer):
    zone = serializers.ChoiceField(
        choices=['zone_1', 'zone_2', 'zone_3'],
        help_text="Shipping zone code"
    )
    weight = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal('0.01'),
        help_text="Package weight in kilograms"
    )
    def validate_weight(self, value):
        if value <= 0:
            raise serializers.ValidationError("Weight must be greater than 0")
        return value

class PriceCalculationResponseSerializer(serializers.Serializer):
    zone = serializers.CharField()
    zone_name = serializers.CharField()
    weight_kg = serializers.FloatField()
    base_rate = serializers.FloatField()
    per_kg_rate = serializers.FloatField()
    calculated_cost = serializers.FloatField()
    currency = serializers.CharField()
    cache_hit = serializers.BooleanField()
    tariff_id = serializers.IntegerField()
    calculation_timestamp = serializers.CharField()
    breakdown = serializers.DictField()

class CacheStatsSerializer(serializers.ModelSerializer):
    hit_rate = serializers.FloatField(read_only=True)
    class Meta:
        model = CacheStats
        fields = ['id', 'endpoint', 'cache_hits', 'cache_misses', 'hit_rate', 'last_accessed', 'created_at']
        read_only_fields = ['id', 'cache_hits', 'cache_misses', 'hit_rate', 'last_accessed', 'created_at']


class CacheClearResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    cleared_at = serializers.DateTimeField()
    new_cache_version = serializers.IntegerField()
    success = serializers.BooleanField()
