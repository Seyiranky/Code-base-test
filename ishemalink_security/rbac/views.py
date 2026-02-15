from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse
from django.utils import timezone
from authentication.models import User
from .models import RoleAssignment
from audit.models import AuditLog
import logging

log = logging.getLogger(__name__)


@extend_schema(
    tags=['RBAC'],
    responses={
        200: OpenApiResponse(description='List of available roles with permissions'),
    }
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_roles(req):
    roles = [
        {
            'name': 'CUSTOMER',
            'description': 'Regular customer with shipment creation rights',
            'permissions': [
                'view_own_shipments',
                'create_shipment',
                'track_shipment',
                'update_own_profile',
            ],
            'requires_verification': True,
        },
        {
            'name': 'AGENT',
            'description': 'Agent managing shipments in assigned sector',
            'permissions': [
                'view_sector_shipments',
                'update_shipment_status',
                'assign_driver',
                'view_sector_users',
            ],
            'requires_verification': True,
        },
        {
            'name': 'DRIVER',
            'description': 'Driver delivering assigned shipments',
            'permissions': [
                'view_assigned_deliveries',
                'update_location',
                'update_delivery_status',
                'capture_signature',
            ],
            'requires_verification': True,
        },
        {
            'name': 'ADMIN',
            'description': 'System administrator with full access',
            'permissions': [
                'all_permissions',
                'manage_users',
                'manage_roles',
                'view_audit_logs',
                'system_configuration',
            ],
            'requires_verification': False,
        },
        {
            'name': 'GOV_OFFICIAL',
            'description': 'Government official with read-only oversight',
            'permissions': [
                'read_only_all_data',
                'view_audit_logs',
                'generate_compliance_reports',
            ],
            'requires_verification': False,
        },
    ]
    
    current_role = None
    if req.user.user_type:
        current_role = next(
            (r for r in roles if r['name'] == req.user.user_type),
            None
        )
    
    return Response({
        'roles': roles,
        'current_user': {
            'username': req.user.username,
            'role': req.user.user_type,
            'is_verified': req.user.is_verified,
        },
        'current_role_details': current_role,
    }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['RBAC'],
    responses={
        200: OpenApiResponse(description='Role assigned successfully'),
        400: OpenApiResponse(description='Invalid role or user'),
        403: OpenApiResponse(description='Insufficient permissions'),
    }
)
@api_view(['POST'])
@permission_classes([IsAdminUser])
def assign_role(req):
    user_id = req.data.get('user_id')
    new_role = req.data.get('role')
    
    if not user_id or not new_role:
        return Response(
            {'error': 'user_id and role are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    valid_roles = ['CUSTOMER', 'AGENT', 'DRIVER', 'ADMIN', 'GOV_OFFICIAL']
    if new_role not in valid_roles:
        return Response(
            {'error': f'Invalid role. Must be one of: {", ".join(valid_roles)}'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {'error': f'User with ID {user_id} not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    old_role = user.user_type
    
    user.user_type = new_role
    
    if new_role == 'AGENT':
        sector = req.data.get('sector')
        if not sector:
            return Response(
                {'error': 'Agents must be assigned to a sector'},
                status=status.HTTP_400_BAD_REQUEST
            )
        user.sector = sector
    
    user.save()
    
    RoleAssignment.objects.create(
        user=user,
        role=new_role,
        assigned_by=req.user,
    )
    
    AuditLog.objects.create(
        user=req.user,
        action='UPDATE',
        endpoint='/api/rbac/assign/',
        method='POST',
        ip_address=req.META.get('REMOTE_ADDR', '0.0.0.0'),
        user_agent=req.META.get('HTTP_USER_AGENT', '')[:255],
        response_code=200,
    )
    
    log.info(
        f"Role changed: User {user.username} (ID: {user.id}) "
        f"from {old_role} to {new_role} by {req.user.username}"
    )
    
    return Response({
        'message': 'Role assigned successfully',
        'user_id': user.id,
        'username': user.username,
        'old_role': old_role,
        'new_role': new_role,
        'assigned_by': req.user.username,
        'assigned_at': timezone.now().isoformat(),
    }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['RBAC'],
    responses={
        200: OpenApiResponse(description='Role history retrieved'),
    }
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def role_history(req):
    user_id = req.GET.get('user_id')
    
    if user_id:
        if not req.user.is_staff and req.user.user_type != 'ADMIN':
            return Response(
                {'error': 'Admin access required to view other users role history'},
                status=status.HTTP_403_FORBIDDEN
            )
        try:
            target_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {'error': f'User with ID {user_id} not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    else:
        target_user = req.user
    
    assignments = RoleAssignment.objects.filter(user=target_user).order_by('-assigned_at')
    
    history = [
        {
            'id': assignment.id,
            'role': assignment.role,
            'assigned_by': assignment.assigned_by.username if assignment.assigned_by else 'System',
            'assigned_at': assignment.assigned_at.isoformat(),
        }
        for assignment in assignments
    ]
    
    return Response({
        'user_id': target_user.id,
        'username': target_user.username,
        'current_role': target_user.user_type,
        'role_history': history,
        'total_changes': len(history),
    }, status=status.HTTP_200_OK)