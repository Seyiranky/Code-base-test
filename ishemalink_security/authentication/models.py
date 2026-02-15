from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.signals import pre_save
from django.dispatch import receiver
import logging

log = logging.getLogger(__name__)


class User(AbstractUser):
    """Custom user model with Rwanda-specific fields."""
    USER_TYPE_CHOICES = [
        ('CUSTOMER', 'Customer'),
        ('AGENT', 'Agent'),
        ('DRIVER', 'Driver'),
        ('ADMIN', 'Admin'),
        ('GOV_OFFICIAL', 'Government Official'),
    ]
    
    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPE_CHOICES,
        default='CUSTOMER'
    )
    phone = models.CharField(
        max_length=15,
        unique=True,
        help_text="Rwanda phone number: +250 7XX XXX XXX"
    )
    national_id = models.CharField(
        max_length=200,
        blank=True,
        help_text="Encrypted Rwanda National ID (16 digits)"
    )
    is_verified = models.BooleanField(default=False)
    sector = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['phone']),
            models.Index(fields=['user_type']),
            models.Index(fields=['is_verified']),
        ]
        
    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"


class LoginAttempt(models.Model):
    """Track login attempts for security monitoring."""
    username = models.CharField(max_length=150)
    ip_address = models.GenericIPAddressField()
    success = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    user_agent = models.TextField(blank=True)
    failure_reason = models.CharField(max_length=200, blank=True)
    
    class Meta:
        db_table = 'login_attempts'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['username', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
        ]
    
    def __str__(self):
        status = "Success" if self.success else "Failed"
        return f"{self.username} - {status} - {self.timestamp}"


@receiver(pre_save, sender=User)
def encrypt_sensitive_fields(sender, instance, **kwargs):
    """Automatically encrypt national_id before saving."""
    try:
        from privacy.encryption import encryption_service
        
        if instance.national_id and not instance.national_id.startswith('gAAAAA'):
            encrypted_nid = encryption_service.encrypt(instance.national_id)
            if encrypted_nid:
                instance.national_id = encrypted_nid
    except Exception as e:
        log.error(f"Failed to encrypt national_id: {e}")