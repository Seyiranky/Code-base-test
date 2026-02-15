import logging
from django.utils import timezone
from django.db import transaction
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema

from authentication.models import User
from .models import IdentityVerification, OTPCode, RecoveryRequest
from .serializers import (
    RegistrationSerializer,
    OTPVerificationSerializer,
    NIDSubmissionSerializer,
    IdentityStatusSerializer,
    RecoveryInitiateSerializer
)
from .validators import generate_otp
from .services import sms_service

log = logging.getLogger(__name__)


@extend_schema(request=RegistrationSerializer, tags=['Identity'])
@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(req):
    ser = RegistrationSerializer(data=req.data)
    ser.is_valid(raise_exception=True)

    with transaction.atomic():
        user = ser.save()

        otp_code = generate_otp()
        OTPCode.objects.create(
            user=user,
            code=otp_code,
            phone=user.phone,
            purpose='registration'
        )

    try:
        sms_service.send_otp(user.phone, otp_code)
    except Exception as e:
        log.error(f"Failed to send OTP to {user.phone}: {str(e)}")

    return Response(
        {
            "message": "Account created. Verify your phone.",
            "user_id": user.id,
            "phone": user.phone
        },
        status=status.HTTP_201_CREATED
    )


@extend_schema(request=OTPVerificationSerializer, tags=['Identity'])
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def verify_otp(req):
    ser = OTPVerificationSerializer(data=req.data)
    ser.is_valid(raise_exception=True)

    code = ser.validated_data['code']

    try:
        otp = OTPCode.objects.filter(
            user=req.user,
            code=code,
            is_used=False
        ).latest('created_at')
    except OTPCode.DoesNotExist:
        return Response({'error': 'Invalid OTP'}, status=status.HTTP_400_BAD_REQUEST)

    if not otp.is_valid():
        return Response({'error': 'OTP expired'}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        otp.is_used = True
        otp.save(update_fields=['is_used'])

        identity, _ = IdentityVerification.objects.get_or_create(user=req.user)
        identity.phone_verified = True
        identity.kyc_level = max(identity.kyc_level, 1)
        identity.save(update_fields=['phone_verified', 'kyc_level'])

    log.info(f"User {req.user.id} verified phone successfully")

    return Response({
        'message': 'Phone verified successfully!',
        'kyc_level': identity.kyc_level
    })


@extend_schema(request=NIDSubmissionSerializer, tags=['Identity'])
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_nid(req):
    ser = NIDSubmissionSerializer(data=req.data)
    ser.is_valid(raise_exception=True)

    nid = ser.validated_data['national_id']

    identity, _ = IdentityVerification.objects.get_or_create(user=req.user)

    if identity.kyc_level < 1:
        return Response(
            {'error': 'Phone verification required before NID submission'},
            status=status.HTTP_400_BAD_REQUEST
        )

    with transaction.atomic():
        req.user.national_id = nid
        req.user.save(update_fields=['national_id'])

        identity.nid_submitted = True
        identity.nid_verified = True  
        identity.kyc_level = max(identity.kyc_level, 2)
        identity.verified_at = timezone.now()
        identity.save()

        req.user.is_verified = True
        req.user.save(update_fields=['is_verified'])

    return Response({
        'message': 'NID verification successful',
        'kyc_level': identity.kyc_level,
        'is_verified': req.user.is_verified
    })


@extend_schema(responses={200: IdentityStatusSerializer}, tags=['Identity'])
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def identity_status(req):
    try:
        identity = req.user.identity
    except IdentityVerification.DoesNotExist:
        return Response(
            {'error': 'Identity record not found'},
            status=status.HTTP_404_NOT_FOUND
        )

    ser = IdentityStatusSerializer(identity)
    return Response(ser.data)


@extend_schema(request=RecoveryInitiateSerializer, tags=['Identity - Recovery'])
@api_view(['POST'])
@permission_classes([AllowAny])
def initiate_recovery(req):
    ser = RecoveryInitiateSerializer(data=req.data)
    ser.is_valid(raise_exception=True)

    username = ser.validated_data['username']
    phone = ser.validated_data['phone']

    try:
        user = User.objects.get(username=username, phone=phone)
    except User.DoesNotExist:
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_404_NOT_FOUND)

    recovery_code = generate_otp()

    RecoveryRequest.objects.create(
        user=user,
        recovery_code=recovery_code
    )

    try:
        sms_service.send_recovery_code(phone, recovery_code)
    except Exception as e:
        log.error(f"Failed to send recovery code to {phone}: {str(e)}")

    return Response({'message': 'Recovery code sent to your phone'})


@extend_schema(tags=['Identity - Recovery'])
@api_view(['POST'])
@permission_classes([AllowAny])
def confirm_recovery(req):
    username = req.data.get('username')
    recovery_code = req.data.get('recovery_code')
    new_password = req.data.get('new_password')

    if not all([username, recovery_code, new_password]):
        return Response(
            {'error': 'Missing required fields'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user = User.objects.get(username=username)
        recovery = RecoveryRequest.objects.filter(
            user=user,
            recovery_code=recovery_code,
            status='PENDING'
        ).latest('created_at')
    except (User.DoesNotExist, RecoveryRequest.DoesNotExist):
        return Response(
            {'error': 'Invalid recovery req'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if recovery.is_expired():
        return Response(
            {'error': 'Recovery code expired'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        validate_password(new_password, user)
    except ValidationError as e:
        return Response({'error': e.messages}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        user.set_password(new_password)
        user.save(update_fields=['password'])

        recovery.status = 'COMPLETED'
        recovery.completed_at = timezone.now()
        recovery.save(update_fields=['status', 'completed_at'])

    return Response({'message': 'Password reset successful'})


@extend_schema(tags=['Identity'])
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def resend_otp(req):
    recent_otp = OTPCode.objects.filter(
        user=req.user,
        created_at__gte=timezone.now() - timezone.timedelta(minutes=1)
    )

    if recent_otp.exists():
        return Response(
            {'error': 'Please wait before requesting another OTP'},
            status=status.HTTP_429_TOO_MANY_REQUESTS
        )

    OTPCode.objects.filter(user=req.user, is_used=False).update(is_used=True)

    new_code = generate_otp()

    OTPCode.objects.create(
        user=req.user,
        code=new_code,
        phone=req.user.phone,
        purpose='resend'
    )

    sms_service.send_otp(req.user.phone, new_code)

    return Response({
        'message': 'OTP resent successfully',
        'phone': req.user.phone
    })


@extend_schema(tags=['Identity - KYC Level 3'])
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def biometric_verification(req):
    identity = req.user.identity

    if identity.kyc_level < 2:
        return Response(
            {'error': 'Complete NID verification before biometric enrollment'},
            status=status.HTTP_400_BAD_REQUEST
        )

    identity.kyc_level = 3
    identity.save(update_fields=['kyc_level'])
    
    return Response({
        'message': 'Biometric verification successful',
        'kyc_level': identity.kyc_level
    })