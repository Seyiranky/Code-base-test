from django.urls import path
from . import views
urlpatterns = [
    path('register/', views.register_user, name='auth-register'),
    path('verify-nid/', views.verify_nid, name='auth-verify-nid'),
    path('users/me/', views.get_current_user_profile, name='user-profile'),
    path('users/agents/onboard/', views.onboard_agent, name='agent-onboard'),
]
