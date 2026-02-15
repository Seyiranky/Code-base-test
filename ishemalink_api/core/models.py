from django.contrib.auth.models import AbstractUser
from django.db import models
from .validators import django_validate_rwanda_phone, django_validate_rwanda_nid

class User(AbstractUser):
    ROLE_OPTS = (
        ('CUSTOMER', 'Customer'),
        ('AGENT', 'Agent'),
        ('DRIVER', 'Driver'),
        ('ADMIN', 'Administrator'),
    )
    user_type = models.CharField(max_length=20, choices=ROLE_OPTS, default='CUSTOMER', help_text="User role in the system")
    phone_number = models.CharField(max_length=15, unique=True, validators=[django_validate_rwanda_phone], help_text="Rwanda phone number: +250 7XX XXX XXX")
    national_id = models.CharField(max_length=16, blank=True, null=True, unique=True, validators=[django_validate_rwanda_nid], help_text="Rwanda National ID: 16 digits starting with 1")
    location = models.ForeignKey('Location', on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    assigned_sector = models.CharField(max_length=200, blank=True, help_text="Sector assignment for agents (e.g., 'Kicukiro/Niboye')")
    ussd_enabled = models.BooleanField(default=False, help_text="User can access system via USSD")
    preferred_language = models.CharField(max_length=10, choices=[('en', 'English'), ('rw', 'Kinyarwanda'), ('fr', 'French')], default='rw')
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['phone_number']), models.Index(fields=['user_type']), models.Index(fields=['is_verified'])]
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_user_type_display()})"

class Location(models.Model):
    LOC_TYPES = (
        ('PROVINCE', 'Province'),
        ('DISTRICT', 'District'),
        ('SECTOR', 'Sector'),
        ('CELL', 'Cell'),
        ('VILLAGE', 'Village'),
    )
    name = models.CharField(max_length=100)
    location_type = models.CharField(max_length=20, choices=LOC_TYPES)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    network_reliability = models.CharField(max_length=20, choices=[('EXCELLENT', 'Excellent'), ('GOOD', 'Good'), ('MODERATE', 'Moderate'), ('SHADOW', 'Network Shadow')], default='GOOD', help_text="Network connectivity status in this area")
    is_active = models.BooleanField(default=True)
    has_agent = models.BooleanField(default=False, help_text="Agent available in this location")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['location_type', 'name']
        unique_together = ['name', 'location_type', 'parent']
        indexes = [models.Index(fields=['location_type', 'name']), models.Index(fields=['parent'])]
    
    def __str__(self):
        if self.parent:
            return f"{self.name} ({self.get_location_type_display()}) - {self.parent.name}"
        return f"{self.name} ({self.get_location_type_display()})"
    
    def get_full_path(self):
        path = [self.name]
        curr = self.parent
        while curr:
            path.insert(0, curr.name)
            curr = curr.parent
        return ' > '.join(path)
