from rest_framework import serializers
from authentication.models import User
from .models import IdentityVerification, OTPCode
from .validators import check_rw_identity, check_rw_mobile, prettify_mobile, prettify_identity


class RegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration with validation."""
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={'input_type': 'password'}
    )
    confirm_password = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'phone', 'password',
            'confirm_password', 'user_type', 'sector', 'district'
        ]
    
    def validate_phone(self, value):
        """Validate Rwanda phone number format."""
        is_valid, message = check_rw_mobile(value)
        if not is_valid:
            raise serializers.ValidationError(message)
        return value
    
    def validate(self, data):
        """Validate password match."""
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError({
                'confirm_password': 'Passwords do not match'
            })
        return data
    
    def create(self, validated_data):
        """Create user and associated identity verification record."""
        validated_data.pop('confirm_password')
        user = User.objects.create_user(**validated_data)
        IdentityVerification.objects.create(user=user)
        return user


class OTPVerificationSerializer(serializers.Serializer):
    """Serializer for OTP code verification."""
    code = serializers.CharField(max_length=6, min_length=6)
    
    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError('OTP code must contain only digits')
        return value


class NIDSubmissionSerializer(serializers.Serializer):
    """Serializer for National ID submission."""
    national_id = serializers.CharField(max_length=20)
    
    def validate_national_id(self, value):
        """Validate Rwanda NID format."""
        is_valid, message = check_rw_identity(value)
        if not is_valid:
            raise serializers.ValidationError(message)
        return value


class IdentityStatusSerializer(serializers.ModelSerializer):
    """Serializer for identity verification status."""
    username = serializers.CharField(source='user.username', read_only=True)
    phone = serializers.SerializerMethodField()
    
    class Meta:
        model = IdentityVerification
        fields = [
            'username', 'phone', 'nid_submitted', 'nid_verified',
            'phone_verified', 'kyc_level', 'verified_at'
        ]
        read_only_fields = fields
    
    def get_phone(self, obj):
        """Format phone number for display."""
        return prettify_mobile(obj.user.phone)


class RecoveryInitiateSerializer(serializers.Serializer):
    """Serializer for initiating account recovery."""
    username = serializers.CharField()
    phone = serializers.CharField()
    
    def validate_phone(self, value):
        """Validate Rwanda phone number format."""
        is_valid, message = check_rw_mobile(value)
        if not is_valid:
            raise serializers.ValidationError(message)
        return value
