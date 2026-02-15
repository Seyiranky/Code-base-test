from django.core.management.base import BaseCommand
from django.utils import timezone
from decimal import Decimal
from pricing.models import Zone, Tariff

class Command(BaseCommand):
    help = 'Seed initial zones and tariff data for IshemaLink'

    def handle(self, *args, **options):
        self.stdout.write('Seeding pricing data...')
        
        zones_data = [
            {
                'code': 'zone_1',
                'name': 'Zone 1 - Kigali',
                'description': 'Kigali city - fastest delivery, lowest rates'
            },
            {
                'code': 'zone_2',
                'name': 'Zone 2 - Provinces',
                'description': 'Rwanda provinces outside Kigali - standard delivery'
            },
            {
                'code': 'zone_3',
                'name': 'Zone 3 - EAC (International)',
                'description': 'East African Community countries - Kampala, Nairobi, Goma'
            }
        ]
        zones = {}
        for zone_data in zones_data:
            zone, created = Zone.objects.get_or_create(
                code=zone_data['code'],
                defaults={
                    'name': zone_data['name'],
                    'description': zone_data['description'],
                    'is_active': True
                }
            )
            zones[zone.code] = zone
            status = 'Created' if created else 'Already exists'
            self.stdout.write(f'  {status}: {zone.code} - {zone.name}')
        
        tariffs_data = [
            {
                'zone_code': 'zone_1',
                'base_rate': Decimal('1500.00'),
                'per_kg_rate': Decimal('150.00'),
                'min_weight': Decimal('0.00'),
                'max_weight': None,
            },
            {
                'zone_code': 'zone_2',
                'base_rate': Decimal('2500.00'),
                'per_kg_rate': Decimal('200.00'),
                'min_weight': Decimal('0.00'),
                'max_weight': None,
            },
            {
                'zone_code': 'zone_3',
                'base_rate': Decimal('5000.00'),
                'per_kg_rate': Decimal('500.00'),
                'min_weight': Decimal('0.00'),
                'max_weight': None,
            },
        ]
        tariff_count = 0
        for tariff_data in tariffs_data:
            zone_code = tariff_data.pop('zone_code')
            zone = zones[zone_code]
            
            tariff, created = Tariff.objects.get_or_create(
                zone=zone,
                min_weight=tariff_data['min_weight'],
                defaults={
                    **tariff_data,
                    'effective_date': timezone.now(),
                    'is_active': True
                }
            )
            
            if created:
                tariff_count += 1
                self.stdout.write(
                    f'  Created tariff: {zone.code} - Base: {tariff.base_rate} RWF, '
                    f'Per KG: {tariff.per_kg_rate} RWF'
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSuccessfully seeded {len(zones)} zones and {tariff_count} tariffs!'
            )
        )
        self.stdout.write('\nCurrent rates:')
        self.stdout.write('  Zone 1 (Kigali): 1500 RWF base + 150 RWF/kg')
        self.stdout.write('  Zone 2 (Provinces): 2500 RWF base + 200 RWF/kg')
        self.stdout.write('  Zone 3 (EAC/International): 5000 RWF base + 500 RWF/kg')
