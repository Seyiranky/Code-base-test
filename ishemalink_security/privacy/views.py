from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse
from django.utils import timezone
from authentication.models import User, LoginAttempt
from identity.models import IdentityVerification, OTPCode, RecoveryRequest
from .models import ConsentRecord
from audit.models import AuditLog
from .encryption import encryption_service
import logging

log = logging.getLogger(__name__)


@extend_schema(
    tags=['Privacy'],
    responses={
        200: OpenApiResponse(description='User data exported successfully'),
        500: OpenApiResponse(description='Export failed'),
    }
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_my_data(req):
    user = req.user
    
    try:
        decrypted_nid = user.national_id
        if user.national_id and user.national_id.startswith('gAAAAA'):
            decrypted_nid = encryption_service.decrypt(user.national_id)
        
        personal_info = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'phone': user.phone,
            'national_id': decrypted_nid,
            'user_type': user.user_type,
            'sector': user.sector,
            'district': user.district,
            'is_verified': user.is_verified,
            'date_joined': user.date_joined.isoformat() if user.date_joined else None,
            'last_login': user.last_login.isoformat() if user.last_login else None,
        }
        
        identity_data = None
        try:
            identity = user.identity
            identity_data = {
                'kyc_level': identity.kyc_level,
                'phone_verified': identity.phone_verified,
                'nid_submitted': identity.nid_submitted,
                'nid_verified': identity.nid_verified,
                'verified_at': identity.verified_at.isoformat() if identity.verified_at else None,
            }
        except IdentityVerification.DoesNotExist:
            identity_data = {'message': 'No identity verification record found'}
        
        otp_codes = [
            {
                'code': otp.code,
                'phone': otp.phone,
                'purpose': otp.purpose,
                'created_at': otp.created_at.isoformat(),
                'expires_at': otp.expires_at.isoformat(),
                'is_used': otp.is_used,
            }
            for otp in OTPCode.objects.filter(user=user).order_by('-created_at')[:10]
        ]
        
        recovery_requests = [
            {
                'status': req.status,
                'created_at': req.created_at.isoformat(),
                'completed_at': req.completed_at.isoformat() if req.completed_at else None,
            }
            for req in RecoveryRequest.objects.filter(user=user).order_by('-created_at')[:10]
        ]
        
        consents = [
            {
                'terms_version': consent.terms_version,
                'agreed_at': consent.agreed_at.isoformat(),
                'ip_address': consent.ip_address,
            }
            for consent in ConsentRecord.objects.filter(user=user).order_by('-agreed_at')
        ]
        
        login_attempts = [
            {
                'ip_address': attempt.ip_address,
                'user_agent': attempt.user_agent[:100],
                'success': attempt.success,
                'timestamp': attempt.timestamp.isoformat(),
            }
            for attempt in LoginAttempt.objects.filter(username=user.username).order_by('-timestamp')[:50]
        ]
        
        audit_logs = [
            {
                'action': log.action,
                'endpoint': log.endpoint,
                'method': log.method,
                'ip_address': log.ip_address,
                'timestamp': log.timestamp.isoformat(),
                'response_code': log.response_code,
            }
            for log in AuditLog.objects.filter(user=user).order_by('-timestamp')[:100]
        ]
        
        export_data = {
            'export_metadata': {
                'export_date': timezone.now().isoformat(),
                'user_id': user.id,
                'data_format': 'JSON',
                'compliance': 'Rwanda Data Protection Law (Law N° 058/2021)',
            },
            'personal_information': personal_info,
            'identity_verification': identity_data,
            'otp_codes': otp_codes,
            'recovery_requests': recovery_requests,
            'consent_records': consents,
            'login_attempts': login_attempts,
            'audit_logs': audit_logs,
        }
        
        log.info(f"Data export generated for user {user.username}")
        return Response(export_data, status=status.HTTP_200_OK)
    
    except Exception as e:
        log.error(f"Data export failed for user {user.username}: {e}")
        return Response(
            {'error': 'Data export failed', 'detail': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@extend_schema(
    tags=['Privacy'],
    responses={
        200: OpenApiResponse(description='Account anonymized successfully'),
        500: OpenApiResponse(description='Anonymization failed'),
    }
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def anonymize_account(req):
    user = req.user
    
    try:
        anonymous_id = f"redacted_{user.id}_{timezone.now().strftime('%Y%m%d')}"
        
        user.first_name = "Redacted"
        user.last_name = "User"
        user.email = f"{anonymous_id}@anonymized.local"
        user.phone = f"+250700000{user.id:03d}"
        user.national_id = ""
        user.sector = ""
        user.district = ""
        user.is_active = False
        user.save()
        
        log.info(f"Account anonymized: {user.username} (ID: {user.id})")
        
        AuditLog.objects.create(
            user=user,
            action='DELETE',
            endpoint='/api/privacy/anonymize/',
            method='POST',
            ip_address=req.META.get('REMOTE_ADDR', '0.0.0.0'),
            user_agent=req.META.get('HTTP_USER_AGENT', '')[:255],
            response_code=200,
        )
        
        return Response({
            'message': 'Account anonymized successfully',
            'username': user.username,
            'status': 'Account deactivated and personal data removed',
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        log.error(f"Anonymization failed for user {user.username}: {e}")
        return Response(
            {'error': 'Anonymization failed', 'detail': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@extend_schema(
    tags=['Privacy'],
    responses={
        200: OpenApiResponse(description='Consent history retrieved'),
    }
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def consent_history(req):
    user = req.user
    consents = ConsentRecord.objects.filter(user=user).order_by('-agreed_at')
    
    consent_data = [
        {
            'id': consent.id,
            'terms_version': consent.terms_version,
            'agreed_at': consent.agreed_at.isoformat(),
            'ip_address': consent.ip_address,
        }
        for consent in consents
    ]
    
    return Response({
        'count': len(consent_data),
        'consents': consent_data,
    }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Privacy'],
    responses={
        201: OpenApiResponse(description='Consent recorded'),
    }
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def record_consent(req):
    user = req.user
    terms_version = req.data.get('terms_version', '1.0')
    
    ip_address = req.META.get('HTTP_X_FORWARDED_FOR')
    if ip_address:
        ip_address = ip_address.split(',')[0]
    else:
        ip_address = req.META.get('REMOTE_ADDR', '0.0.0.0')
    
    consent = ConsentRecord.objects.create(
        user=user,
        terms_version=terms_version,
        ip_address=ip_address,
    )
    
    log.info(f"Consent recorded: {user.username} agreed to terms v{terms_version}")
    
    return Response({
        'message': 'Consent recorded successfully',
        'consent_id': consent.id,
        'terms_version': consent.terms_version,
        'agreed_at': consent.agreed_at.isoformat(),
    }, status=status.HTTP_201_CREATED)