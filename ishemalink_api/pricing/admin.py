from django.contrib import admin
from pricing.models import Zone, Tariff, CacheStats

@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'is_active', 'created_at', 'updated_at']
    list_filter = ['is_active', 'code']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Zone Information', {
            'fields': ('code', 'name', 'description')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Tariff)
class TariffAdmin(admin.ModelAdmin):
    list_display = ['zone', 'base_rate', 'per_kg_rate', 'min_weight', 'max_weight', 'is_active', 'effective_date']
    list_filter = ['zone', 'is_active', 'effective_date']
    search_fields = ['zone__code', 'zone__name']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'effective_date'
    fieldsets = (
        ('Zone', {
            'fields': ('zone',)
        }),
        ('Pricing', {
            'fields': ('base_rate', 'per_kg_rate', 'min_weight', 'max_weight')
        }),
        ('Validity', {
            'fields': ('effective_date', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, req, obj, form, change):
        super().save_model(req, obj, form, change)
        action = "updated" if change else "created"
        self.message_user(req, f"Tariff {action}. Cache will be automatically cleared.")

@admin.register(CacheStats)
class CacheStatsAdmin(admin.ModelAdmin):
    list_display = ['endpoint', 'cache_hits', 'cache_misses', 'hit_rate_display', 'last_accessed']
    readonly_fields = ['endpoint', 'cache_hits', 'cache_misses', 'hit_rate', 'last_accessed', 'created_at']
    list_filter = ['endpoint', 'last_accessed']
    def hit_rate_display(self, obj):
        return f"{obj.hit_rate:.2f}%"
    hit_rate_display.short_description = 'Hit Rate'
    def has_add_permission(self, req):
        return False
    def has_delete_permission(self, req, obj=None):
        return True
