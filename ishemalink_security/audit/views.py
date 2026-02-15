from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from .models import AuditLog


@extend_schema(tags=['Compliance'])
@api_view(['GET'])
@permission_classes([IsAdminUser])
def audit_logs(req):
    logs = AuditLog.objects.all()[:100]
    
    return Response({
        'total_count': AuditLog.objects.count(),
        'logs': [
            {
                'user': log.user.username if log.user else 'Anonymous',
                'action': log.action,
                'endpoint': log.endpoint,
                'timestamp': log.timestamp,
                'ip_address': log.ip_address
            }
            for log in logs
        ]
    })
