from django.db.models.signals import post_save
from django.dispatch import receiver
from services.models import ServiceRequest

import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=ServiceRequest)
def handle_service_request_update(sender, instance, created, **kwargs):
    """
    Обрабатывает создание и обновление заявки, запуская проверку правил уведомлений.
    """
    from .engine import NotificationRuleEngine
    
    if created:
        trigger_event = 'service_request_created'
        logger.info(f"Сработал триггер: {trigger_event} для заявки ID: {instance.id}")
        engine = NotificationRuleEngine(trigger_event, instance)
        engine.process()
    else:
        # TODO: Добавить логику для определения конкретных изменений полей
        trigger_event = 'service_request_updated'
        logger.info(f"Сработал триггер: {trigger_event} для заявки ID: {instance.id}")
        # engine = NotificationRuleEngine(trigger_event, instance)
        # engine.process()
