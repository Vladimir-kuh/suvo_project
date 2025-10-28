from django.db import models
from django_cron import CronJobBase, Schedule
import json
from django.contrib.auth.models import User


# =========================================================
# 1. МОДЕЛЬ ОТДЕЛА (DEPARTMENT) - Обновлена для импорта ID и зон обслуживания
# =========================================================
class Department(models.Model):
    name = models.CharField("Наименование отдела/филиала", max_length=255, unique=True)

    # Поле для хранения ID, который приходит из внешнего файла
    external_id = models.IntegerField("Внешний ID", unique=True, null=True, blank=True)

    # Ответственный за подразделение
    responsible_employee = models.ForeignKey(
        'Employee',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Ответственный за подразделение",
        help_text="Сотрудник, ответственный за данное подразделение",
        related_name='responsible_departments'
    )

    # Зоны обслуживания: JSON поле для хранения городов и улиц
    # Структура: {"cities": {"Город": ["ул. Название", "пр. Название"]}}
    service_areas = models.JSONField("Зоны обслуживания", default=dict, blank=True,
                                   help_text="Города и улицы, обслуживаемые отделом")

    def __str__(self):
        return self.name

    def get_cities(self):
        """Получить список городов, обслуживаемых отделом"""
        if isinstance(self.service_areas, str):
            service_areas = json.loads(self.service_areas)
        else:
            service_areas = self.service_areas
        return list(service_areas.get('cities', {}).keys())

    def get_streets_for_city(self, city):
        """Получить список улиц для указанного города"""
        if isinstance(self.service_areas, str):
            service_areas = json.loads(self.service_areas)
        else:
            service_areas = self.service_areas

        cities = service_areas.get('cities', {})

        # Ищем город без учета регистра
        for city_name, streets in cities.items():
            if city_name.lower() == city.lower():
                return streets

        return []

    def add_city(self, city, streets=None):
        """Добавить город с улицами в зону обслуживания"""
        if streets is None:
            streets = []

        if isinstance(self.service_areas, str):
            service_areas = json.loads(self.service_areas)
        else:
            service_areas = self.service_areas

        if 'cities' not in service_areas:
            service_areas['cities'] = {}

        service_areas['cities'][city] = streets
        self.service_areas = json.dumps(service_areas)
        self.save()

    def remove_city(self, city):
        """Удалить город из зоны обслуживания"""
        if isinstance(self.service_areas, str):
            service_areas = json.loads(self.service_areas)
        else:
            service_areas = self.service_areas

        if 'cities' in service_areas and city in service_areas['cities']:
            del service_areas['cities'][city]
            self.service_areas = json.dumps(service_areas)
            self.save()

    def add_street_to_city(self, city, street):
        """Добавить улицу к городу"""
        if isinstance(self.service_areas, str):
            service_areas = json.loads(self.service_areas)
        else:
            service_areas = self.service_areas

        if 'cities' not in service_areas:
            service_areas['cities'] = {}

        if city not in service_areas['cities']:
            service_areas['cities'][city] = []

        if street not in service_areas['cities'][city]:
            service_areas['cities'][city].append(street)
            self.service_areas = json.dumps(service_areas)
            self.save()

    availability_group = models.ForeignKey(
        'services.AvailabilityGroup',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Расписание выездов",
        help_text="Связанное расписание для данного подразделения"
    )

    class Meta:
        verbose_name = "Отдел/ТО"
        verbose_name_plural = "Отделы/ТО"


# =========================================================
# 2. МОДЕЛЬ СОТРУДНИКА (EMPLOYEE) - РАСШИРЕННАЯ ДЛЯ AD СИНХРОНИЗАЦИИ
# =========================================================
class Employee(models.Model):
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Пользователь Django")
    # Добавлены blank=True, default='' для строковых полей
    fio = models.CharField("ФИО", max_length=255, blank=True, default='')
    position = models.CharField("Должность", max_length=100, blank=True, default='')
    email = models.CharField("Email", max_length=254, unique=True, blank=True, default='')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Отдел")

    # Поля для AD синхронизации
    ad_user_id = models.CharField("AD User ID (DN)", max_length=500, blank=True, null=True, default=None, help_text="Distinguished Name пользователя в Active Directory")
    ad_email = models.CharField("AD Email", max_length=254, blank=True, default='', help_text="Email из Active Directory")
    ad_department = models.CharField("AD Отдел", max_length=255, blank=True, default='', help_text="Отдел из Active Directory")
    ad_employee_id = models.CharField("AD Employee ID", max_length=100, blank=True, default='', help_text="Табельный номер из AD")

    # Статус активности и синхронизации
    is_active = models.BooleanField("Активен", default=True, help_text="Активен ли сотрудник")
    is_ad_synced = models.BooleanField("Синхронизирован с AD", default=False, help_text="Синхронизирован ли с Active Directory")
    last_ad_sync = models.DateTimeField("Последняя синхронизация с AD", null=True, blank=True, help_text="Время последней синхронизации с AD")

    # Роли и права доступа
    is_dispatcher = models.BooleanField("Диспетчер", default=False)
    is_supervisor = models.BooleanField("Руководитель", default=False)
    can_edit_requests = models.BooleanField("Может редактировать заявки", default=False)

    # Поле для хранения подписок на Web Push
    webpush_subscriptions = models.JSONField("Web Push подписки", default=list, blank=True)

    def __str__(self):
        return self.fio or f"Сотрудник #{self.pk}"

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"


