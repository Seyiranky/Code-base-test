import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from pricing.models import Tariff, Zone
from pricing.cache_utils import invalidate_tariff_cache
log = logging.getLogger(__name__)


@receiver(post_save, sender=Tariff)
def invalidate_cache_on_tariff_save(sender, instance, created, **kwargs):
    action = "created" if created else "updated"
    log.info(f"Tariff {action}: {instance.id}. Invalidating cache...")
    invalidate_tariff_cache()

@receiver(post_delete, sender=Tariff)
def invalidate_cache_on_tariff_delete(sender, instance, **kwargs):
    log.info(f"Tariff deleted: {instance.id}. Invalidating cache...")
    invalidate_tariff_cache()

@receiver(post_save, sender=Zone)
def invalidate_cache_on_zone_save(sender, instance, created, **kwargs):
    action = "created" if created else "updated"
    log.info(f"Zone {action}: {instance.code}. Invalidating cache...")
    invalidate_tariff_cache()

@receiver(post_delete, sender=Zone)
def invalidate_cache_on_zone_delete(sender, instance, **kwargs):
    log.info(f"Zone deleted: {instance.code}. Invalidating cache...")
    invalidate_tariff_cache()
