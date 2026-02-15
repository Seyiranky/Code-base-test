from django.contrib import admin
from .models import User, LoginAttempt


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'user_type', 'is_verified', 'sector', 'is_active']
    list_filter = ['user_type', 'is_verified', 'is_active']
    search_fields = ['username', 'email', 'phone', 'national_id']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ['username', 'ip_address', 'success', 'timestamp']
    list_filter = ['success', 'timestamp']
    search_fields = ['username', 'ip_address']
    readonly_fields = ['timestamp']