# =========================================================
# 3. МОДЕЛЬ ЛОГИРОВАНИЯ СИНХРОНИЗАЦИИ С AD (SYNCLOG)
# =========================================================
class SyncLog(models.Model):
    """Модель для логирования синхронизации с Active Directory"""

    SYNC_TYPES = [
        ('FULL', 'Полная синхронизация'),
        ('INCREMENTAL', 'Инкрементальная синхронизация'),
        ('TEST', 'Тестовая синхронизация'),
    ]

    SYNC_STATUS = [
        ('SUCCESS', 'Успешно'),
        ('PARTIAL', 'Частично успешно'),
        ('FAILED', 'Ошибка'),
        ('RUNNING', 'Выполняется'),
    ]

    # Основная информация о синхронизации
    sync_type = models.CharField("Тип синхронизации", max_length=20, choices=SYNC_TYPES, default='FULL')
    status = models.CharField("Статус", max_length=20, choices=SYNC_STATUS, default='RUNNING')
    started_at = models.DateTimeField("Время начала", auto_now_add=True)
    completed_at = models.DateTimeField("Время завершения", null=True, blank=True)

    # Статистика синхронизации
    total_processed = models.PositiveIntegerField("Обработано записей", default=0)
    created = models.PositiveIntegerField("Создано", default=0)
    updated = models.PositiveIntegerField("Обновлено", default=0)
    skipped = models.PositiveIntegerField("Пропущено", default=0)
    errors = models.PositiveIntegerField("Ошибок", default=0)
    deactivated = models.PositiveIntegerField("Деактивировано", default=0)

    # Детали и ошибки
    details = models.TextField("Детали синхронизации", blank=True, help_text="Дополнительная информация о процессе")
    error_message = models.TextField("Сообщение об ошибке", blank=True, help_text="Описание ошибок если они возникли")

    # Кто запустил синхронизацию
    triggered_by = models.CharField("Запущено", max_length=100, blank=True, help_text="Пользователь или система, запустившая синхронизацию")
    is_dry_run = models.BooleanField("Тестовый прогон", default=False, help_text="Был ли это тестовый прогон без изменений")

    def __str__(self):
        return f"Синхронизация {self.get_sync_type_display()} - {self.get_status_display()} ({self.started_at.strftime('%Y-%m-%d %H:%M')})"

    def duration(self):
        """Возвращает длительность синхронизации в секундах"""
        if self.completed_at and self.started_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None

    def success_rate(self):
        """Возвращает процент успешных операций"""
        if self.total_processed == 0:
            return 0
        successful = self.created + self.updated + self.skipped
        return (successful / self.total_processed) * 100

    class Meta:
        verbose_name = "Лог синхронизации"
        verbose_name_plural = "Логи синхронизаций"
        ordering = ['-started_at']


