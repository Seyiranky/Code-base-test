import logging
from .models import AuditLog

log = logging.getLogger(__name__)


class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, req):
        response = self.get_response(req)
        
        if req.user.is_authenticated:
            try:
                action = self.get_action_type(req.method)
                
                AuditLog.objects.create(
                    user=req.user,
                    action=action,
                    endpoint=req.path,
                    method=req.method,
                    ip_address=self.get_client_ip(req),
                    user_agent=req.META.get('HTTP_USER_AGENT', ''),
                    response_code=response.status_code
                )
            except Exception as e:
                log.error(f'Audit logging failed: {e}')
        
        return response
    
    def get_action_type(self, method: str) -> str:
        action_map = {
            'GET': 'VIEW',
            'POST': 'CREATE',
            'PUT': 'UPDATE',
            'PATCH': 'UPDATE',
            'DELETE': 'DELETE',
        }
        return action_map.get(method, 'OTHER')
    
    def get_client_ip(self, req):
        x_forwarded_for = req.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
        return req.META.get('REMOTE_ADDR', '0.0.0.0')