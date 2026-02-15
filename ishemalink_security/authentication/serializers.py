from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, LoginAttempt
from privacy.encryption import encryption_service
import logging

log = logging.getLogger(__name__)


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model with automatic NID decryption."""
    national_id = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'phone', 'national_id',
            'user_type', 'is_verified', 'sector', 'district',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'is_verified', 'created_at', 'updated_at']
    
    def get_national_id(self, obj):
        """Decrypt national_id if encrypted."""
        if not obj.national_id:
            return None
        
        if obj.national_id.startswith('gAAAAA'):
            try:
                return encryption_service.decrypt(obj.national_id)
            except Exception as e:
                log.error(f"Failed to decrypt national_id: {e}")
                return None
        return obj.national_id


class SessionLoginSerializer(serializers.Serializer):
    """Serializer for session-based login."""
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    
    def validate(self, data):
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            raise serializers.ValidationError('Must include username and password')
        
        user = authenticate(username=username, password=password)
        
        if not user:
            raise serializers.ValidationError('Invalid credentials')
        
        if not user.is_active:
            raise serializers.ValidationError('Account disabled')
        
        data['user'] = user
        return data


class JWTLoginSerializer(serializers.Serializer):
    """Serializer for JWT token-based login."""
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for password change."""
    old_password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    new_password = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'},
        min_length=8
    )
    confirm_password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    
    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({
                'confirm_password': 'Passwords do not match'
            })
        
        if data['old_password'] == data['new_password']:
            raise serializers.ValidationError({
                'new_password': 'New password must be different from old password'
            })
        
        return data


class LoginAttemptSerializer(serializers.ModelSerializer):
    """Serializer for login attempt tracking."""
    class Meta:
        model = LoginAttempt
        fields = [
            'id', 'username', 'ip_address', 'success',
            'timestamp', 'user_agent', 'failure_reason'
        ]
        read_only_fields = fields