# =========================================================
# 4. МОДЕЛЬ ПЛАНИРОВАНИЯ СИНХРОНИЗАЦИИ С AD (ADSYNCTASK)
# =========================================================
class ADSyncTask(CronJobBase):
    """
    Модель для планирования периодической синхронизации с Active Directory
    Используется с django-cron для автоматического запуска
    """

    # Основная информация о задаче
    name = "AD Employee Sync"
    schedule = Schedule(run_every_mins=60)  # Каждый час
    code = "personnel.ADSyncTask"  # Уникальный код для планировщика

    # Настройки синхронизации
    is_enabled = models.BooleanField("Включена", default=True, help_text="Включить/выключить автоматическую синхронизацию")
    sync_type = models.CharField("Тип синхронизации", max_length=20, choices=[
        ('FULL', 'Полная синхронизация'),
        ('INCREMENTAL', 'Инкрементальная синхронизация'),
    ], default='FULL', help_text="Тип синхронизации по умолчанию")
    run_on_sunday = models.BooleanField("Запускать по воскресеньям", default=True, help_text="Разрешить запуск в воскресенье")
    max_execution_time = models.PositiveIntegerField("Максимальное время выполнения (мин)", default=30, help_text="Максимальное время выполнения в минутах")

    # Настройки уведомлений
    notify_on_success = models.BooleanField("Уведомлять об успехе", default=False, help_text="Отправлять уведомление при успешной синхронизации")
    notify_on_error = models.BooleanField("Уведомлять об ошибке", default=True, help_text="Отправлять уведомление при ошибке синхронизации")
    notification_emails = models.TextField("Email для уведомлений", blank=True, help_text="Список email для уведомлений (по одному на строку)")

    # Статистика последних запусков
    last_run = models.DateTimeField("Последний запуск", null=True, blank=True)
    last_success = models.DateTimeField("Последний успешный запуск", null=True, blank=True)
    last_error = models.TextField("Последняя ошибка", blank=True)

    def __str__(self):
        return f"AD Sync Task - {'Включена' if self.is_enabled else 'Выключена'}"

    def do(self):
        """Основная логика выполнения задачи синхронизации"""
        from services.active_directory_service import ActiveDirectoryService
        from django.core.management import call_command
        from django.utils import timezone
        import sys
        from io import StringIO

        self.last_run = timezone.now()
        self.save()

        try:
            # Создаем сервис AD
            ad_service = ActiveDirectoryService()

            # Создаем лог синхронизации
            sync_log = ad_service.create_sync_log(
                sync_type=self.sync_type,
                triggered_by='cron_job',
                is_dry_run=False
            )

            # Выполняем синхронизацию
            stdout_capture = StringIO()
            call_command('sync_ad', sync_type=self.sync_type, stdout=stdout_capture)

            # Обновляем статистику задачи
            self.last_success = timezone.now()
            self.last_error = ""
            self.save()

            # Отправляем уведомление об успехе если включено
            if self.notify_on_success and self.notification_emails:
                self.send_notification(
                    subject=f"Успешная синхронизация AD - {timezone.now().strftime('%Y-%m-%d %H:%M')}",
                    message=f"Синхронизация сотрудников с Active Directory выполнена успешно.\n\nДетали в админ-панели Django.",
                    success=True
                )

        except Exception as e:
            error_msg = f"Ошибка синхронизации AD: {str(e)}"
            self.last_error = error_msg
            self.save()

            logger.error(error_msg)

            # Отправляем уведомление об ошибке если включено
            if self.notify_on_error and self.notification_emails:
                self.send_notification(
                    subject=f"Ошибка синхронизации AD - {timezone.now().strftime('%Y-%m-%d %H:%M')}",
                    message=f"Произошла ошибка при синхронизации с Active Directory:\n\n{error_msg}\n\nПроверьте настройки подключения и повторите синхронизацию вручную.",
                    success=False
                )

            raise  # Передаем ошибку дальше для django-cron

    def send_notification(self, subject: str, message: str, success: bool = True):
        """Отправка email уведомлений"""
        if not self.notification_emails:
            return

        from django.core.mail import send_mail
        from django.conf import settings

        emails = [email.strip() for email in self.notification_emails.split('\n') if email.strip()]

        if emails:
            try:
                status_text = "УСПЕШНО" if success else "ОШИБКА"
                full_subject = f"[{status_text}] {subject}"

                send_mail(
                    subject=full_subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=emails,
                    fail_silently=True
                )
                logger.info(f"Уведомление отправлено на {len(emails)} адресов")
            except Exception as e:
                logger.error(f"Ошибка отправки уведомления: {e}")

    class Meta:
        verbose_name = "Задача синхронизации AD"
        verbose_name_plural = "Задачи синхронизации AD"


