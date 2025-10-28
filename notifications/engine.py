from .models import NotificationRule, NotificationLog
from django.contrib.contenttypes.models import ContentType
from django.conf import settings
from pywebpush import webpush
import json
import logging

logger = logging.getLogger(__name__)

# Заглушка для Celery задачи. В реальном проекте она будет в tasks.py
# from celery import shared_task
# @shared_task
def send_notification_task(log_id):
    from .models import NotificationLog
    try:
        log = NotificationLog.objects.get(id=log_id)
        if log.channel == 'PUSH':
            # Логика отправки PUSH
            subscription_data = log.recipient_details.get('subscription')
            payload = {
                'title': 'Новая заявка', # TODO: брать из шаблона
                'body': f'Создана новая заявка №{log.object_id}', # TODO: брать из шаблона
                'url': f'/admin/services/servicerequest/{log.object_id}/change/'
            }
            
            webpush(
                subscription_info=subscription_data,
                data=json.dumps(payload),
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={"sub": f"mailto:{settings.VAPID_ADMIN_EMAIL}"}
            )
            log.status = 'SENT'
            log.save()
            logger.info(f"Push-уведомление для лога {log_id} успешно отправлено.")
        else:
            logger.warning(f"Канал {log.channel} не поддерживается в этой заглушке.")
            
    except NotificationLog.DoesNotExist:
        logger.error(f"Лог уведомления с ID {log_id} не найден.")
    except Exception as e:
        logger.error(f"Ошибка при отправке уведомления для лога {log_id}: {e}")
        if 'log' in locals():
            log.status = 'FAILED'
            log.error_message = str(e)
            log.save()


class NotificationRuleEngine:
    def __init__(self, trigger_event, instance):
        self.trigger_event = trigger_event
        self.instance = instance

    def process(self):
        """
        Основной метод, который находит и обрабатывает правила.
        """
        # Находим все активные правила для данного триггера
        rules = NotificationRule.objects.filter(
            is_active=True,
            trigger_event=self.trigger_event
        )

        if not rules.exists():
            logger.info(f"Нет активных правил для триггера '{self.trigger_event}'.")
            return

        for rule in rules:
            if self._check_conditions(rule):
                self._trigger_action(rule)

    def _check_conditions(self, rule):
        """
        Проверяет, соответствуют ли условия правила объекту.
        ПОКА ЧТО ЭТО ЗАГЛУШКА.
        """
        # TODO: Реализовать сложную логику проверки JSON-условий
        logger.info(f"Проверка условий для правила '{rule.name}'. ПОКА ВСЕГДА TRUE.")
        return True

    def _trigger_action(self, rule):
        """
        Запускает действие (создание лога и задачи) для сработавшего правила.
        """
        logger.info(f"Правило '{rule.name}' сработало. Запуск действия.")
        
        # Определяем получателя (логика будет усложняться)
        # TODO: Реализовать полную логику определения получателей
        recipient_details = self._get_recipient_details(rule)
        if not recipient_details:
            logger.warning(f"Не удалось определить получателя для правила '{rule.name}'.")
            return

        # Создаем лог
        log = NotificationLog.objects.create(
            rule=rule,
            content_type=ContentType.objects.get_for_model(self.instance),
            object_id=self.instance.pk,
            recipient_details=recipient_details,
            channel=rule.template.channel,
            status='PENDING'
        )

        # Запускаем Celery задачу
        # send_notification_task.apply_async(args=[log.id], countdown=rule.delay_minutes * 60)
        
        # Пока используем прямой вызов заглушки
        send_notification_task(log.id)
        
        logger.info(f"Создан лог ID: {log.id} и поставлена задача на отправку.")

    def _get_recipient_details(self, rule):
        """
        Определяет информацию о получателе на основе правила.
        ПОКА ЧТО ЭТО ЗАГЛУШКА.
        """
        # TODO: Реализовать полную логику для всех типов
        if rule.recipient_type == 'ASSIGNED_EMPLOYEE':
            if hasattr(self.instance, 'assigned_employee') and self.instance.assigned_employee:
                employee = self.instance.assigned_employee
                subscriptions = employee.webpush_subscriptions
                if subscriptions:
                    # Отправляем на первую подписку для простоты
                    return {'subscription': subscriptions[0], 'user_id': employee.id}
        
        # Для демонстрации, отправим PUSH первому сотруднику в базе, у которого есть подписка
        from personnel.models import Employee
        employee_with_subscription = Employee.objects.filter(webpush_subscriptions__isnull=False).exclude(webpush_subscriptions__exact=[]).first()
        if employee_with_subscription:
            return {'subscription': employee_with_subscription.webpush_subscriptions[0], 'user_id': employee_with_subscription.id}

        return {}
