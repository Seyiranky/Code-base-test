from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Location


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'phone_number', 'user_type', 'is_verified', 'ussd_enabled']
    list_filter = ['user_type', 'is_verified', 'ussd_enabled', 'preferred_language']
    search_fields = ['username', 'email', 'phone_number', 'national_id']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('IshemaLink Info', {
            'fields': ('user_type', 'phone_number', 'national_id', 'location', 'ussd_enabled', 'preferred_language', 'is_verified')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('IshemaLink Info', {
            'fields': ('user_type', 'phone_number', 'national_id', 'location', 'ussd_enabled', 'preferred_language')
        }),
    )


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ['name', 'location_type', 'parent', 'has_agent', 'network_reliability', 'is_active']
    list_filter = ['location_type', 'network_reliability', 'has_agent', 'is_active']
    search_fields = ['name']
    raw_id_fields = ['parent']
    list_editable = ['has_agent', 'is_active']
    
    fieldsets = (
        ('Location Information', {
            'fields': ('name', 'location_type', 'parent')
        }),
        ('Geographic Data', {
            'fields': ('latitude', 'longitude')
        }),
        ('Operational Status', {
            'fields': ('network_reliability', 'has_agent', 'is_active')
        }),
    )
