import asyncio
from asgiref.sync import sync_to_async
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.shortcuts import get_object_or_404
from django.db import transaction
from domestic.models import DomesticShipment, ShipmentTracking, ShipmentLog
from international.models import InternationalShipment
from domestic.tasks import async_update_ship_status as domestic_update_task
from domestic.tasks import batch_update_shipments as domestic_batch_task
from international.tasks import update_shipment_status_async as international_update_task
from international.tasks import batch_update_shipments as international_batch_task

from core.serializers import (
    StatusUpdateSerializer,
    InternationalStatusUpdateSerializer,
    BatchUpdateSerializer,
    TrackingHistorySerializer,
    TaskStatusSerializer
)
from core.notifications import notification_service

import logging

log = logging.getLogger(__name__)


@api_view(['POST'])
@permission_classes([AllowAny])
def update_domestic_shipment_status(req, tracking_number):
    shipment = get_object_or_404(DomesticShipment, tracking_number=tracking_number)
    ser = StatusUpdateSerializer(data=req.data)
    if not ser.is_valid():
        return Response(
            ser.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    validated_data = ser.validated_data
    task = domestic_update_task.delay(
        shipment_id=shipment.id,
        new_status=validated_data['new_status'],
        location_id=validated_data.get('location_id'),
        notes=validated_data.get('notes', '')
    )
    log.info(f"Async status update triggered for {tracking_number}: task {task.id}")
    
    return Response({
        'message': f'Status update queued for {tracking_number}',
        'task_id': task.id,
        'status': 'queued',
        'tracking_number': tracking_number,
        'shipment_id': shipment.id
    }, status=status.HTTP_202_ACCEPTED)


@api_view(['POST'])
@permission_classes([AllowAny])
def update_international_shipment_status(req, tracking_number):
    shipment = get_object_or_404(InternationalShipment, tracking_number=tracking_number)
    ser = InternationalStatusUpdateSerializer(data=req.data)
    if not ser.is_valid():
        return Response(
            ser.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    validated_data = ser.validated_data
    task = international_update_task.delay(
        shipment_id=shipment.id,
        new_status=validated_data['new_status'],
        location_id=validated_data.get('location_id'),
        notes=validated_data.get('notes', '')
    )
    log.info(f"Async status update triggered for {tracking_number}: task {task.id}")
    
    return Response({
        'message': f'Status update queued for {tracking_number}',
        'task_id': task.id,
        'status': 'queued',
        'tracking_number': tracking_number,
        'shipment_id': shipment.id
    }, status=status.HTTP_202_ACCEPTED)


@api_view(['POST'])
@permission_classes([AllowAny])
def batch_update_shipments(req):
    ser = BatchUpdateSerializer(data=req.data)
    if not ser.is_valid():
        return Response(
            ser.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    validated_data = ser.validated_data
    shipment_type = validated_data['shipment_type']
    updates = validated_data['updates']
    
    shipment_updates = []
    not_found = []
    if shipment_type == 'domestic':
        ShipmentModel = DomesticShipment
        batch_task = domestic_batch_task
    else:
        ShipmentModel = InternationalShipment
        batch_task = international_batch_task
    
    for update in updates:
        try:
            shipment = ShipmentModel.objects.get(
                tracking_number=update['tracking_number']
            )
            shipment_updates.append({
                'shipment_id': shipment.id,
                'new_status': update['new_status'],
                'location_id': update.get('location_id'),
                'notes': update.get('notes', '')
            })
        except ShipmentModel.DoesNotExist:
            not_found.append(update['tracking_number'])
    
    if not_found:
        return Response({
            'error': 'Some tracking numbers not found',
            'not_found': not_found
        }, status=status.HTTP_404_NOT_FOUND)
    
    task = batch_task.delay(shipment_updates)
    log.info(f"Batch update triggered for {len(shipment_updates)} {shipment_type} shipments: task {task.id}")
    
    return Response({
        'message': f'Processing started for {len(shipment_updates)} shipments',
        'task_id': task.id,
        'status': 'queued',
        'shipment_type': shipment_type,
        'total_shipments': len(shipment_updates)
    }, status=status.HTTP_202_ACCEPTED)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_domestic_tracking_history(req, tracking_number):
    shipment = get_object_or_404(
        DomesticShipment.objects.prefetch_related('tracking_events', 'async_logs'),
        tracking_number=tracking_number
    )
    ser = TrackingHistorySerializer(shipment)
    return Response(ser.data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_international_tracking_history(req, tracking_number):
    shipment = get_object_or_404(
        InternationalShipment.objects.prefetch_related('async_logs'),
        tracking_number=tracking_number
    )
    ser = TrackingHistorySerializer(shipment)
    return Response(ser.data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_task_status(req, task_id):
    from celery.result import AsyncResult
    task_result = AsyncResult(task_id)
    
    response = {
        'task_id': task_id,
        'status': task_result.state,
        'ready': task_result.ready(),
    }
    
    if task_result.ready():
        if task_result.successful():
            response['result'] = task_result.result
        else:
            response['error'] = str(task_result.info)
    
    return Response(response, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
async def async_update_shipment_status(req, tracking_number):
    try:
        shipment = await sync_to_async(DomesticShipment.objects.select_related(
            'sender', 'recipient', 'origin', 'destination'
        ).get)(tracking_number=tracking_number)
    except DomesticShipment.DoesNotExist:
        try:
            shipment = await sync_to_async(InternationalShipment.objects.select_related(
                'sender', 'recipient'
            ).get)(tracking_number=tracking_number)
        except InternationalShipment.DoesNotExist:
            return Response({
                'error': f'Shipment {tracking_number} not found'
            }, status=status.HTTP_404_NOT_FOUND)
    ser = StatusUpdateSerializer(data=req.data)
    if not ser.is_valid():
        return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
    validated_data = ser.validated_data
    new_status = validated_data['new_status']
    notes = validated_data.get('notes', '')
    
    old_status = shipment.status
    
    async def update_status():
        shipment.status = new_status
        shipment.last_updated = await sync_to_async(lambda: __import__('django.utils.timezone').timezone.now())()
        await sync_to_async(shipment.save)()
        if isinstance(shipment, DomesticShipment):
            await sync_to_async(ShipmentTracking.objects.create)(
                shipment=shipment,
                status=new_status,
                location=shipment.destination if new_status == 'DELIVERED' else shipment.origin,
                notes=notes
            )
        await sync_to_async(ShipmentLog.objects.create)(
            shipment_id=shipment.id,
            shipment_type='domestic' if isinstance(shipment, DomesticShipment) else 'international',
            action='status_update',
            old_status=old_status,
            new_status=new_status,
            notes=notes
        )
    async def send_notifications():
        tasks = []
        tasks.append(asyncio.create_task(
            sync_to_async(notification_service.send_notification)(
                user_id=shipment.sender.id,
                notification_type='shipment_status_update',
                data={
                    'tracking_number': tracking_number,
                    'old_status': old_status,
                    'new_status': new_status,
                    'message': f'Your shipment {tracking_number} is now {new_status}'
                }
            )
        ))
        tasks.append(asyncio.create_task(
            sync_to_async(notification_service.send_notification)(
                user_id=shipment.recipient.id,
                notification_type='shipment_status_update',
                data={
                    'tracking_number': tracking_number,
                    'old_status': old_status,
                    'new_status': new_status,
                    'message': f'Shipment {tracking_number} is now {new_status}'
                }
            )
        ))
        await asyncio.gather(*tasks)
    await asyncio.gather(
        update_status(),
        send_notifications()
    )
    log.info(f"Async update completed for {tracking_number}: {old_status} -> {new_status}")
    
    return Response({
        'message': 'Status updated successfully',
        'tracking_number': tracking_number,
        'old_status': old_status,
        'new_status': new_status,
        'notifications_sent': True
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
async def async_get_tracking_history(req, tracking_number):
    async def get_domestic():
        try:
            return await sync_to_async(
                DomesticShipment.objects.prefetch_related(
                    'tracking_events', 'async_logs'
                ).get
            )(tracking_number=tracking_number), 'domestic'
        except DomesticShipment.DoesNotExist:
            return None, None
    async def get_international():
        try:
            return await sync_to_async(
                InternationalShipment.objects.prefetch_related(
                    'async_logs'
                ).get
            )(tracking_number=tracking_number), 'international'
        except InternationalShipment.DoesNotExist:
            return None, None
    
    results = await asyncio.gather(get_domestic(), get_international())
    shipment = None
    shipment_type = None
    
    for result, stype in results:
        if result is not None:
            shipment = result
            shipment_type = stype
            break
    
    if not shipment:
        return Response({
            'error': f'Shipment {tracking_number} not found'
        }, status=status.HTTP_404_NOT_FOUND)
    
    ser = TrackingHistorySerializer(shipment)
    data = await sync_to_async(lambda: ser.data)()
    data['fetched_async'] = True
    data['shipment_type'] = shipment_type
    log.info(f"Async tracking history retrieved for {tracking_number}")
    
    return Response(data, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
async def async_batch_update(req):
    ser = BatchUpdateSerializer(data=req.data)
    if not ser.is_valid():
        return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
    validated_data = ser.validated_data
    shipment_type = validated_data['shipment_type']
    updates = validated_data['updates']
    
    async def process_update(update):
        tracking_number = update['tracking_number']
        new_status = update['new_status']
        notes = update.get('notes', '')
        try:
            if shipment_type == 'domestic':
                shipment = await sync_to_async(
                    DomesticShipment.objects.get
                )(tracking_number=tracking_number)
            else:
                shipment = await sync_to_async(
                    InternationalShipment.objects.get
                )(tracking_number=tracking_number)
            
            old_status = shipment.status
            shipment.status = new_status
            await sync_to_async(shipment.save)()
            
            await sync_to_async(notification_service.send_notification)(
                user_id=shipment.sender.id,
                notification_type='shipment_status_update',
                data={
                    'tracking_number': tracking_number,
                    'old_status': old_status,
                    'new_status': new_status
                }
            )
            return {
                'tracking_number': tracking_number,
                'success': True,
                'old_status': old_status,
                'new_status': new_status
            }
        except Exception as e:
            log.error(f"Error updating {tracking_number}: {str(e)}")
            return {
                'tracking_number': tracking_number,
                'success': False,
                'error': str(e)
            }
    
    tasks = [process_update(update) for update in updates]
    results = await asyncio.gather(*tasks)
    successful = [r for r in results if r['success']]
    failed = [r for r in results if not r['success']]
    log.info(f"Async batch update: {len(successful)} successful, {len(failed)} failed")
    
    return Response({
        'message': f'Processed {len(updates)} updates',
        'successful': len(successful),
        'failed': len(failed),
        'results': results
    }, status=status.HTTP_200_OK if not failed else status.HTTP_207_MULTI_STATUS)

