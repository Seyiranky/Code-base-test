import logging
from celery import shared_task, group
from django.utils import timezone
from django.db import transaction
from international.models import InternationalShipment, ShipmentLog
from core.notifications import notification_service
log = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=5)
def update_shipment_status_async(self, shipment_id: int, new_status: str, location_id: int = None, notes: str = ''):
    task_id = self.req.id
    log.info(f"[Task {task_id}] Starting status update for international shipment {shipment_id}")
    try:
        shipment = InternationalShipment.objects.select_related(
            'sender', 'recipient', 'origin'
        ).get(id=shipment_id)
        old_status = shipment.status
        
        if old_status == new_status:
            log.info(f"[Task {task_id}] Status unchanged for {shipment.tracking_number}")
            return {
                'success': True,
                'message': 'Status unchanged',
                'tracking_number': shipment.tracking_number,
                'status': new_status
            }
        with transaction.atomic():
            shipment.status = new_status
            shipment.save(update_fields=['status', 'updated_at'])
            log_metadata = {'notes': notes}
            if location_id:
                from core.models import Location
                try:
                    location = Location.objects.get(id=location_id)
                    log_metadata['location'] = location.name
                except Location.DoesNotExist:
                    pass
            ShipmentLog.objects.create(
                shipment=shipment,
                log_type='STATUS_UPDATE',
                old_status=old_status,
                new_status=new_status,
                task_id=task_id,
                is_successful=True,
                metadata={'notes': notes, 'location_id': location_id}
            )
        
        log.info(f"[Task {task_id}] Status updated: {old_status} -> {new_status}")
        
        location_name = shipment.destination_city
        if location_id:
            from core.models import Location
            try:
                location_name = Location.objects.get(id=location_id).name
            except Location.DoesNotExist:
                pass
        from domestic.tasks import send_shipment_notification_async
        notification_results = send_shipment_notification_async.delay(
            shipment_id=shipment_id,
            shipment_type='international',
            tracking_number=shipment.tracking_number,
            recipient_phone=shipment.recipient_phone,
            recipient_email=shipment.recipient.email,
            status=new_status,
            location=location_name
        )
        
        return {
            'success': True,
            'tracking_number': shipment.tracking_number,
            'old_status': old_status,
            'new_status': new_status,
            'notification_task_id': notification_results.id
        }
        
    except InternationalShipment.DoesNotExist:
        error_msg = f"International shipment {shipment_id} not found"
        log.error(f"[Task {task_id}] {error_msg}")
        return {'success': False, 'error': error_msg}
        
    except Exception as e:
        error_msg = f"Error updating international shipment {shipment_id}: {str(e)}"
        log.error(f"[Task {task_id}] {error_msg}")
        
        try:
            shipment = InternationalShipment.objects.get(id=shipment_id)
            ShipmentLog.objects.create(
                shipment=shipment,
                log_type='STATUS_UPDATE',
                old_status=old_status if 'old_status' in locals() else '',
                new_status=new_status,
                task_id=task_id,
                is_successful=False,
                error_message=error_msg,
                retry_count=self.req.retries
            )
        except:
            pass
        raise self.retry(exc=e)

@shared_task
def batch_update_shipments(shipment_updates: list):
    task_id = batch_update_shipments.req.id
    log.info(f"[Task {task_id}] Starting batch update for {len(shipment_updates)} international shipments")
    task_group = group([
        update_shipment_status_async.s(
            shipment_id=update['shipment_id'],
            new_status=update['new_status'],
            location_id=update.get('location_id'),
            notes=update.get('notes', '')
        )
        for update in shipment_updates
    ])
    result = task_group.apply_async()
    return {
        'success': True,
        'batch_task_id': task_id,
        'total_shipments': len(shipment_updates),
        'status': 'processing',
        'subtask_ids': [str(r.id) for r in result.results] if hasattr(result, 'results') else []
    }
