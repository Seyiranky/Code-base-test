from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from core.validators import verify_mobile_detailed, verify_identity_detailed, prettify_mobile, prettify_identity

User = get_user_model()

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password], style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'password_confirm', 'phone_number', 'national_id', 'user_type', 'first_name', 'last_name', 'location', 'preferred_language']
        read_only_fields = ['id']
        extra_kwargs = {'email': {'required': True}, 'first_name': {'required': True}, 'last_name': {'required': True}}
    
    def validate_phone_number(self, val):
        ok, msg = verify_mobile_detailed(val)
        if not ok:
            raise serializers.ValidationError(msg)
        return val
    
    def validate_national_id(self, val):
        if val:
            ok, msg = verify_identity_detailed(val)
            if not ok:
                raise serializers.ValidationError(msg)
        return val
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        pwd = validated_data.pop('password')
        usr = User.objects.create_user(password=pwd, **validated_data)
        return usr
    
    def to_representation(self, inst):
        data = super().to_representation(inst)
        data['phone'] = prettify_mobile(inst.phone_number)
        data['role'] = inst.get_user_type_display()
        if inst.national_id:
            data['national_id'] = prettify_identity(inst.national_id)
        return data

class AgentOnboardingSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password], style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'password_confirm', 'phone_number', 'national_id', 'first_name', 'last_name', 'assigned_sector', 'location', 'preferred_language']
        read_only_fields = ['id']
        extra_kwargs = {'email': {'required': True}, 'first_name': {'required': True}, 'last_name': {'required': True}, 'national_id': {'required': True}, 'assigned_sector': {'required': True}}
    
    def validate_phone_number(self, val):
        ok, msg = verify_mobile_detailed(val)
        if not ok:
            raise serializers.ValidationError(msg)
        return val
    
    def validate_national_id(self, val):
        if not val:
            raise serializers.ValidationError("National ID is required for agent registration.")
        ok, msg = verify_identity_detailed(val)
        if not ok:
            raise serializers.ValidationError(msg)
        return val
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        pwd = validated_data.pop('password')
        validated_data['user_type'] = 'AGENT'
        usr = User.objects.create_user(password=pwd, **validated_data)
        return usr
    
    def to_representation(self, inst):
        return {
            'id': inst.id,
            'phone': prettify_mobile(inst.phone_number),
            'role': 'AGENT',
            'assigned_sector': inst.assigned_sector,
            'national_id': prettify_identity(inst.national_id) if inst.national_id else None,
            'full_name': inst.get_full_name(),
            'email': inst.email
        }

class NIDVerificationSerializer(serializers.Serializer):
    nid = serializers.CharField(max_length=20, required=True, help_text="Rwanda National ID to verify")
    
    def validate_nid(self, val):
        ok, msg = verify_identity_detailed(val)
        if not ok:
            raise serializers.ValidationError(msg)
        return val

class UserProfileSerializer(serializers.ModelSerializer):
    phone = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    formatted_nid = serializers.SerializerMethodField()
    location_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'phone', 'phone_number', 'national_id', 'formatted_nid', 'user_type', 'role', 'assigned_sector', 'location', 'location_name', 'preferred_language', 'ussd_enabled', 'is_verified', 'created_at']
        read_only_fields = fields
    
    def get_phone(self, obj):
        return prettify_mobile(obj.phone_number)
    
    def get_role(self, obj):
        return obj.get_user_type_display()
    
    def get_formatted_nid(self, obj):
        if obj.national_id:
            return prettify_identity(obj.national_id)
        return None
    
    def get_location_name(self, obj):
        if obj.location:
            return obj.location.get_full_path()
        return None