# =========================================================
# 5. МОДЕЛЬ ПЛАНИРОВАНИЯ РАСПРЕДЕЛЕНИЯ ЗАЯВОК (REQUESTDISTRIBUTIONTASK)
# =========================================================
class RequestDistributionTask(CronJobBase):
    """
    Модель для планирования периодического распределения заявок по отделам
    Используется с django-cron для автоматического запуска
    """

    # Основная информация о задаче
    name = "Request Distribution Task"
    schedule = Schedule(run_every_mins=1)  # Каждую минуту
    code = "personnel.RequestDistributionTask"  # Уникальный код для планировщика

    # Настройки распределения
    is_enabled = models.BooleanField("Включена", default=True, help_text="Включить/выключить автоматическое распределение")
    only_unassigned = models.BooleanField("Только неназначенные", default=True, help_text="Распределять только заявки без отделов")
    max_requests_per_run = models.PositiveIntegerField("Максимум заявок за раз", default=100, help_text="Ограничение количества заявок для обработки за один запуск")

    # Настройки уведомлений
    notify_on_completion = models.BooleanField("Уведомлять о завершении", default=False, help_text="Отправлять уведомление после завершения распределения")
    notify_on_error = models.BooleanField("Уведомлять об ошибке", default=True, help_text="Отправлять уведомление при ошибке распределения")
    notification_emails = models.TextField("Email для уведомлений", blank=True, help_text="Список email для уведомлений (по одному на строку)")

    # Статистика последних запусков
    last_run = models.DateTimeField("Последний запуск", null=True, blank=True)
    last_success = models.DateTimeField("Последний успешный запуск", null=True, blank=True)
    last_error = models.TextField("Последняя ошибка", blank=True)

    # Статистика распределения
    total_distributed = models.PositiveIntegerField("Всего распределено", default=0, help_text="Общее количество распределенных заявок")
    errors_count = models.PositiveIntegerField("Ошибок", default=0, help_text="Количество заявок с ошибками распределения")

    def __str__(self):
        return f"Распределение заявок - {'Включено' if self.is_enabled else 'Выключено'}"

    def do(self):
        """Основная логика выполнения задачи распределения"""
        from django.utils import timezone
        from services.management.commands.distribute_requests import Command
        from io import StringIO
        import sys

        self.last_run = timezone.now()
        self.save()

        try:
            # Создаем командный объект
            command = Command()

            # Создаем StringIO для захвата вывода
            stdout_capture = StringIO()

            # Сохраняем оригинальный stdout и устанавливаем наш
            original_stdout = sys.stdout
            sys.stdout = stdout_capture

            try:
                # Выполняем распределение
                result = command.handle(
                    only_unassigned=self.only_unassigned,
                    max_requests=self.max_requests_per_run,
                    verbosity=2
                )
            finally:
                # Восстанавливаем оригинальный stdout
                sys.stdout = original_stdout

            # Получаем вывод команды
            output = stdout_capture.getvalue()

            # Обновляем статистику
            self.total_distributed += result.get('distributed', 0)
            self.errors_count += result.get('errors', 0)
            self.last_success = timezone.now()
            self.last_error = ""
            self.save()

            # Отправляем уведомление об успехе если включено
            if self.notify_on_completion and self.notification_emails:
                self.send_notification(
                    subject=f"Распределение заявок завершено - {timezone.now().strftime('%Y-%m-%d %H:%M')}",
                    message=f"Распределение заявок выполнено успешно.\n\nРаспределено: {result.get('distributed', 0)} заявок\nОшибок: {result.get('errors', 0)}\n\nДетали в админ-панели Django.",
                    success=True
                )

        except Exception as e:
            error_msg = f"Ошибка распределения заявок: {str(e)}"
            self.last_error = error_msg
            self.errors_count += 1
            self.save()

            logger.error(error_msg)

            # Отправляем уведомление об ошибке если включено
            if self.notify_on_error and self.notification_emails:
                self.send_notification(
                    subject=f"Ошибка распределения заявок - {timezone.now().strftime('%Y-%m-%d %H:%M')}",
                    message=f"Произошла ошибка при распределении заявок:\n\n{error_msg}\n\nПроверьте настройки отделов и адреса заявок.",
                    success=False
                )

            raise  # Передаем ошибку дальше для django-cron

    def send_notification(self, subject: str, message: str, success: bool = True):
        """Отправка email уведомлений"""
        if not self.notification_emails:
            return

        from django.core.mail import send_mail
        from django.conf import settings

        emails = [email.strip() for email in self.notification_emails.split('\n') if email.strip()]

        if emails:
            try:
                status_text = "УСПЕШНО" if success else "ОШИБКА"
                full_subject = f"[{status_text}] {subject}"

                send_mail(
                    subject=full_subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=emails,
                    fail_silently=True
                )
                logger.info(f"Уведомление о распределении отправлено на {len(emails)} адресов")
            except Exception as e:
                logger.error(f"Ошибка отправки уведомления о распределении: {e}")

    class Meta:
        verbose_name = "Задача распределения заявок"
        verbose_name_plural = "Задачи распределения заявок"


# =========================================================
# 3. МОДЕЛЬ ВОДИТЕЛЯ (DRIVER)
# =========================================================
class Driver(models.Model):
    # Добавлены blank=True, default='' для строковых полей
    fio = models.CharField("ФИО Водителя", max_length=255, blank=True, default='')
    car_model = models.CharField("Марка и модель авто", max_length=150, blank=True, default='')
    # license_number остается unique=True, но добавлен blank=True и default
    license_number = models.CharField("Номер ВУ", max_length=50, unique=True, blank=True, default='UNKNOWN_')

    def __str__(self):
        return f"{self.fio} ({self.car_model})" or f"Водитель #{self.pk}"

    class Meta:
        verbose_name = "Водитель"
        verbose_name_plural = "Водители"