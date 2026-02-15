from django.contrib import admin
from .models import InternationalShipment, BorderCrossing, CustomsDocument


class BorderCrossingInline(admin.TabularInline):
    model = BorderCrossing
    extra = 0
    readonly_fields = ['created_at', 'updated_at']


class CustomsDocumentInline(admin.TabularInline):
    model = CustomsDocument
    extra = 0
    readonly_fields = ['created_at']


@admin.register(InternationalShipment)
class InternationalShipmentAdmin(admin.ModelAdmin):
    list_display = [
        'tracking_number', 'sender', 'recipient', 'origin', 'destination_city',
        'status', 'is_paid', 'has_export_permit', 'has_import_permit', 'created_at'
    ]
    list_filter = [
        'status', 'destination_country', 'destination_city', 'is_paid',
        'has_export_permit', 'has_import_permit', 'is_hazardous', 'created_at'
    ]
    search_fields = [
        'tracking_number', 'sender__username', 'recipient__username',
        'sender_tin', 'customs_declaration_number'
    ]
    readonly_fields = ['tracking_number', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Tracking', {
            'fields': ('tracking_number', 'status')
        }),
        ('Parties', {
            'fields': ('sender', 'recipient', 'recipient_phone', 'recipient_email')
        }),
        ('Route', {
            'fields': ('origin', 'destination_country', 'destination_city', 'destination_address')
        }),
        ('Cargo Details', {
            'fields': (
                'cargo_description', 'cargo_weight', 'declared_value',
                'is_hazardous', 'requires_refrigeration'
            )
        }),
        ('Documentation (Required)', {
            'fields': (
                'sender_tin', 'sender_passport', 'recipient_tin', 'recipient_passport',
                'customs_declaration_number', 'invoice_number',
                'has_export_permit', 'has_import_permit'
            )
        }),
        ('Payment', {
            'fields': ('shipping_cost', 'customs_duties', 'is_paid')
        }),
        ('Delivery Details', {
            'fields': ('estimated_delivery_date', 'actual_delivery_date')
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
    
    inlines = [CustomsDocumentInline, BorderCrossingInline]


@admin.register(BorderCrossing)
class BorderCrossingAdmin(admin.ModelAdmin):
    list_display = ['shipment', 'border_post', 'status', 'entry_time', 'exit_time', 'customs_officer']
    list_filter = ['border_post', 'status', 'created_at']
    search_fields = ['shipment__tracking_number', 'customs_officer']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CustomsDocument)
class CustomsDocumentAdmin(admin.ModelAdmin):
    list_display = [
        'shipment', 'document_type', 'document_number',
        'issued_date', 'is_verified', 'verified_by'
    ]
    list_filter = ['document_type', 'is_verified', 'issued_date']
    search_fields = ['shipment__tracking_number', 'document_number']
    readonly_fields = ['created_at']
