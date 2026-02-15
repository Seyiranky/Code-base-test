from rest_framework import serializers
from domestic.models import DomesticShipment, ShipmentTracking, ShipmentLog
from international.models import InternationalShipment, ShipmentLog as InternationalShipmentLog

class StatusUpdateSerializer(serializers.Serializer):
    new_status = serializers.ChoiceField(
        choices=DomesticShipment.STATUS_OPTS,
        required=True,
        help_text="New status for the shipment"
    )
    location_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text="Location ID where status changed"
    )
    notes = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text="Optional notes about the status change"
    )

class InternationalStatusUpdateSerializer(serializers.Serializer):
    new_status = serializers.ChoiceField(
        choices=InternationalShipment.STATUS_OPTS,
        required=True,
        help_text="New status for the international shipment"
    )
    location_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text="Location ID where status changed"
    )
    notes = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text="Optional notes about the status change"
    )

class BatchUpdateItemSerializer(serializers.Serializer):
    tracking_number = serializers.CharField(
        max_length=20,
        required=True,
        help_text="Shipment tracking number"
    )
    new_status = serializers.CharField(
        max_length=30,
        required=True,
        help_text="New status for the shipment"
    )
    location_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text="Location ID where status changed"
    )
    notes = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text="Optional notes"
    )

class BatchUpdateSerializer(serializers.Serializer):
    shipment_type = serializers.ChoiceField(
        choices=['domestic', 'international'],
        required=True,
        help_text="Type of shipments being updated"
    )
    updates = BatchUpdateItemSerializer(
        many=True,
        required=True,
        help_text="List of shipments to update"
    )
    def validate_updates(self, value):
        if not value:
            raise serializers.ValidationError("Updates list cannot be empty")
        if len(value) > 100:
            raise serializers.ValidationError("Cannot process more than 100 shipments at once")
        return value

class ShipmentTrackingSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source='location.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    recorded_by_name = serializers.SerializerMethodField()
    class Meta:
        model = ShipmentTracking
        fields = [
            'id',
            'status',
            'status_display',
            'location_name',
            'notes',
            'recorded_by_name',
            'was_offline',
            'timestamp'
        ]
    
    def get_recorded_by_name(self, obj):
        if obj.recorded_by:
            return f"{obj.recorded_by.first_name} {obj.recorded_by.last_name}"
        return None


class ShipmentLogSerializer(serializers.ModelSerializer):
    log_type_display = serializers.CharField(source='get_log_type_display', read_only=True)
    class Meta:
        model = ShipmentLog
        fields = [
            'id',
            'log_type',
            'log_type_display',
            'old_status',
            'new_status',
            'recipient_phone',
            'recipient_email',
            'notification_message',
            'task_id',
            'is_successful',
            'error_message',
            'retry_count',
            'created_at',
            'processed_at',
            'metadata'
        ]


class InternationalShipmentLogSerializer(serializers.ModelSerializer):
    log_type_display = serializers.CharField(source='get_log_type_display', read_only=True)
    class Meta:
        model = InternationalShipmentLog
        fields = [
            'id',
            'log_type',
            'log_type_display',
            'old_status',
            'new_status',
            'recipient_phone',
            'recipient_email',
            'notification_message',
            'task_id',
            'is_successful',
            'error_message',
            'retry_count',
            'created_at',
            'processed_at',
            'metadata'
        ]


class TrackingHistorySerializer(serializers.Serializer):
    shipment = serializers.SerializerMethodField()
    tracking_events = serializers.SerializerMethodField()
    notification_logs = serializers.SerializerMethodField()
    def get_shipment(self, obj):
        return {
            'tracking_number': obj.tracking_number,
            'current_status': obj.status,
            'status_display': obj.get_status_display(),
            'created_at': obj.created_at,
            'updated_at': obj.updated_at,
        }
    def get_tracking_events(self, obj):
        if hasattr(obj, 'tracking_events') and isinstance(obj, DomesticShipment):
            return ShipmentTrackingSerializer(
                obj.tracking_events.all(),
                many=True
            ).data
        return []
    def get_notification_logs(self, obj):
        if isinstance(obj, DomesticShipment):
            return ShipmentLogSerializer(
                obj.async_logs.all()[:20],
                many=True
            ).data
        else:
            return InternationalShipmentLogSerializer(
                obj.async_logs.all()[:20],
                many=True
            ).data

class TaskStatusSerializer(serializers.Serializer):
    message = serializers.CharField()
    task_id = serializers.CharField()
    status = serializers.CharField()
    tracking_number = serializers.CharField(required=False)
    shipment_id = serializers.IntegerField(required=False)

class ShipmentListSerializer(serializers.Serializer):
    tracking_code = serializers.CharField(source='tracking_number')
    status = serializers.CharField()
    status_display = serializers.CharField(source='get_status_display')
    shipment_type = serializers.SerializerMethodField()
    origin = serializers.SerializerMethodField()
    destination = serializers.SerializerMethodField()
    updated = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(format='%Y-%m-%d %H:%M')
    def get_shipment_type(self, obj):
        return 'domestic' if hasattr(obj, 'pickup_location') else 'international'
    def get_origin(self, obj):
        if hasattr(obj, 'pickup_location'):
            return obj.pickup_location.name if obj.pickup_location else 'N/A'
        return obj.origin_country if hasattr(obj, 'origin_country') else 'N/A'
    def get_destination(self, obj):
        if hasattr(obj, 'delivery_location'):
            return obj.delivery_location.name if obj.delivery_location else 'N/A'
        return obj.destination_country if hasattr(obj, 'destination_country') else 'N/A'
    def get_updated(self, obj):
        from django.utils.timesince import timesince
        return f"{timesince(obj.updated_at)} ago"

class ShipmentDetailSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    tracking_code = serializers.CharField(source='tracking_number')
    status = serializers.CharField()
    status_display = serializers.CharField(source='get_status_display')
    shipment_type = serializers.SerializerMethodField()
    sender_name = serializers.CharField()
    sender_phone = serializers.CharField()
    receiver_name = serializers.CharField()
    receiver_phone = serializers.CharField()
    origin = serializers.SerializerMethodField()
    destination = serializers.SerializerMethodField()
    weight_kg = serializers.DecimalField(max_digits=6, decimal_places=2)
    estimated_delivery = serializers.DateTimeField(format='%Y-%m-%d %H:%M', required=False)
    created_at = serializers.DateTimeField(format='%Y-%m-%d %H:%M')
    updated_at = serializers.DateTimeField(format='%Y-%m-%d %H:%M')
    def get_shipment_type(self, obj):
        return 'domestic' if hasattr(obj, 'pickup_location') else 'international'
    
    def get_origin(self, obj):
        if hasattr(obj, 'pickup_location'):
            return {
                'name': obj.pickup_location.name if obj.pickup_location else 'N/A',
                'type': obj.pickup_location.location_type if obj.pickup_location else 'N/A'
            }
        return {
            'country': obj.origin_country if hasattr(obj, 'origin_country') else 'N/A',
            'city': obj.origin_city if hasattr(obj, 'origin_city') else 'N/A'
        }
    
    def get_destination(self, obj):
        if hasattr(obj, 'delivery_location'):
            return {
                'name': obj.delivery_location.name if obj.delivery_location else 'N/A',
                'type': obj.delivery_location.location_type if obj.delivery_location else 'N/A'
            }
        return {
            'country': obj.destination_country if hasattr(obj, 'destination_country') else 'N/A',
            'city': obj.destination_city if hasattr(obj, 'destination_city') else 'N/A'
        }
