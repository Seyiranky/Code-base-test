import time
from django.test import TestCase, TransactionTestCase
from django.contrib.auth import get_user_model
from unittest.mock import patch, MagicMock
from celery import states
from core.models import Location
from core.notifications import notification_service
from domestic.models import DomesticShipment, ShipmentLog
from domestic.tasks import (
    update_shipment_status_async,
    send_shipment_notification_async,
    batch_update_shipments
)

User = get_user_model()


class NotificationServiceTests(TestCase):
    def test_send_sms_success(self):
        success, message = notification_service.send_sms(
            phone_number='+250781234567',
            message='Test SMS'
        )
        self.assertTrue(success)
        self.assertIn('MSG_', message)
    def test_send_email_success(self):
        success, message = notification_service.send_email(
            email='test@example.com',
            subject='Test Subject',
            body='Test Body'
        )
        self.assertTrue(success)
        self.assertIn('EMAIL_', message)
    def test_send_shipment_notification(self):
        results = notification_service.send_shipment_notification(
            shipment_type='domestic',
            tracking_number='DOM-20260123-00001',
            recipient_phone='+250781234567',
            recipient_email='recipient@example.com',
            status='IN_TRANSIT',
            location='Kigali Hub'
        )
        self.assertIn('sms', results)
        self.assertIn('email', results)
        self.assertIn('tracking_number', results)
    
    def test_sms_message_formatting(self):
        msg = notification_service._format_sms_message(
            tracking_number='DOM-20260123-00001',
            status='IN_TRANSIT',
            location='Nyabugogo'
        )
        self.assertIn('DOM-20260123-00001', msg)
        self.assertIn('In Transit', msg)
        self.assertIn('Nyabugogo', msg)

class AsyncTaskTests(TransactionTestCase):
    def setUp(self):
        self.sender = User.objects.create_user(
            username='sender',
            email='sender@example.com',
            phone_number='+250781111111',
            password='testpass123'
        )
        self.recipient = User.objects.create_user(
            username='recipient',
            email='recipient@example.com',
            phone_number='+250782222222',
            password='testpass123'
        )
        self.origin = Location.objects.create(
            name='Kigali',
            location_type='DISTRICT',
            latitude=-1.9536,
            longitude=30.0606
        )
        self.destination = Location.objects.create(
            name='Musanze',
            location_type='DISTRICT',
            latitude=-1.4983,
            longitude=29.6356
        )
        self.shipment = DomesticShipment.objects.create(
            sender=self.sender,
            recipient=self.recipient,
            origin=self.origin,
            destination=self.destination,
            transport_mode='MOTO',
            status='PENDING',
            package_description='Test package',
            package_weight=5.0,
            declared_value=50000,
            shipping_cost=5000,
            recipient_phone='+250782222222'
        )
    @patch('domestic.tasks.send_shipment_notification_async.delay')
    @patch('domestic.tasks.notification_service.send_shipment_notification')
    def test_update_shipment_status_async_success(self, mock_notification, mock_delay):
        mock_notification.return_value = {
            'sms': {'sent': True, 'message': 'SMS sent'},
            'email': {'sent': True, 'message': 'Email sent'}
        }
        mock_task_result = MagicMock()
        mock_task_result.id = 'test-notification-task-123'
        mock_delay.return_value = mock_task_result
        result = update_shipment_status_async.apply(
            args=[self.shipment.id, 'IN_TRANSIT', self.origin.id, 'Package picked up']
        ).get()
        self.assertTrue(result['success'])
        self.assertEqual(result['tracking_number'], self.shipment.tracking_number)
        self.assertEqual(result['old_status'], 'PENDING')
        self.assertEqual(result['new_status'], 'IN_TRANSIT')
        self.shipment.refresh_from_db()
        self.assertEqual(self.shipment.status, 'IN_TRANSIT')
        logs = ShipmentLog.objects.filter(shipment=self.shipment)
        self.assertTrue(logs.exists())
        status_log = logs.filter(log_type='STATUS_UPDATE').first()
        self.assertIsNotNone(status_log)
        self.assertTrue(status_log.is_successful)
    def test_update_shipment_status_unchanged(self):
        result = update_shipment_status_async.apply(
            args=[self.shipment.id, 'PENDING', None, '']
        ).get()
        self.assertTrue(result['success'])
        self.assertEqual(result['message'], 'Status unchanged')
    
    def test_update_shipment_status_not_found(self):
        result = update_shipment_status_async.apply(
            args=[99999, 'IN_TRANSIT', None, '']
        ).get()
        self.assertFalse(result['success'])
        self.assertIn('not found', result['error'])
    
    @patch('domestic.tasks.notification_service.send_shipment_notification')
    def test_send_notification_async(self, mock_notification):
        mock_notification.return_value = {
            'tracking_number': self.shipment.tracking_number,
            'sms': {'sent': True, 'message': 'SMS delivered (ID: MSG_123456)'},
            'email': {'sent': True, 'message': 'Email delivered (ID: EMAIL_789012)'}
        }
        result = send_shipment_notification_async.apply(
            args=[
                self.shipment.id,
                'domestic',
                self.shipment.tracking_number,
                '+250782222222',
                'recipient@example.com',
                'IN_TRANSIT',
                'Kigali Hub'
            ]
        ).get()
        
        self.assertIn('sms', result)
        self.assertIn('email', result)
        
        logs = ShipmentLog.objects.filter(shipment=self.shipment)
        self.assertTrue(logs.filter(log_type='SMS_SENT').exists())
        self.assertTrue(logs.filter(log_type='EMAIL_SENT').exists())
    @patch('domestic.tasks.group')
    @patch('domestic.tasks.update_shipment_status_async')
    def test_batch_update_shipments(self, mock_task, mock_group):
        mock_result = MagicMock()
        mock_result.results = [MagicMock(id='task1'), MagicMock(id='task2')]
        mock_group_instance = MagicMock()
        mock_group_instance.apply_async.return_value = mock_result
        mock_group.return_value = mock_group_instance
        shipment2 = DomesticShipment.objects.create(
            sender=self.sender,
            recipient=self.recipient,
            origin=self.origin,
            destination=self.destination,
            transport_mode='BUS',
            status='PENDING',
            package_description='Test package 2',
            package_weight=10.0,
            declared_value=100000,
            shipping_cost=8000,
            recipient_phone='+250783333333'
        )
        updates = [
            {
                'shipment_id': self.shipment.id,
                'new_status': 'IN_TRANSIT',
                'location_id': self.origin.id,
                'notes': 'Batch update 1'
            },
            {
                'shipment_id': shipment2.id,
                'new_status': 'PICKED_UP',
                'location_id': self.origin.id,
                'notes': 'Batch update 2'
            }
        ]
        
        result = batch_update_shipments.apply(args=[updates]).get()
        
        self.assertTrue(result['success'])
        self.assertEqual(result['total_shipments'], 2)
        self.assertEqual(result['status'], 'processing')


