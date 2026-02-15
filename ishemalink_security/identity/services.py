import logging
from typing import Tuple
from django.conf import settings
from .validators import generate_otp

log = logging.getLogger(__name__)


class SMSService:
    def __init__(self):
        self.gateway_url = settings.SMS_CONFIG.get('GATEWAY_URL', '')
        self.api_key = settings.SMS_CONFIG.get('API_KEY', '')
    
    def send_otp(self, phone: str, code: str) -> Tuple[bool, str]:
        message = f"Your IshemaLink verification code is: {code}. Valid for 5 minutes."
        
        log.info(f"[MOCK SMS] Sending OTP to {phone}: {code}")
        log.info(f"[MOCK SMS] Message: {message}")
        
        return True, f"OTP sent successfully to {phone}"
    
    def send_recovery_code(self, phone: str, code: str) -> Tuple[bool, str]:
        message = f"Your account recovery code is: {code}. Use this to reset your password."
        
        log.info(f"[MOCK SMS] Sending recovery code to {phone}: {code}")
        log.info(f"[MOCK SMS] Message: {message}")
        
        return True, f"Recovery code sent to {phone}"


sms_service = SMSService()
