from django.urls import path
from core.async_views import (
    batch_update_shipments, 
    get_task_status,
    async_update_shipment_status,
    async_get_tracking_history,
    async_batch_update
)
from core.manifest_views import (
    list_all_shipments,
    list_domestic_shipments,
    list_international_shipments,
    get_shipment_detail
)
urlpatterns = [
    path('shipments/batch-update/', batch_update_shipments, name='batch-update-shipments'),
    path('tasks/<str:task_id>/status/', get_task_status, name='task-status'),
    path('shipments/<str:tracking_number>/async-update/', async_update_shipment_status, name='async-update-status'),
    path('shipments/<str:tracking_number>/async-tracking/', async_get_tracking_history, name='async-tracking-history'),
    path('shipments/async-batch-update/', async_batch_update, name='async-batch-update'),
    path('shipments/', list_all_shipments, name='list-all-shipments'),
    path('shipments/<str:tracking_number>/', get_shipment_detail, name='shipment-detail'),
    path('domestic/shipments/', list_domestic_shipments, name='list-domestic-shipments'),
    path('international/shipments/', list_international_shipments, name='list-international-shipments'),
]
