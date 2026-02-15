from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from core.models import User, Location

class DomesticShipment(models.Model):
    TRANSPORT_OPTS = (('MOTO', 'Motorcycle'), ('BUS', 'Bus'))
    STATUS_OPTS = (('PENDING', 'Pending Pickup'), ('PICKED_UP', 'Picked Up'), ('IN_TRANSIT', 'In Transit'), ('ARRIVED', 'Arrived at Destination'), ('DELIVERED', 'Delivered'), ('CANCELLED', 'Cancelled'), ('RETURNED', 'Returned'))
    tracking_number = models.CharField(max_length=20, unique=True, editable=False)
    sender = models.ForeignKey(User, on_delete=models.PROTECT, related_name='sent_domestic_shipments')
    recipient = models.ForeignKey(User, on_delete=models.PROTECT, related_name='received_domestic_shipments')
    origin = models.ForeignKey(Location, on_delete=models.PROTECT, related_name='domestic_shipments_from')
    destination = models.ForeignKey(Location, on_delete=models.PROTECT, related_name='domestic_shipments_to')
    transport_mode = models.CharField(max_length=10, choices=TRANSPORT_OPTS, default='MOTO')
    status = models.CharField(max_length=20, choices=STATUS_OPTS, default='PENDING')
    package_description = models.TextField(help_text="Description of goods being shipped")
    package_weight = models.DecimalField(max_digits=6, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))], help_text="Weight in kilograms")
    declared_value = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))], help_text="Declared value in RWF")
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))], help_text="Shipping cost in RWF")
    is_paid = models.BooleanField(default=False)
    requires_agent_assistance = models.BooleanField(default=False, help_text="Requires local agent for last-mile delivery")
    is_perishable = models.BooleanField(default=False, help_text="Perishable goods (e.g., farm produce)")
    recipient_phone = models.CharField(max_length=15)
    recipient_alternate_phone = models.CharField(max_length=15, blank=True)
    special_instructions = models.TextField(blank=True)
    internal_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    estimated_delivery_date = models.DateField(null=True, blank=True)
    actual_delivery_date = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['tracking_number']), models.Index(fields=['status']), models.Index(fields=['sender', 'created_at']), models.Index(fields=['recipient', 'created_at'])]
    
    def __str__(self):
        return f"{self.tracking_number} - {self.origin.name} to {self.destination.name}"
    
    def save(self, *args, **kwargs):
        if not self.tracking_number:
            from django.utils import timezone
            dt_str = timezone.now().strftime('%Y%m%d')
            last_ship = DomesticShipment.objects.filter(tracking_number__startswith=f'DOM-{dt_str}').order_by('-tracking_number').first()
            if last_ship:
                last_num = int(last_ship.tracking_number.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            self.tracking_number = f'DOM-{dt_str}-{new_num:05d}'
        super().save(*args, **kwargs)

class ShipmentTracking(models.Model):
    shipment = models.ForeignKey(DomesticShipment, on_delete=models.CASCADE, related_name='tracking_events')
    status = models.CharField(max_length=20, choices=DomesticShipment.STATUS_OPTS)
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    was_offline = models.BooleanField(default=False, help_text="Event was recorded offline and synced later")
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [models.Index(fields=['shipment', 'timestamp'])]
    
    def __str__(self):
        return f"{self.shipment.tracking_number} - {self.get_status_display()} at {self.location.name}"

class ShipmentLog(models.Model):
    LOG_OPTS = (('STATUS_UPDATE', 'Status Update'), ('SMS_SENT', 'SMS Notification Sent'), ('SMS_FAILED', 'SMS Notification Failed'), ('EMAIL_SENT', 'Email Notification Sent'), ('EMAIL_FAILED', 'Email Notification Failed'), ('BATCH_PROCESSED', 'Batch Update Processed'))
    shipment = models.ForeignKey(DomesticShipment, on_delete=models.CASCADE, related_name='async_logs')
    log_type = models.CharField(max_length=20, choices=LOG_OPTS)
    old_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(max_length=20, blank=True)
    recipient_phone = models.CharField(max_length=15, blank=True)
    recipient_email = models.EmailField(blank=True)
    notification_message = models.TextField(blank=True)
    task_id = models.CharField(max_length=100, blank=True, help_text="Celery task ID")
    is_successful = models.BooleanField(default=True)
    error_message = models.TextField(blank=True)
    retry_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['shipment', 'created_at']), models.Index(fields=['task_id']), models.Index(fields=['log_type', 'is_successful'])]
    
    def __str__(self):
        return f"{self.shipment.tracking_number} - {self.get_log_type_display()} at {self.created_at}"
