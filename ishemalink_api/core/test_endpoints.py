import json
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from unittest.mock import patch, MagicMock
from core.models import Location
from domestic.models import DomesticShipment, ShipmentTracking
from international.models import InternationalShipment

User = get_user_model()


class EndpointIntegrationTests(TestCase):
    def setUp(self):
        self.client = Client()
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
        self.kigali = Location.objects.create(
            name='Kigali Hub',
            location_type='DISTRICT',
            latitude=-1.9536,
            longitude=30.0606
        )
        self.nyabugogo = Location.objects.create(
            name='Nyabugogo Station',
            location_type='SECTOR',
            parent=self.kigali,
            latitude=-1.9500,
            longitude=30.0600
        )
        self.musanze = Location.objects.create(
            name='Musanze',
            location_type='DISTRICT',
            latitude=-1.4983,
            longitude=29.6356
        )
        self.domestic_shipment = DomesticShipment.objects.create(
            sender=self.sender,
            recipient=self.recipient,
            origin=self.kigali,
            destination=self.musanze,
            transport_mode='MOTO',
            status='PENDING',
            package_description='Test package',
            package_weight=5.0,
            declared_value=50000,
            shipping_cost=5000,
            recipient_phone='+250782222222'
        )
        self.international_shipment = InternationalShipment.objects.create(
            sender=self.sender,
            recipient=self.recipient,
            origin=self.kigali,
            destination_city='KAMPALA',
            destination_country='UGANDA',
            destination_address='123 Kampala Road',
            status='PENDING',
            cargo_description='Test cargo',
            cargo_weight=100.0,
            declared_value=500000,
            sender_tin='1234567890',
            sender_passport='PC1234567',
            recipient_passport='PC7654321',
            recipient_phone='+256771234567',
            shipping_cost=50000
        )
    @patch('domestic.tasks.update_shipment_status_async.delay')
    def test_domestic_update_status_endpoint(self, mock_task):
        mock_result = MagicMock()
        mock_result.id = 'test-task-123'
        mock_task.return_value = mock_result
        url = f'/api/domestic/shipments/{self.domestic_shipment.tracking_number}/update-status/'
        data = {
            'new_status': 'IN_TRANSIT',
            'location_id': self.nyabugogo.id,
            'notes': 'Package picked up from Kigali Hub'
        }
        
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 202)
        response_data = response.json()
        self.assertIn('task_id', response_data)
        self.assertIn('message', response_data)
        self.assertEqual(response_data['status'], 'queued')
        self.assertEqual(response_data['tracking_number'], self.domestic_shipment.tracking_number)
        
        mock_task.assert_called_once()
    @patch('international.tasks.update_shipment_status_async.delay')
    def test_international_update_status_endpoint(self, mock_task):
        mock_result = MagicMock()
        mock_result.id = 'test-task-456'
        mock_task.return_value = mock_result
        url = f'/api/international/shipments/{self.international_shipment.tracking_number}/update-status/'
        data = {
            'new_status': 'IN_TRANSIT',
            'location_id': self.kigali.id,
            'notes': 'Cleared customs'
        }
        
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 202)
        response_data = response.json()
        self.assertIn('task_id', response_data)
        self.assertEqual(response_data['status'], 'queued')
    
    def test_update_status_invalid_tracking_number(self):
        url = '/api/domestic/shipments/INVALID-123/update-status/'
        data = {'new_status': 'IN_TRANSIT'}
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 404)
    
    def test_update_status_invalid_status(self):
        url = f'/api/domestic/shipments/{self.domestic_shipment.tracking_number}/update-status/'
        data = {'new_status': 'INVALID_STATUS'}
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('new_status', response.json())
    
    def test_update_status_missing_required_field(self):
        url = f'/api/domestic/shipments/{self.domestic_shipment.tracking_number}/update-status/'
        data = {}
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
    
    @patch('domestic.tasks.batch_update_shipments.delay')
    def test_batch_update_endpoint(self, mock_task):
        shipment2 = DomesticShipment.objects.create(
            sender=self.sender,
            recipient=self.recipient,
            origin=self.kigali,
            destination=self.musanze,
            transport_mode='BUS',
            status='PENDING',
            package_description='Test package 2',
            package_weight=10.0,
            declared_value=100000,
            shipping_cost=8000,
            recipient_phone='+250783333333'
        )
        mock_result = MagicMock()
        mock_result.id = 'batch-task-789'
        mock_task.return_value = mock_result
        
        url = '/api/shipments/batch-update/'
        data = {
            'shipment_type': 'domestic',
            'updates': [
                {
                    'tracking_number': self.domestic_shipment.tracking_number,
                    'new_status': 'IN_TRANSIT',
                    'location_id': self.nyabugogo.id,
                    'notes': 'Batch update 1'
                },
                {
                    'tracking_number': shipment2.tracking_number,
                    'new_status': 'PICKED_UP',
                    'location_id': self.kigali.id,
                    'notes': 'Batch update 2'
                }
            ]
        }
        
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 202)
        response_data = response.json()
        self.assertIn('task_id', response_data)
        self.assertEqual(response_data['total_shipments'], 2)
        self.assertEqual(response_data['status'], 'queued')
        self.assertEqual(response_data['shipment_type'], 'domestic')
    
    def test_batch_update_empty_list(self):
        url = '/api/shipments/batch-update/'
        data = {
            'shipment_type': 'domestic',
            'updates': []
        }
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('updates', response.json())
    
    def test_batch_update_too_many_shipments(self):
        url = '/api/shipments/batch-update/'
        data = {
            'shipment_type': 'domestic',
            'updates': [
                {
                    'tracking_number': f'DOM-20260123-{i:05d}',
                    'new_status': 'IN_TRANSIT'
                }
                for i in range(101)
            ]
        }
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
    
    def test_batch_update_not_found_tracking_numbers(self):
        url = '/api/shipments/batch-update/'
        data = {
            'shipment_type': 'domestic',
            'updates': [
                {
                    'tracking_number': 'INVALID-001',
                    'new_status': 'IN_TRANSIT'
                },
                {
                    'tracking_number': 'INVALID-002',
                    'new_status': 'IN_TRANSIT'
                }
            ]
        }
        response = self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 404)
        response_data = response.json()
        self.assertIn('not_found', response_data)
        self.assertEqual(len(response_data['not_found']), 2)
    
    def test_get_domestic_tracking_history(self):
        ShipmentTracking.objects.create(
            shipment=self.domestic_shipment,
            status='PICKED_UP',
            location=self.kigali,
            notes='Package picked up',
            recorded_by=self.sender
        )
        ShipmentTracking.objects.create(
            shipment=self.domestic_shipment,
            status='IN_TRANSIT',
            location=self.nyabugogo,
            notes='In transit to Musanze',
            recorded_by=self.sender
        )
        url = f'/api/domestic/shipments/{self.domestic_shipment.tracking_number}/tracking/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertIn('shipment', data)
        self.assertIn('tracking_events', data)
        self.assertIn('notification_logs', data)
        
        self.assertEqual(data['shipment']['tracking_number'], self.domestic_shipment.tracking_number)
        self.assertEqual(data['shipment']['current_status'], 'PENDING')
        self.assertEqual(len(data['tracking_events']), 2)
        self.assertEqual(data['tracking_events'][0]['status'], 'IN_TRANSIT')
        self.assertEqual(data['tracking_events'][1]['status'], 'PICKED_UP')
    def test_get_international_tracking_history(self):
        from international.models import ShipmentLog as IntlLog
        IntlLog.objects.create(
            shipment=self.international_shipment,
            log_type='STATUS_UPDATE',
            old_status='PENDING',
            new_status='DOCUMENTS_VERIFIED',
            notification_message='Documents verified'
        )
        
        url = f'/api/international/shipments/{self.international_shipment.tracking_number}/tracking/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertIn('shipment', data)
        self.assertIn('notification_logs', data)
        self.assertEqual(len(data['notification_logs']), 1)
    
    def test_get_tracking_history_not_found(self):
        url = '/api/domestic/shipments/INVALID-123/tracking/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
    
    @patch('celery.result.AsyncResult')
    def test_get_task_status(self, mock_async_result):
        mock_task = MagicMock()
        mock_task.state = 'SUCCESS'
        mock_task.ready.return_value = True
        mock_task.successful.return_value = True
        mock_task.result = {
            'success': True,
            'tracking_number': 'DOM-20260123-00001',
            'new_status': 'IN_TRANSIT'
        }
        mock_async_result.return_value = mock_task
        url = '/api/tasks/test-task-123/status/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertEqual(data['task_id'], 'test-task-123')
        self.assertEqual(data['status'], 'SUCCESS')
        self.assertTrue(data['ready'])
        self.assertIn('result', data)
