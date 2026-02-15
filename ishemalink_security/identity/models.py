from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta


class IdentityVerification(models.Model):
    """Track user identity verification status and KYC level."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='identity'
    )
    nid_submitted = models.BooleanField(default=False)
    nid_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    kyc_level = models.IntegerField(
        default=0,
        help_text="0=Unverified, 1=Phone only, 2=Phone+NID, 3=Full KYC"
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'identity_verifications'
        verbose_name = 'Identity Verification'
        verbose_name_plural = 'Identity Verifications'
    
    def __str__(self):
        return f"{self.user.username} - KYC Level {self.kyc_level}"


class OTPCode(models.Model):
    """Store one-time password codes for verification."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    phone = models.CharField(max_length=15)
    purpose = models.CharField(
        max_length=50,
        choices=[
            ('REGISTRATION', 'Registration'),
            ('LOGIN', 'Login'),
            ('RECOVERY', 'Account Recovery'),
            ('VERIFICATION', 'Phone Verification'),
        ]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'otp_codes'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone', 'code']),
            models.Index(fields=['user', 'is_used']),
        ]
    
    def is_valid(self) -> bool:
        """Check if OTP is still valid and unused."""
        return not self.is_used and timezone.now() < self.expires_at
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=5)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.user.username} - {self.purpose} - {self.code}"


class RecoveryRequest(models.Model):
    """Track account recovery requests."""
    STATUS_OPTS = [
        ('PENDING', 'Pending'),
        ('VERIFIED', 'Verified'),
        ('COMPLETED', 'Completed'),
        ('EXPIRED', 'Expired'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    recovery_code = models.CharField(max_length=6)
    status = models.CharField(max_length=20, choices=STATUS_OPTS, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'recovery_requests'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['recovery_code']),
        ]
    
    def is_expired(self) -> bool:
        """Check if recovery req has expired (15 minutes)."""
        expiry_time = self.created_at + timedelta(minutes=15)
        return timezone.now() > expiry_time
    
    def __str__(self):
        return f"{self.user.username} - {self.status}"