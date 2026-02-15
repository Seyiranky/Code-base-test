from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from rest_framework.decorators import api_view
from rest_framework.response import Response
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView


@api_view(['GET'])
def security_root(req):
    return Response({
        'version': '2.0.0',
        'name': 'IshemaLink Security API',
        'description': 'Enterprise-grade security, authentication, and compliance',
        'endpoints': {
            'authentication': '/api/auth/',
            'identity': '/api/identity/',
            'privacy': '/api/privacy/',
            'rbac': '/api/rbac/',
            'government': '/api/gov/',
            'compliance': '/api/compliance/',
        }
    })


urlpatterns = [
    path('', lambda req: redirect('/api/docs/')),
    path('admin/', admin.site.urls),
    
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    
    path('api/', security_root, name='api-root'),
    
    path('api/auth/', include('authentication.urls')),
    path('api/identity/', include('identity.urls')),
    path('api/privacy/', include('privacy.urls')),
    path('api/rbac/', include('rbac.urls')),
    path('api/compliance/', include('audit.urls')),
]
