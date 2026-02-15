from django.urls import path
from . import views

urlpatterns = [
    path('my-data/', views.export_my_data, name='export-my-data'),
    path('anonymize/', views.anonymize_account, name='anonymize-account'),
    path('consent-history/', views.consent_history, name='consent-history'),
    path('consent/', views.record_consent, name='record-consent'),
]
