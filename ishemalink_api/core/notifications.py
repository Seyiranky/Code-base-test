import time
import random
import logging
from typing import Dict, Tuple
from django.conf import settings
log = logging.getLogger(__name__)


class NotificationService:
    def __init__(self):
        self.config = settings.NOTIFICATION_SERVICE
        self.sms_gateway_url = self.config['SMS_GATEWAY_URL']
        self.sms_api_key = self.config['SMS_API_KEY']
        self.email_from = self.config['EMAIL_FROM']
        self.retry_attempts = self.config['RETRY_ATTEMPTS']
        self.retry_delay = self.config['RETRY_DELAY']
    
    def send_sms(self, phone_number: str, message: str, retry_count: int = 0) -> Tuple[bool, str]:
        log.info(f"Attempting to send SMS to {phone_number} (Retry: {retry_count})")
        delay = random.uniform(0.5, 2.0)
        time.sleep(delay)
        if random.random() < 0.1 and retry_count < self.retry_attempts:
            error_msg = f"SMS gateway timeout after {delay:.2f}s"
            log.warning(f"SMS failed: {error_msg}")
            return False, error_msg
        mock_response = {
            'status': 'success',
            'message_id': f'MSG_{random.randint(100000, 999999)}',
            'phone': phone_number,
            'delivery_time': delay,
            'cost': 50
        }
        log.info(f"SMS sent successfully to {phone_number}: {mock_response['message_id']}")
        return True, f"SMS delivered (ID: {mock_response['message_id']})"
    
    def send_email(self, email: str, subject: str, body: str, retry_count: int = 0) -> Tuple[bool, str]:
        log.info(f"Attempting to send Email to {email} (Retry: {retry_count})")
        delay = random.uniform(0.3, 1.5)
        time.sleep(delay)
        if random.random() < 0.05 and retry_count < self.retry_attempts:
            error_msg = f"Email service unavailable after {delay:.2f}s"
            log.warning(f"Email failed: {error_msg}")
            return False, error_msg
        mock_response = {
            'status': 'sent',
            'email_id': f'EMAIL_{random.randint(100000, 999999)}',
            'recipient': email,
            'delivery_time': delay,
            'from': self.email_from
        }
        log.info(f"Email sent successfully to {email}: {mock_response['email_id']}")
        return True, f"Email delivered (ID: {mock_response['email_id']})"
    
    def send_shipment_notification(
        self, 
        shipment_type: str,
        tracking_number: str, 
        recipient_phone: str,
        recipient_email: str,
        status: str,
        location: str = None
    ) -> Dict[str, any]:
        results = {
            'tracking_number': tracking_number,
            'sms': {'sent': False, 'message': ''},
            'email': {'sent': False, 'message': ''}
        }
        sms_message = self._format_sms_message(tracking_number, status, location)
        email_subject = f"IshemaLink Update: {tracking_number}"
        email_body = self._format_email_body(tracking_number, status, location, shipment_type)
        try:
            sms_success, sms_msg = self.send_sms(recipient_phone, sms_message)
            results['sms']['sent'] = sms_success
            results['sms']['message'] = sms_msg
        except Exception as e:
            log.error(f"SMS exception for {tracking_number}: {str(e)}")
            results['sms']['message'] = f"Exception: {str(e)}"
        try:
            email_success, email_msg = self.send_email(recipient_email, email_subject, email_body)
            results['email']['sent'] = email_success
            results['email']['message'] = email_msg
        except Exception as e:
            log.error(f"Email exception for {tracking_number}: {str(e)}")
            results['email']['message'] = f"Exception: {str(e)}"
        return results
    
    def _format_sms_message(self, tracking_number: str, status: str, location: str = None) -> str:
        status_display = status.replace('_', ' ').title()
        base_msg = f"IshemaLink: Your package {tracking_number} is now {status_display}"
        if location:
            base_msg += f" at {location}"
        return base_msg
    def _format_email_body(
        self, 
        tracking_number: str, 
        status: str, 
        location: str, 
        shipment_type: str
    ) -> str:
        status_display = status.replace('_', ' ').title()
        location_text = f'Location: {location}\n' if location else ''
        return f"""Dear Customer,
Your {shipment_type} shipment has been updated:

Tracking Number: {tracking_number}
Status: {status_display}
{location_text}
You can track your shipment at: https://ishemalink.rw/track/{tracking_number}

Thank you for using IshemaLink!

Best regards,
IshemaLink Team"""


notification_service = NotificationService()
