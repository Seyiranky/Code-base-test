from django.contrib import admin
from .models import DomesticShipment, ShipmentTracking


class ShipmentTrackingInline(admin.TabularInline):
    model = ShipmentTracking
    extra = 0
    readonly_fields = ['timestamp']
    fields = ['status', 'location', 'notes', 'recorded_by', 'was_offline', 'timestamp']


@admin.register(DomesticShipment)
class DomesticShipmentAdmin(admin.ModelAdmin):
    list_display = [
        'tracking_number', 'sender', 'recipient', 'origin', 'destination',
        'transport_mode', 'status', 'is_paid', 'created_at'
    ]
    list_filter = ['status', 'transport_mode', 'is_paid', 'is_perishable', 'created_at']
    search_fields = ['tracking_number', 'sender__username', 'recipient__username', 'recipient_phone']
    readonly_fields = ['tracking_number', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Tracking', {
            'fields': ('tracking_number', 'status')
        }),
        ('Parties', {
            'fields': ('sender', 'recipient', 'recipient_phone', 'recipient_alternate_phone')
        }),
        ('Route', {
            'fields': ('origin', 'destination', 'transport_mode')
        }),
        ('Package Details', {
            'fields': ('package_description', 'package_weight', 'declared_value', 'is_perishable')
        }),
        ('Payment', {
            'fields': ('shipping_cost', 'is_paid')
        }),
        ('Delivery Details', {
            'fields': ('requires_agent_assistance', 'estimated_delivery_date', 'actual_delivery_date')
        }),
        ('Notes', {
            'fields': ('special_instructions', 'internal_notes'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [ShipmentTrackingInline]


@admin.register(ShipmentTracking)
class ShipmentTrackingAdmin(admin.ModelAdmin):
    list_display = ['shipment', 'status', 'location', 'recorded_by', 'was_offline', 'timestamp']
    list_filter = ['status', 'was_offline', 'timestamp']
    search_fields = ['shipment__tracking_number']
    readonly_fields = ['timestamp']
