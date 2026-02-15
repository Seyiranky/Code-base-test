from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_user, name='identity-register'),
    path('verify-otp/', views.verify_otp, name='verify-otp'),
    path('otp/resend/', views.resend_otp, name='resend-otp'),
    path('kyc/nid/', views.submit_nid, name='submit-nid'),
    path('biometric/', views.biometric_verification, name='biometric-verification'),
    path('status/', views.identity_status, name='identity-status'),
    path('recover/initiate/', views.initiate_recovery, name='initiate-recovery'),
    path('recover/confirm/', views.confirm_recovery, name='confirm-recovery'),
]