class ErrorHandlingTests(TransactionTestCase):
    def setUp(self):
        self.sender = User.objects.create_user(
            username='sender',
            email='sender@example.com',
            phone_number='+250781111111',
            password='testpass123'
        )
        self.recipient = User.objects.create_user(
            username='recipient',
            email='recipient@example.com',
            phone_number='+250782222222',
            password='testpass123'
        )
        self.origin = Location.objects.create(
            name='Kigali',
            location_type='DISTRICT',
            latitude=-1.9536,
            longitude=30.0606
        )
        self.destination = Location.objects.create(
            name='Musanze',
            location_type='DISTRICT',
            latitude=-1.4983,
            longitude=29.6356
        )
    
    @patch('domestic.tasks.notification_service.send_shipment_notification')
    def test_notification_failure_continues_processing(self, mock_notification):
        mock_notification.side_effect = Exception("SMS gateway timeout")
        shipment = DomesticShipment.objects.create(
            sender=self.sender,
            recipient=self.recipient,
            origin=self.origin,
            destination=self.destination,
            transport_mode='MOTO',
            status='PENDING',
            package_description='Test package',
            package_weight=5.0,
            declared_value=50000,
            shipping_cost=5000,
            recipient_phone='+250782222222'
        )
        
        result = update_shipment_status_async.apply(
            args=[shipment.id, 'IN_TRANSIT', self.origin.id, '']
        ).get()
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, 'IN_TRANSIT')
    @patch('domestic.tasks.DomesticShipment.objects.get')
    def test_retry_on_database_error(self, mock_get):
        mock_get.side_effect = Exception("Database connection lost")
        task = update_shipment_status_async.apply(
            args=[1, 'IN_TRANSIT', None, '']
        )
        result = task.get()
        
        self.assertEqual(task.state, states.SUCCESS)
        self.assertFalse(result['success'])

class AsyncLoopErrorHandlingTests(TestCase):
    def test_batch_update_with_mixed_results(self):
        pass
