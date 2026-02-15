from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.reverse import reverse
from django.db import connection
from django.db.utils import OperationalError
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from django.views.static import serve
from django.conf import settings
import sys
import os


@api_view(['GET'])
def api_root(req, format=None):
    return Response({
        'version': '1.0',
        'name': 'IshemaLink API',
        'description': 'Logistics platform connecting rural farmers and facilitating cross-border trade',
        'coverage': {
            'domestic': '30 Districts, 416 Sectors in Rwanda',
            'international': 'Kampala, Nairobi, Goma'
        },
        'endpoints': {
            'status': reverse('api-status', req=req, format=format),
            'admin': reverse('admin:index', req=req, format=format),
            'domestic': req.build_absolute_uri('/api/domestic/'),
            'international': req.build_absolute_uri('/api/international/'),
        }
    })


@api_view(['GET'])
def health_check(req):
    health_status = {
        'status': 'healthy',
        'api': 'operational',
        'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    }
    
    try:
        connection.ensure_connection()
        health_status['database'] = 'connected'
        health_status['db_vendor'] = connection.vendor
    except OperationalError:
        health_status['status'] = 'unhealthy'
        health_status['database'] = 'disconnected'
        return Response(health_status, status=503)
    
    return Response(health_status)


@api_view(['GET'])
def serve_static_schema(req):
    from django.http import FileResponse
    import os
    schema_path = os.path.join(settings.BASE_DIR, 'schema.yml')
    if os.path.exists(schema_path):
        return FileResponse(open(schema_path, 'rb'), content_type='application/vnd.oai.openapi')
    from rest_framework.response import Response
    return Response({'error': 'Schema file not found'}, status=404)


urlpatterns = [
    path('', lambda req: redirect('/api/docs/')),
    
    path('admin/', admin.site.urls),
    
    path('api/schema/', serve_static_schema, name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    
    path('api/', api_root, name='api-root'),
    path('api/status/', health_check, name='api-status'),
    
    path('api/auth/', include('authentication.urls')),
    
    path('api/pricing/', include('pricing.urls')),
    
    path('api/', include('core.urls')),
    
    path('api/domestic/', include('domestic.urls')),
    path('api/international/', include('international.urls')),
]
