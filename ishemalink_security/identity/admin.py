from django.contrib import admin
from .models import IdentityVerification, OTPCode, RecoveryRequest


@admin.register(IdentityVerification)
class IdentityVerificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'nid_submitted', 'nid_verified', 'phone_verified', 'kyc_level', 'verified_at']
    list_filter = ['nid_verified', 'phone_verified', 'kyc_level']
    search_fields = ['user__username', 'user__phone']
    readonly_fields = ['verified_at']
    date_hierarchy = 'verified_at'


@admin.register(OTPCode)
class OTPCodeAdmin(admin.ModelAdmin):
    list_display = ['user', 'code', 'purpose', 'created_at', 'expires_at', 'is_used']
    list_filter = ['is_used', 'purpose', 'created_at']
    search_fields = ['user__username', 'phone']
    readonly_fields = ['created_at', 'expires_at']
    date_hierarchy = 'created_at'


@admin.register(RecoveryRequest)
class RecoveryRequestAdmin(admin.ModelAdmin):
    list_display = ['user', 'recovery_code', 'status', 'created_at', 'completed_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at', 'completed_at']
    date_hierarchy = 'created_at'
