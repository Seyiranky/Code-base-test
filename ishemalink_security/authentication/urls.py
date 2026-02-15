from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    path('login/session/', views.session_login, name='session-login'),
    path('logout/', views.session_logout, name='logout'),
    path('token/obtain/', views.jwt_obtain_token, name='token-obtain'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('token/blacklist/', views.blacklist_token, name='token-blacklist'),
    path('whoami/', views.whoami, name='whoami'),
    path('password/change/', views.change_password, name='password-change'),
]
