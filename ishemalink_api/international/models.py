from django.db import models
from django.core.validators import MinValueValidator, RegexValidator
from decimal import Decimal
from core.models import User, Location

class InternationalShipment(models.Model):
    DESTINATION_COUNTRIES = (
        ('UGANDA', 'Uganda'),
        ('KENYA', 'Kenya'),
        ('DRC', 'Democratic Republic of Congo'),
    )
    DESTINATION_CITIES = (
        ('KAMPALA', 'Kampala, Uganda'),
        ('NAIROBI', 'Nairobi, Kenya'),
        ('GOMA', 'Goma, DRC'),
    )
    
    STATUS_OPTS = (
        ('PENDING', 'Pending Documentation'),
        ('DOCUMENTS_VERIFIED', 'Documents Verified'),
        ('CUSTOMS_CLEARANCE', 'In Customs Clearance'),
        ('IN_TRANSIT', 'In Transit'),
        ('BORDER_CHECKPOINT', 'At Border Checkpoint'),
        ('ARRIVED', 'Arrived at Destination'),
        ('DELIVERED', 'Delivered'),
        ('HELD', 'Held by Customs'),
        ('CANCELLED', 'Cancelled'),
        ('RETURNED', 'Returned'),
    )
    
    tracking_number = models.CharField(max_length=20, unique=True, editable=False)
    sender = models.ForeignKey(User, on_delete=models.PROTECT, related_name='sent_international_shipments')
    recipient = models.ForeignKey(User, on_delete=models.PROTECT, related_name='received_international_shipments')
    origin = models.ForeignKey(Location, on_delete=models.PROTECT, related_name='international_shipments_from')
    destination_city = models.CharField(max_length=20, choices=DESTINATION_CITIES)
    destination_country = models.CharField(max_length=20, choices=DESTINATION_COUNTRIES)
    destination_address = models.TextField()
    status = models.CharField(max_length=30, choices=STATUS_OPTS, default='PENDING')
    cargo_description = models.TextField(help_text="Detailed description of cargo")
    cargo_weight = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Weight in kilograms"
    )
    declared_value = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Declared value in RWF"
    )
    sender_tin = models.CharField(
        max_length=20,
        validators=[RegexValidator(regex=r'^\d{9,10}$', message="TIN must be 9-10 digits")],
        help_text="Tax Identification Number"
    )
    sender_passport = models.CharField(
        max_length=20,
        help_text="Sender's passport number"
    )
    recipient_tin = models.CharField(
        max_length=20,
        blank=True,
        help_text="Recipient's TIN (if available)"
    )
    recipient_passport = models.CharField(
        max_length=20,
        help_text="Recipient's passport number"
    )
    customs_declaration_number = models.CharField(max_length=50, blank=True)
    invoice_number = models.CharField(max_length=50, blank=True)
    has_export_permit = models.BooleanField(default=False)
    has_import_permit = models.BooleanField(default=False)
    shipping_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Shipping cost in RWF"
    )
    customs_duties = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Customs duties in RWF"
    )
    is_paid = models.BooleanField(default=False)
    recipient_phone = models.CharField(max_length=15)
    recipient_email = models.EmailField()
    is_hazardous = models.BooleanField(default=False)
    requires_refrigeration = models.BooleanField(default=False)
    special_instructions = models.TextField(blank=True)
    internal_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    estimated_delivery_date = models.DateField(null=True, blank=True)
    actual_delivery_date = models.DateTimeField(null=True, blank=True)
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tracking_number']),
            models.Index(fields=['status']),
            models.Index(fields=['destination_country', 'destination_city']),
            models.Index(fields=['sender', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.tracking_number} - {self.origin.name} to {self.get_destination_city_display()}"
    
    def save(self, *args, **kwargs):
        if not self.tracking_number:
            from django.utils import timezone
            date_str = timezone.now().strftime('%Y%m%d')
            last_shipment = InternationalShipment.objects.filter(
                tracking_number__startswith=f'INTL-{date_str}'
            ).order_by('-tracking_number').first()
            if last_shipment:
                last_num = int(last_shipment.tracking_number.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            
            self.tracking_number = f'INTL-{date_str}-{new_num:05d}'
        
        super().save(*args, **kwargs)


class BorderCrossing(models.Model):
    BORDER_POSTS = (
        ('KAGITUMBA', 'Kagitumba (Rwanda-Uganda)'),
        ('GATUNA', 'Gatuna (Rwanda-Uganda)'),
        ('RUSOMO', 'Rusomo (Rwanda-Tanzania)'),
        ('RUBAVU', 'Rubavu (Rwanda-DRC)'),
    )
    CROSSING_STATUS = (
        ('PENDING', 'Pending Inspection'),
        ('IN_PROGRESS', 'Under Inspection'),
        ('CLEARED', 'Cleared'),
        ('DETAINED', 'Detained'),
    )
    
    shipment = models.ForeignKey(InternationalShipment, on_delete=models.CASCADE, related_name='border_crossings')
    border_post = models.CharField(max_length=30, choices=BORDER_POSTS)
    status = models.CharField(max_length=20, choices=CROSSING_STATUS, default='PENDING')
    
    entry_time = models.DateTimeField(null=True, blank=True)
    exit_time = models.DateTimeField(null=True, blank=True)
    
    customs_officer = models.CharField(max_length=100, blank=True)
    inspection_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.shipment.tracking_number} - {self.get_border_post_display()}"


class CustomsDocument(models.Model):
    DOCUMENT_TYPES = (
        ('EXPORT_PERMIT', 'Export Permit'),
        ('IMPORT_PERMIT', 'Import Permit'),
        ('CUSTOMS_DECLARATION', 'Customs Declaration'),
        ('INVOICE', 'Commercial Invoice'),
        ('PACKING_LIST', 'Packing List'),
        ('CERTIFICATE_OF_ORIGIN', 'Certificate of Origin'),
    )
    shipment = models.ForeignKey(InternationalShipment, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=30, choices=DOCUMENT_TYPES)
    document_number = models.CharField(max_length=50)
    issued_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)
    
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_document_type_display()} - {self.document_number}"


class ShipmentLog(models.Model):
    LOG_TYPES = (
        ('STATUS_UPDATE', 'Status Update'),
        ('SMS_SENT', 'SMS Notification Sent'),
        ('SMS_FAILED', 'SMS Notification Failed'),
        ('EMAIL_SENT', 'Email Notification Sent'),
        ('EMAIL_FAILED', 'Email Notification Failed'),
        ('BATCH_PROCESSED', 'Batch Update Processed'),
        ('CUSTOMS_ALERT', 'Customs Alert Sent'),
    )
    shipment = models.ForeignKey(
        InternationalShipment, 
        on_delete=models.CASCADE, 
        related_name='async_logs'
    )
    log_type = models.CharField(max_length=20, choices=LOG_TYPES)
    old_status = models.CharField(max_length=30, blank=True)
    new_status = models.CharField(max_length=30, blank=True)
    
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
        indexes = [
            models.Index(fields=['shipment', 'created_at']),
            models.Index(fields=['task_id']),
            models.Index(fields=['log_type', 'is_successful']),
        ]
    
    def __str__(self):
        return f"{self.shipment.tracking_number} - {self.get_log_type_display()} at {self.created_at}"
