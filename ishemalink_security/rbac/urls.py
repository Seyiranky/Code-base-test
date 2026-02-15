from django.urls import path
from . import views

urlpatterns = [
    path('roles/', views.list_roles, name='list-roles'),
    path('assign/', views.assign_role, name='assign-role'),
    path('history/', views.role_history, name='role-history'),
]
