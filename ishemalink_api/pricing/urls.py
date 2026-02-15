from django.urls import path
from pricing import views
urlpatterns = [
    path('tariffs/', views.get_tariffs, name='pricing-tariffs'),
    path('calculate/', views.calculate_price, name='pricing-calculate'),
    path('zones/<str:zone_code>/', views.get_zone_info, name='pricing-zone-info'),
    path('admin/cache/clear-tariffs/', views.clear_tariff_cache, name='admin-clear-cache'),
    path('admin/cache/stats/', views.get_cache_statistics, name='admin-cache-stats'),
]
