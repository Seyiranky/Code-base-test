import logging
from celery import shared_task, group
from django.utils import timezone
from django.db import transaction
from domestic.models import DomesticShipment, ShipmentTracking, ShipmentLog
from core.notifications import notification_service

log = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=5)
def async_update_ship_status(self, ship_id: int, new_stat: str, loc_id: int = None, note: str = ''):
    tid = self.req.id
    log.info(f"[Task {tid}] Starting status update for shipment {ship_id}")
    try:
        ship = DomesticShipment.objects.select_related('sender', 'recipient', 'origin', 'destination').get(id=ship_id)
        old_stat = ship.status
        if old_stat == new_stat:
            log.info(f"[Task {tid}] Status unchanged for {ship.tracking_number}")
            return {'success': True, 'message': 'Status unchanged', 'tracking_number': ship.tracking_number, 'status': new_stat}
        with transaction.atomic():
            ship.status = new_stat
            ship.save(update_fields=['status', 'updated_at'])
            if loc_id:
                from core.models import Location
                loc = Location.objects.get(id=loc_id)
                ShipmentTracking.objects.create(shipment=ship, status=new_stat, location=loc, notes=note)
            ShipmentLog.objects.create(shipment=ship, log_type='STATUS_UPDATE', old_status=old_stat, new_status=new_stat, task_id=tid, is_successful=True, metadata={'notes': note, 'location_id': loc_id})
        log.info(f"[Task {tid}] Status updated: {old_stat} -> {new_stat}")
        loc_name = None
        if loc_id:
            from core.models import Location
            try:
                loc_name = Location.objects.get(id=loc_id).name
            except Location.DoesNotExist:
                pass
        notif_res = async_send_ship_notif.delay(shipment_id=ship_id, shipment_type='domestic', tracking_number=ship.tracking_number, recipient_phone=ship.recipient_phone, recipient_email=ship.recipient.email, status=new_stat, location=loc_name)
        return {'success': True, 'tracking_number': ship.tracking_number, 'old_status': old_stat, 'new_status': new_stat, 'notification_task_id': notif_res.id}
    except DomesticShipment.DoesNotExist:
        err = f"Shipment {ship_id} not found"
        log.error(f"[Task {tid}] {err}")
        return {'success': False, 'error': err}
    except Exception as e:
        err = f"Error updating shipment {ship_id}: {str(e)}"
        log.error(f"[Task {tid}] {err}")
        try:
            ship = DomesticShipment.objects.get(id=ship_id)
            ShipmentLog.objects.create(shipment=ship, log_type='STATUS_UPDATE', old_status=old_stat if 'old_stat' in locals() else '', new_status=new_stat, task_id=tid, is_successful=False, error_message=err, retry_count=self.req.retries)
        except:
            pass
        raise self.retry(exc=e)

@shared_task(bind=True, max_retries=3, default_retry_delay=5)
def async_send_ship_notif(self, shipment_id: int, shipment_type: str, tracking_number: str, recipient_phone: str, recipient_email: str, status: str, location: str = None):
    tid = self.req.id
    log.info(f"[Task {tid}] Sending notifications for {tracking_number}")
    try:
        res = notification_service.send_shipment_notification(shipment_type=shipment_type, tracking_number=tracking_number, recipient_phone=recipient_phone, recipient_email=recipient_email, status=status, location=location)
        if shipment_type == 'domestic':
            from domestic.models import DomesticShipment, ShipmentLog
            ShipModel = DomesticShipment
            LogModel = ShipmentLog
        else:
            from international.models import InternationalShipment, ShipmentLog as IntlLog
            ShipModel = InternationalShipment
            LogModel = IntlLog
        try:
            ship = ShipModel.objects.get(id=shipment_id)
            LogModel.objects.create(shipment=ship, log_type='SMS_SENT' if res['sms']['sent'] else 'SMS_FAILED', recipient_phone=recipient_phone, notification_message=res['sms']['message'], task_id=tid, is_successful=res['sms']['sent'], error_message='' if res['sms']['sent'] else res['sms']['message'], processed_at=timezone.now())
            LogModel.objects.create(shipment=ship, log_type='EMAIL_SENT' if res['email']['sent'] else 'EMAIL_FAILED', recipient_email=recipient_email, notification_message=res['email']['message'], task_id=tid, is_successful=res['email']['sent'], error_message='' if res['email']['sent'] else res['email']['message'], processed_at=timezone.now())
        except Exception as log_err:
            log.error(f"[Task {tid}] Error logging notification: {log_err}")
        log.info(f"[Task {tid}] Notifications sent for {tracking_number}")
        return res
    except Exception as e:
        err = f"Error sending notifications for {tracking_number}: {str(e)}"
        log.error(f"[Task {tid}] {err}")
        raise self.retry(exc=e)

@shared_task
def batch_update_shipments(ship_updates: list):
    tid = batch_update_shipments.req.id
    log.info(f"[Task {tid}] Starting batch update for {len(ship_updates)} shipments")
    tg = group([async_update_ship_status.s(shipment_id=upd['shipment_id'], new_stat=upd['new_status'], loc_id=upd.get('location_id'), note=upd.get('notes', '')) for upd in ship_updates])
    res = tg.apply_async()
    return {'success': True, 'batch_task_id': tid, 'total_shipments': len(ship_updates), 'status': 'processing', 'subtask_ids': [str(r.id) for r in res.results] if hasattr(res, 'results') else []}
