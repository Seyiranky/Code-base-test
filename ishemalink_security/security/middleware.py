import logging

log = logging.getLogger(__name__)


class SecurityHeadersMiddleware:
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, req):
        response = self.get_response(req)
        
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        
        if not req.is_secure() and not req.META.get('HTTP_HOST', '').startswith('127.0.0.1'):
            response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        response['X-XSS-Protection'] = '1; mode=block'
        
        return response