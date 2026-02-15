from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

class Zone(models.Model):
    ZONE_OPTS = [('zone_1', 'Zone 1 - Kigali'), ('zone_2', 'Zone 2 - Provinces'), ('zone_3', 'Zone 3 - EAC (International)')]
    code = models.CharField(max_length=10, unique=True, choices=ZONE_OPTS, help_text="Unique zone identifier")
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['code']
        verbose_name = "Shipping Zone"
        verbose_name_plural = "Shipping Zones"
    
    def __str__(self):
        return f"{self.code} - {self.name}"

class Tariff(models.Model):
    zone = models.ForeignKey(Zone, on_delete=models.CASCADE, related_name='tariffs')
    base_rate = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))], help_text="Base shipping fee (RWF)")
    per_kg_rate = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))], help_text="Cost per kilogram (RWF)")
    min_weight = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00'))], help_text="Minimum weight for this rate (kg)")
    max_weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal('0.00'))], help_text="Maximum weight for this rate (kg). Leave blank for unlimited")
    effective_date = models.DateTimeField(help_text="When this tariff becomes active")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['zone', 'min_weight']
        verbose_name = "Tariff Rate"
        verbose_name_plural = "Tariff Rates"
        indexes = [models.Index(fields=['zone', 'is_active']), models.Index(fields=['effective_date'])]
    
    def __str__(self):
        return f"{self.zone.code} - Base: {self.base_rate} RWF, Per KG: {self.per_kg_rate} RWF"
    
    def calculate_cost(self, wt: Decimal) -> Decimal:
        if wt < 0:
            raise ValueError("Weight cannot be negative")
        tot = self.base_rate + (wt * self.per_kg_rate)
        return tot.quantize(Decimal('0.01'))

class CacheStats(models.Model):
    endpoint = models.CharField(max_length=100)
    cache_hits = models.IntegerField(default=0)
    cache_misses = models.IntegerField(default=0)
    last_accessed = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Cache Statistics"
        verbose_name_plural = "Cache Statistics"
        indexes = [models.Index(fields=['endpoint'])]
    
    def __str__(self):
        hr = (self.cache_hits / (self.cache_hits + self.cache_misses) * 100) if (self.cache_hits + self.cache_misses) > 0 else 0
        return f"{self.endpoint} - Hit Rate: {hr:.2f}%"
    
    @property
    def hit_rate(self):
        tot = self.cache_hits + self.cache_misses
        return (self.cache_hits / tot * 100) if tot > 0 else 0
