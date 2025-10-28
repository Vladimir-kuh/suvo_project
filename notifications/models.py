from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

# =========================================================
# 1. МОДЕЛЬ ШАБЛОНОВ УВЕДОМЛЕНИЙ (NotificationTemplate)
# =========================================================
class NotificationTemplate(models.Model):
    """
    Хранит шаблоны для различных каналов уведомлений.
    """
    CHANNEL_CHOICES = [
        ('EMAIL', 'Email'),
        ('PUSH', 'Push-уведомление'),
        ('TELEGRAM', 'Telegram'),
        ('SMS', 'SMS'),
    ]

    name = models.CharField("Название шаблона", max_length=255, unique=True, help_text="Уникальное имя для идентификации шаблона")
    channel = models.CharField("Канал", max_length=20, choices=CHANNEL_CHOICES, help_text="Канал, для которого предназначен шаблон")
    
    subject = models.CharField("Тема (для Email)", max_length=255, blank=True, help_text="Шаблон темы письма. Используйте {переменные}.")
    body = models.TextField("Тело сообщения", help_text="Шаблон тела сообщения. Используйте {переменные}.")

    def __str__(self):
        return f"{self.name} ({self.get_channel_display()})"

    class Meta:
        verbose_name = "Шаблон уведомления"
        verbose_name_plural = "Шаблоны уведомлений"
        ordering = ['name']


# =========================================================
# 2. МОДЕЛЬ ПРАВИЛ УВЕДОМЛЕНИЙ (NotificationRule)
# =========================================================
class NotificationRule(models.Model):
    """
    Определяет правило: ЕСЛИ (Триггер + Условия) ТО (Действие) ДЛЯ (Получатель).
    """
    TRIGGER_CHOICES = [
        ('service_request_created', 'Заявка создана'),
        ('service_request_status_changed', 'Статус заявки изменен'),
        ('service_request_employee_assigned', 'Назначен исполнитель'),
        ('comment_created', 'Добавлен комментарий'),
        # Добавьте другие триггеры по мере необходимости
    ]

    RECIPIENT_TYPE_CHOICES = [
        ('APPLICANT', 'Автор заявки (Клиент)'),
        ('ASSIGNED_EMPLOYEE', 'Назначенный исполнитель'),
        ('ASSIGNED_DRIVER', 'Назначенный водитель'),
        ('DEPARTMENT_MANAGER', 'Руководитель подразделения'),
        ('DEPARTMENT_EMPLOYEES', 'Все сотрудники подразделения'),
        ('SPECIFIC_USER', 'Конкретный пользователь'),
        ('SPECIFIC_GROUP', 'Группа пользователей'),
    ]

    name = models.CharField("Название правила", max_length=255)
    is_active = models.BooleanField("Активно", default=True, help_text="Включено ли это правило")
    
    trigger_event = models.CharField("Триггер (Событие)", max_length=100, choices=TRIGGER_CHOICES)
    conditions = models.JSONField("Условия (Фильтры)", default=dict, blank=True, help_text="JSON с условиями для срабатывания. Например, {'status__in': ['DONE', 'CANCELLED']}")
    
    recipient_type = models.CharField("Тип получателя", max_length=50, choices=RECIPIENT_TYPE_CHOICES)
    recipient_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, help_text="Для типа 'Конкретный пользователь'")
    recipient_group = models.ForeignKey('auth.Group', on_delete=models.SET_NULL, null=True, blank=True, help_text="Для типа 'Группа пользователей'")

    template = models.ForeignKey(NotificationTemplate, on_delete=models.CASCADE, verbose_name="Шаблон уведомления")
    delay_minutes = models.PositiveIntegerField("Задержка отправки (минут)", default=0, help_text="Отправить с задержкой")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Правило уведомления"
        verbose_name_plural = "Правила уведомлений"


# =========================================================
# 3. МОДЕЛЬ ЛОГОВ УВЕДОМЛЕНИЙ (NotificationLog)
# =========================================================
class NotificationLog(models.Model):
    """
    Логирует все попытки отправки уведомлений.
    """
    STATUS_CHOICES = [
        ('PENDING', 'В ожидании'),
        ('SENT', 'Отправлено'),
        ('FAILED', 'Ошибка'),
        ('CANCELLED', 'Отменено'),
    ]
    
    rule = models.ForeignKey(NotificationRule, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Правило")
    
    # Generic relation to the object that triggered the notification (e.g., ServiceRequest, ServiceRequestComment)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    trigger_object = GenericForeignKey('content_type', 'object_id')
    
    recipient_details = models.JSONField("Информация о получателе", help_text="Email, user_id, telegram_id и т.д.")
    channel = models.CharField("Канал", max_length=20)
    context = models.JSONField("Контекст для шаблона", default=dict, blank=True, help_text="Данные для подстановки в шаблон")
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    sent_at = models.DateTimeField("Отправлено", null=True, blank=True)
    
    error_message = models.TextField("Сообщение об ошибке", blank=True, null=True)

    def __str__(self):
        return f"Уведомление {self.id} для {self.recipient_details.get('email', 'N/A')} со статусом {self.get_status_display()}"

    class Meta:
        verbose_name = "Лог уведомления"
        verbose_name_plural = "Логи уведомлений"
        ordering = ['-created_at']
