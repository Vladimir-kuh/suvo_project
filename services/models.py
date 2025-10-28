from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
import re
import datetime

# =========================================================
# 0. МОДЕЛЬ СТРУКТУРИРОВАННОГО АДРЕСА ФИАС (FiasAddress)
# =========================================================
class FiasAddress(models.Model):
    """
    Модель для хранения структурированных адресов в формате ФИАС
    """

    # Полный адрес в текстовом формате для обратной совместимости
    address_string = models.CharField("Полный адрес", max_length=500, blank=True)

    # Структурированные компоненты адреса ФИАС (JSON)
    address_data = models.JSONField("Данные адреса ФИАС", default=dict, blank=True,
                                   help_text="Структурированные данные адреса в формате ФИАС")

    # Текстовые представления компонентов адреса (для удобства отображения)
    region_name = models.CharField("Регион", max_length=255, blank=True, null=True)
    area_name = models.CharField("Район", max_length=255, blank=True, null=True)
    city_name = models.CharField("Город", max_length=255, blank=True, null=True)
    settlement_name = models.CharField("Поселение", max_length=255, blank=True, null=True)
    street_name = models.CharField("Улица", max_length=255, blank=True, null=True)
    house_number = models.CharField("Дом", max_length=50, blank=True, null=True)
    building_number = models.CharField("Корпус", max_length=50, blank=True, null=True)
    apartment_number = models.CharField("Квартира", max_length=50, blank=True, null=True)

    # Уникальные идентификаторы ФИАС
    fias_id = models.CharField("ФИАС ID", max_length=36, blank=True, null=True,
                              help_text="Уникальный идентификатор адреса в ФИАС")
    kladr_id = models.CharField("КЛАДР ID", max_length=19, blank=True, null=True,
                               help_text="Код адреса в КЛАДР")

    # Детализация уровней ФИАС
    fias_level = models.IntegerField("Уровень детализации ФИАС", null=True, blank=True,
                                    help_text="Уровень детализации адреса (1-9)")

    # Компоненты адреса по уровням ФИАС
    region_fias_id = models.CharField("Регион ФИАС", max_length=36, blank=True, null=True)
    area_fias_id = models.CharField("Район ФИАС", max_length=36, blank=True, null=True)
    city_fias_id = models.CharField("Город ФИАС", max_length=36, blank=True, null=True)
    settlement_fias_id = models.CharField("Поселение ФИАС", max_length=36, blank=True, null=True)
    street_fias_id = models.CharField("Улица ФИАС", max_length=36, blank=True, null=True)
    house_fias_id = models.CharField("Дом ФИАС", max_length=36, blank=True, null=True)

    # Почтовый индекс
    postal_code = models.CharField("Почтовый индекс", max_length=6, blank=True, null=True)

    # Метаданные
    is_active = models.BooleanField("Активен", default=True)
    is_valid = models.BooleanField("Валиден", default=True,
                                  help_text="Пройден ли адрес проверку на корректность")
    last_verified = models.DateTimeField("Последняя проверка", null=True, blank=True,
                                        help_text="Время последней проверки адреса")

    # Координаты (если доступны)
    latitude = models.DecimalField("Широта", max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField("Долгота", max_digits=11, decimal_places=8, null=True, blank=True)

    def __str__(self):
        return self.address_string or f"Адрес ФИАС {self.fias_id}"

    def get_address_components(self):
        """Получить компоненты адреса в виде словаря"""
        return {
            'region': self.address_data.get('region', '') or self.region_name,
            'area': self.address_data.get('area', '') or self.area_name,
            'city': self.address_data.get('city', '') or self.city_name,
            'settlement': self.address_data.get('settlement', '') or self.settlement_name,
            'street': self.address_data.get('street', '') or self.street_name,
            'house': self.address_data.get('house', '') or self.house_number,
            'building': self.address_data.get('building', '') or self.building_number,
            'apartment': self.address_data.get('apartment', '') or self.apartment_number,
            'postal_code': self.postal_code
        }

    def get_hierarchy_levels(self):
        """Получить все уровни иерархии ФИАС"""
        return {
            'region': {
                'name': self.region_name,
                'fias_id': self.region_fias_id,
                'type': 'Регион'
            },
            'area': {
                'name': self.area_name,
                'fias_id': self.area_fias_id,
                'type': 'Район'
            },
            'city': {
                'name': self.city_name,
                'fias_id': self.city_fias_id,
                'type': 'Город'
            },
            'settlement': {
                'name': self.settlement_name,
                'fias_id': self.settlement_fias_id,
                'type': 'Поселение'
            },
            'street': {
                'name': self.street_name,
                'fias_id': self.street_fias_id,
                'type': 'Улица'
            },
            'house': {
                'name': self.house_number,
                'fias_id': self.house_fias_id,
                'type': 'Дом'
            },
            'building': {
                'name': self.building_number,
                'fias_id': '',  # ФИАС не всегда имеет отдельный ID для корпуса
                'type': 'Корпус'
            },
            'apartment': {
                'name': self.apartment_number,
                'fias_id': '',  # ФИАС не всегда имеет отдельный ID для квартиры
                'type': 'Квартира'
            }
        }

    def get_short_address(self):
        """Получить краткий формат адреса"""
        components = self.get_address_components()
        parts = []

        if components['region']:
            parts.append(components['region'])
        if components['city']:
            parts.append(components['city'])
        if components['street']:
            parts.append(components['street'])
        if components['house']:
            parts.append(f"д. {components['house']}")
        if components['building']:
            parts.append(f"корп. {components['building']}")
        if components['apartment']:
            parts.append(f"кв. {components['apartment']}")

        return ", ".join(parts)

    def update_address_string(self):
        """Обновить строковое представление адреса на основе структурированных данных"""
        self.address_string = self.get_short_address()
        return self.address_string

    def get_full_address(self):
        """Получить полный формат адреса с иерархией"""
        hierarchy = self.get_hierarchy_levels()
        parts = []

        for level_name, level_info in hierarchy.items():
            if level_info['name']:
                parts.append(f"{level_info['type']}: {level_info['name']}")
                if level_info['fias_id']:
                    parts[-1] += f" (ФИАС: {level_info['fias_id']})"

        return "\n".join(parts)

    def get_address_by_level(self, level):
        """Получить адрес по определенному уровню иерархии"""
        hierarchy = self.get_hierarchy_levels()
        return hierarchy.get(level, {}).get('name', '')

    def update_from_address_data(self):
        """Обновить текстовые поля из структурированных данных"""
        if self.address_data:
            self.region_name = self.address_data.get('region', '')
            self.area_name = self.address_data.get('area', '')
            self.city_name = self.address_data.get('city', '')
            self.settlement_name = self.address_data.get('settlement', '')
            self.street_name = self.address_data.get('street', '')
            self.house_number = self.address_data.get('house', '')
            self.building_number = self.address_data.get('building', '')
            self.apartment_number = self.address_data.get('apartment', '')

    def save(self, *args, **kwargs):
        """Переопределенный save для автоматического обновления текстовых полей"""
        self.update_from_address_data()
        super().save(*args, **kwargs)

    def clean(self):
        """Валидация данных адреса ФИАС"""
        super().clean()

        # Валидация ФИАС ID
        if self.fias_id and not self._validate_fias_id_format(self.fias_id):
            raise ValidationError({
                'fias_id': 'Некорректный формат ФИАС ID. Должен быть UUID формата.'
            })

        # Валидация КЛАДР ID
        if self.kladr_id and not self._validate_kladr_id_format(self.kladr_id):
            raise ValidationError({
                'kladr_id': 'Некорректный формат КЛАДР ID.'
            })

        # Валидация почтового индекса
        if self.postal_code and not self._validate_postal_code(self.postal_code):
            raise ValidationError({
                'postal_code': 'Некорректный почтовый индекс. Должен состоять из 6 цифр.'
            })

        # Валидация координат
        if self.latitude and not self._validate_coordinate(self.latitude, 'latitude'):
            raise ValidationError({
                'latitude': 'Некорректная широта. Должна быть в диапазоне от -90 до 90.'
            })

        if self.longitude and not self._validate_coordinate(self.longitude, 'longitude'):
            raise ValidationError({
                'longitude': 'Некорректная долгота. Должна быть в диапазоне от -180 до 180.'
            })

        # Валидация уровня ФИАС
        if self.fias_level is not None and not (1 <= self.fias_level <= 9):
            raise ValidationError({
                'fias_level': 'Уровень ФИАС должен быть в диапазоне от 1 до 9.'
            })

    def _validate_fias_id_format(self, fias_id):
        """Проверка формата ФИАС ID (UUID)"""
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        return bool(re.match(uuid_pattern, fias_id.lower()))

    def _validate_kladr_id_format(self, kladr_id):
        """Проверка формата КЛАДР ID"""
        # КЛАДР формат: XX00000000000 или XX0000000000000
        kladr_pattern = r'^[A-Z]{2}\d{11,13}$'
        return bool(re.match(kladr_pattern, kladr_id.upper()))

    def _validate_postal_code(self, postal_code):
        """Проверка почтового индекса"""
        return postal_code.isdigit() and len(postal_code) == 6

    def _validate_coordinate(self, coordinate, coord_type):
        """Проверка координат"""
        try:
            coord_value = float(coordinate)
            if coord_type == 'latitude':
                return -90 <= coord_value <= 90
            elif coord_type == 'longitude':
                return -180 <= coord_value <= 180
        except (ValueError, TypeError):
            return False

    class Meta:
        verbose_name = "Адрес ФИАС"
        verbose_name_plural = "Адреса ФИАС"
        indexes = [
            models.Index(fields=['fias_id']),
            models.Index(fields=['kladr_id']),
            models.Index(fields=['postal_code']),
        ]


# =========================================================
# 2. МОДЕЛЬ КЛИЕНТА (Client)
# =========================================================
class Client(models.Model):
    fio = models.CharField("Заявитель", max_length=255)
    phone = models.CharField("Контактный телефон", max_length=20, unique=True)
    has_benefit = models.BooleanField("Наличие льготы на выезд", default=False)
    benefit_type = models.ForeignKey('BenefitType', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Тип льготы")

    def __str__(self):
        return self.fio

    class Meta:
        verbose_name = "Клиент"
        verbose_name_plural = "Клиенты"


# =========================================================
# 3. СПРАВОЧНИК ТИПОВ ЛЬГОТ (BenefitType)
# =========================================================
class BenefitType(models.Model):
    name = models.CharField("Название льготы", max_length=100, unique=True)
    description = models.TextField("Описание льготы", blank=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Тип льготы"
        verbose_name_plural = "Типы льгот"


# =========================================================
# 5. НАСТРОЙКИ РАСПИСАНИЯ ВЫЕЗДОВ (AvailabilityGroup)
# =========================================================
class AvailabilityGroup(models.Model):
    """
    Настройки расписания выездов для объединения отделов с общими или индивидуальными правилами.
    Поддерживает два типа групп: shared (общие слоты) и individual (индивидуальные слоты).
    """

    GROUP_TYPES = [
        ('SHARED', 'Общие слоты для всех подразделений'),
        ('INDIVIDUAL', 'Индивидуальные слоты для каждого подразделения'),
    ]

    name = models.CharField("Название группы", max_length=100, unique=True,
                           help_text="Уникальное название группы настроек")
    description = models.TextField("Описание", blank=True,
                                  help_text="Описание назначения группы")

    # Тип группы
    group_type = models.CharField(
        "Тип группы",
        max_length=20,
        choices=GROUP_TYPES,
        default='INDIVIDUAL',
        help_text="Тип использования слотов: общие или индивидуальные"
    )

    # Отделы в группе
    departments = models.ManyToManyField(
        'personnel.Department',
        blank=True,
        verbose_name="Подразделения",
        help_text="Отделы, входящие в эту группу настроек",
        related_name='availability_groups'
    )

    is_active = models.BooleanField("Активна", default=True,
                                   help_text="Включить/выключить группу настроек")

    # Настройки расписания (общие для группы)
    booking_open_days = models.PositiveIntegerField(
        "Дни открытия бронирования",
        default=1,
        help_text="За сколько дней открывается бронирование"
    )

    max_requests_per_day = models.PositiveIntegerField(
        "Максимум заявок в день",
        default=10,
        help_text="Максимальное количество заявок на один день"
    )

    # Время обслуживания в минутах
    service_duration_minutes = models.PositiveIntegerField(
        "Время обслуживания (мин)",
        default=60,
        help_text="Длительность одного обслуживания в минутах"
    )

    # Расписание слотов (JSON: [{"start": "09:00", "end": "10:00"}, ...])
    time_slots = models.JSONField(
        "Временные слоты",
        default=list,
        help_text='[{"start": "09:00", "end": "10:00"}, {"start": "10:00", "end": "11:00"}, ...]'
    )

    # Расписание по дням с индивидуальными слотами (JSON)
    daily_schedule = models.JSONField(
        "Расписание по дням с индивидуальными слотами",
        default=dict,
        help_text='{"monday": [{"start": "09:00", "end": "10:00"}], "tuesday": [{"start": "11:00", "end": "12:00"}], ...}'
    )

    # Повторяющиеся расписания (JSON: {"monday": true, "tuesday": false, ...})
    weekly_schedule = models.JSONField(
        "Расписание по дням недели",
        default=dict,
        help_text='{"monday": true, "tuesday": false, "wednesday": true, ...}'
    )

    # Специфические даты (JSON: [{"date": "2025-01-01", "available": false}, ...])
    specific_dates = models.JSONField(
        "Специфические даты",
        default=list,
        help_text='[{"date": "2025-01-01", "available": false, "reason": "Новый год"}, ...]'
    )

    # Ежемесячные паттерны (JSON: [{"day": 1, "available": true}, ...])
    monthly_pattern = models.JSONField(
        "Ежемесячный паттерн",
        default=list,
        help_text='[{"day": 1, "available": true}, {"day": 15, "available": true}, ...]'
    )

    def __str__(self):
        count = self.departments.count()
        type_display = "Общие" if self.group_type == 'SHARED' else "Индивидуальные"
        return f"{self.name} ({type_display}, {count} отделов)"

    def get_department_names(self):
        """Получить список названий отделов в группе"""
        return list(self.departments.values_list('name', flat=True))

    def is_date_available(self, date):
        """
        Проверяет доступность даты для группы

        Args:
            date (date): Дата для проверки

        Returns:
            dict: {'available': bool, 'reason': str}
        """
        from datetime import datetime

        # Проверяем специфические даты
        date_str = date.strftime('%Y-%m-%d')
        for specific_date in self.specific_dates:
            if specific_date.get('date') == date_str:
                return {
                    'available': specific_date.get('available', True),
                    'reason': specific_date.get('reason', ''),
                }

        # Проверяем ежемесячный паттерн
        for pattern in self.monthly_pattern:
            if pattern.get('day') == date.day:
                return {
                    'available': pattern.get('available', True),
                    'reason': pattern.get('reason', ''),
                }

        # Проверяем день недели
        weekday_names = {
            0: 'monday', 1: 'tuesday', 2: 'wednesday', 3: 'thursday',
            4: 'friday', 5: 'saturday', 6: 'sunday'
        }
        weekday_name = weekday_names[date.weekday()]
        is_weekday_available = self.weekly_schedule.get(weekday_name, False)

        return {
            'available': is_weekday_available,
            'reason': f'{"Доступно" if is_weekday_available else "Недоступно"} в {weekday_name}',
        }

    def get_available_slots_for_date(self, date):
        """
        Получить доступные слоты для даты с учетом индивидуального расписания по дням

        Args:
            date (date): Дата

        Returns:
            list: Список доступных слотов
        """
        if not self.is_date_available(date)['available']:
            return []

        # Определяем день недели
        weekday_names = {
            0: 'monday', 1: 'tuesday', 2: 'wednesday', 3: 'thursday',
            4: 'friday', 5: 'saturday', 6: 'sunday'
        }
        weekday_name = weekday_names[date.weekday()]

        # Проверяем индивидуальное расписание по дням
        if self.daily_schedule and weekday_name in self.daily_schedule:
            # Используем индивидуальные слоты для этого дня
            day_slots = self.daily_schedule[weekday_name]
            available_slots = []
            for slot in day_slots:
                slot_start = slot.get('start')
                slot_end = slot.get('end')
                if slot_start and slot_end:
                    available_slots.append({
                        'start': slot_start,
                        'end': slot_end,
                        'duration_minutes': self.service_duration_minutes
                    })
            return available_slots
        else:
            # Используем общие слоты для всех дней
            available_slots = []
            for slot in self.time_slots:
                slot_start = slot.get('start')
                slot_end = slot.get('end')
                if slot_start and slot_end:
                    available_slots.append({
                        'start': slot_start,
                        'end': slot_end,
                        'duration_minutes': self.service_duration_minutes
                    })
            return available_slots

    def check_slot_conflict(self, date, start_time, end_time, exclude_request_id=None):
        """
        Проверить конфликт слота в зависимости от типа группы

        Args:
            date (date): Дата
            start_time (time): Время начала
            end_time (time): Время окончания
            exclude_request_id (int): ID заявки для исключения

        Returns:
            dict: {'conflict': bool, 'reason': str, 'conflicting_departments': list}
        """
        if self.group_type == 'SHARED':
            # Для общих слотов - проверяем всю группу
            return self._check_shared_slot_conflict(date, start_time, end_time, exclude_request_id)
        else:
            # Для индивидуальных слотов - проверка не нужна на уровне группы
            return {
                'conflict': False,
                'reason': 'Индивидуальные слоты - проверка на уровне отдела',
                'conflicting_departments': []
            }

    def _check_shared_slot_conflict(self, date, start_time, end_time, exclude_request_id=None):
        """
        Проверить конфликт для общих слотов группы
        """
        from django.db.models import Q

        # Получаем все бронирования в группе на эту дату и время
        bookings_query = DateBooking.objects.filter(
            booking_date=date,
            service_request__responsible_dept__in=self.departments.all(),
            status__in=['PENDING', 'CONFIRMED']
        ).filter(
            Q(booking_time__gte=start_time, booking_time__lt=end_time) |
            Q(booking_time__lt=start_time, booking_time__gte=start_time)
        )

        if exclude_request_id:
            bookings_query = bookings_query.exclude(service_request_id=exclude_request_id)

        conflicting_bookings = bookings_query.select_related('service_request__responsible_dept')

        if conflicting_bookings.exists():
            conflicting_depts = list(conflicting_bookings.values_list(
                'service_request__responsible_dept__name', flat=True
            ).distinct())
            return {
                'conflict': True,
                'reason': f'Время уже занято в отделах группы: {", ".join(conflicting_depts)}',
                'conflicting_departments': conflicting_depts
            }

        return {
            'conflict': False,
            'reason': 'Слот доступен',
            'conflicting_departments': []
        }

    class Meta:
        verbose_name = "Настройка расписания выездов"
        verbose_name_plural = "Настройки расписания выездов"




# =========================================================
# 7. ИСКЛЮЧЕНИЯ ДОСТУПНОСТИ (AvailabilityException)
# =========================================================
class AvailabilityException(models.Model):
    """
    Исключения расписания - праздники, нерабочие дни, блокировки времени и т.д.
    Поддерживает применение к группам, отделам или глобально.
    """

    EXCEPTION_TYPES = [
        ('HOLIDAY', 'Праздник'),
        ('NON_WORKING', 'Нерабочий день'),
        ('MAINTENANCE', 'Техническое обслуживание'),
        ('TIME_BLOCK', 'Блокировка времени'),
        ('OTHER', 'Другое'),
    ]

    title = models.CharField("Название", max_length=200, help_text="Название исключения")
    exception_type = models.CharField(
        "Тип исключения",
        max_length=20,
        choices=EXCEPTION_TYPES,
        default='HOLIDAY'
    )

    # Период исключения
    start_date = models.DateField("Дата начала")
    end_date = models.DateField("Дата окончания", null=True, blank=True,
                                help_text="Если не указана, исключение действует только на start_date")

    # Время блокировки (для TIME_BLOCK)
    start_time = models.TimeField("Время начала", null=True, blank=True,
                                 help_text="Время начала блокировки (для блокировки времени)")
    end_time = models.TimeField("Время окончания", null=True, blank=True,
                               help_text="Время окончания блокировки (для блокировки времени)")

    # Связанные группы (новое поле)
    availability_groups = models.ManyToManyField(
        AvailabilityGroup,
        blank=True,
        verbose_name="Группы доступности",
        help_text="Группы, к которым применяется исключение",
        related_name='exceptions'
    )

    # Связанные подразделения (если None - применяется ко всем)
    departments = models.ManyToManyField(
        'personnel.Department',
        blank=True,
        verbose_name="Подразделения",
        help_text="Если не выбраны группы и отделы, исключение применяется ко всем",
        related_name='availability_exceptions'
    )

    # Описание и причина
    description = models.TextField("Описание", blank=True)
    is_active = models.BooleanField("Активно", default=True)

    def __str__(self):
        date_range = f"{self.start_date}"
        if self.end_date and self.end_date != self.start_date:
            date_range += f" - {self.end_date}"
        if self.start_time and self.end_time:
            date_range += f" {self.start_time}-{self.end_time}"
        return f"{self.title} ({date_range})"

    def affects_department(self, department):
        """
        Проверяет, применяется ли исключение к указанному подразделению

        Args:
            department (Department): Подразделение для проверки

        Returns:
            bool: True если исключение применяется
        """
        if not self.is_active:
            return False

        # Проверяем группы
        for group in self.availability_groups.all():
            if group.departments.filter(id=department.id).exists():
                return True

        # Проверяем индивидуальные отделы
        if self.departments.filter(id=department.id).exists():
            return True

        # Если ничего не указано, применяется ко всем
        if not self.availability_groups.exists() and not self.departments.exists():
            return True

        return False

    def affects_group(self, group):
        """
        Проверяет, применяется ли исключение к указанной группе

        Args:
            group (AvailabilityGroup): Группа для проверки

        Returns:
            bool: True если исключение применяется
        """
        if not self.is_active:
            return False

        # Проверяем прямое указание группы
        if self.availability_groups.filter(id=group.id).exists():
            return True

        # Если ничего не указано, применяется ко всем
        if not self.availability_groups.exists() and not self.departments.exists():
            return True

        return False

    class Meta:
        verbose_name = "Исключение доступности"
        verbose_name_plural = "Исключения доступности"
        ordering = ['start_date', 'start_time']


# =========================================================
# 8. БРОНИРОВАНИЕ ДАТЫ И ВРЕМЕНИ (DateBooking)
# =========================================================
class DateBooking(models.Model):
    """
    Бронирование конкретной даты и времени для выезда
    """

    BOOKING_STATUS = [
        ('PENDING', 'Ожидает подтверждения'),
        ('CONFIRMED', 'Подтверждено'),
        ('CANCELLED', 'Отменено'),
        ('COMPLETED', 'Выполнено'),
    ]

    # Связь с заявкой (строка для избежания ошибки импорта)
    service_request = models.OneToOneField(
        'ServiceRequest',
        on_delete=models.CASCADE,
        verbose_name="Заявка",
        related_name='booking'
    )

    # Дата и время бронирования
    booking_date = models.DateField("Дата бронирования")
    booking_time = models.TimeField("Время бронирования")

    # Статус бронирования
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=BOOKING_STATUS,
        default='PENDING'
    )

    # Ответственный за подтверждение
    approved_by = models.ForeignKey(
        'personnel.Employee',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Подтверждено сотрудником",
        related_name='approved_bookings'
    )

    # Время создания и изменения
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    # Комментарии
    notes = models.TextField("Примечания", blank=True)

    def __str__(self):
        return f"Бронирование {self.booking_date} {self.booking_time} - {self.service_request}"

    def can_be_cancelled(self):
        """Проверяет, можно ли отменить бронирование"""
        return self.status in ['PENDING', 'CONFIRMED']

    def can_be_confirmed(self):
        """Проверяет, можно ли подтвердить бронирование"""
        return self.status == 'PENDING'

    class Meta:
        verbose_name = "Бронирование даты"
        verbose_name_plural = "Бронирования дат"
        ordering = ['booking_date', 'booking_time']
        unique_together = ['booking_date', 'booking_time']  # Одно время - одна заявка


# =========================================================
# 9. ОСНОВНАЯ МОДЕЛЬ ЗАЯВКИ (ServiceRequest) С ИНТЕГРАЦИЕЙ ФИАС
# =========================================================
class ServiceRequest(models.Model):
    # --- Поля Заявки и Клиента ---
    date_created = models.DateTimeField("Дата поступления заявки", auto_now_add=True)

    # Поля для заявителя
    applicant_name = models.CharField("ФИО заявителя", max_length=255)
    applicant_phone = models.CharField("Телефон заявителя", max_length=20)

    service_name = models.CharField("Наименование услуги", max_length=100)
    
    # Связь с подразделением
    department = models.ForeignKey(
        'personnel.Department',
        on_delete=models.CASCADE,
        verbose_name="Подразделение",
        help_text="Подразделение, в которое производится запись",
        null=True # Разрешаем null, чтобы избежать проблем с существующими данными
    )

    # Время обслуживания и время начала/окончания
    service_time = models.IntegerField("Время обслуживания (мин)", default=60)
    start_time = models.DateTimeField("Время начала записи", null=True)
    end_time = models.DateTimeField("Время окончания записи", null=True)

    # --- Адреса с поддержкой ФИАС ---
    service_address = models.CharField("Адрес выездного обслуживания (строка)", max_length=255, blank=True)

    # Структурированный адрес ФИАС
    service_address_fias_data = models.JSONField("Полный адрес ФИАС", default=dict, blank=True,
                                               help_text="Структурированные данные адреса в формате ФИАС")

    # Ссылка на детальный адрес ФИАС
    fias_address = models.ForeignKey(FiasAddress, on_delete=models.SET_NULL, null=True, blank=True,
                                   verbose_name="Структурированный адрес ФИАС",
                                   help_text="Ссылка на детальную информацию об адресе")

    # --- Логистика и Планирование ---
    from personnel.models import Employee, Driver

    # --- Исполнители ---
    assigned_employee = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='service_requests_as_employee',
        verbose_name='Назначенный сотрудник'
    )
    need_car = models.BooleanField("Потребность в автомобиле", default=False)
    assigned_driver = models.ForeignKey(
        Driver,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='service_requests_as_driver',
        verbose_name='Назначенный водитель'
    )

    # --- Финансы и Статус ---
    is_paid_visit = models.BooleanField("Платный выезд", default=True)
    benefit_type = models.ForeignKey(BenefitType, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Тип льготы")

    # Статус заявки
    STATUS_CHOICES = [
        ('NEW', 'Новая'), ('ASSIGNED', 'Назначена'),
        ('IN_WORK', 'В работе (Выезд)'), ('DONE', 'Выполнена'),
        ('CANCELLED', 'Отменена')
    ]
    status = models.CharField("Статус", max_length=10, choices=STATUS_CHOICES, default='NEW')

    # Оплата
    payment_date = models.DateField("Дата оплаты", null=True, blank=True)
    payment_details = models.CharField("Реквизиты документа об оплате", max_length=150, blank=True)
    comments = models.TextField("Дополнительные комментарии", blank=True)

    def __str__(self):
        return f"Заявка №{self.id} от {self.date_created.strftime('%Y-%m-%d')}"

    def get_address_string(self):
        """Получить строковое представление адреса"""
        if self.fias_address:
            return self.fias_address.get_short_address()
        elif self.service_address:
            return self.service_address
        return ""

    def get_address_components(self):
        """Получить компоненты адреса из заявки"""
        if self.fias_address:
            return self.fias_address.get_address_components()
        elif self.service_address_fias_data:
            return self.service_address_fias_data
        else:
            return {}

    def get_address_hierarchy(self):
        """Получить иерархию адреса из заявки"""
        if self.fias_address:
            return self.fias_address.get_hierarchy_levels()
        else:
            return {}

    def get_city_for_distribution(self):
        """Получить город для распределения по отделам"""
        components = self.get_address_components()
        return components.get('city', '')

    def get_street_for_distribution(self):
        """Получить улицу для распределения по отделам"""
        components = self.get_address_components()
        return components.get('street', '')

    def get_available_dates(self):
        """Получить доступные даты для бронирования"""
        if not self.responsible_dept or not hasattr(self.responsible_dept, 'availability_settings'):
            return []

        availability_settings = self.responsible_dept.availability_settings
        if not availability_settings.is_active:
            return []

        from datetime import date, timedelta
        start_date = date.today() + timedelta(days=availability_settings.booking_open_days)
        end_date = start_date + timedelta(days=30)  # Показываем на месяц вперед

        return availability_settings.get_available_dates(start_date, end_date)

    def can_book_date(self, booking_date, booking_time=None):
        """Проверить возможность бронирования даты и времени с учетом общих групп настроек"""
        if not self.responsible_dept or not hasattr(self.responsible_dept, 'availability_settings'):
            return {'available': False, 'reason': 'Нет настроек доступности для подразделения'}

        availability_settings = self.responsible_dept.availability_settings

        # Проверяем доступность даты
        date_check = availability_settings.is_date_available(booking_date)
        if not date_check['available']:
            return date_check

        # Проверяем глобальную доступность даты (учитывает общие группы)
        global_check = availability_settings._check_global_availability(booking_date)
        if not global_check['available']:
            return global_check

        # Проверяем время бронирования
        if booking_time:
            # Проверяем диапазон времени
            if booking_time < availability_settings.booking_start_time or booking_time > availability_settings.booking_end_time:
                return {
                    'available': False,
                    'reason': f'Время {booking_time} вне диапазона бронирования '
                             f'({availability_settings.booking_start_time}-{availability_settings.booking_end_time})'
                }

            # Проверяем конфликт слотов между подразделениями (учитывает общие группы)
            conflict_check = availability_settings.check_slot_conflict(booking_date, booking_time, exclude_request_id=self.id)
            if conflict_check['conflict']:
                return {
                    'available': False,
                    'reason': conflict_check['reason'],
                    'conflicting_departments': conflict_check['conflicting_departments']
                }

        # Проверяем количество существующих бронирований с учетом общих групп
        if availability_settings.shared_group:
            # Для отделов в общей группе считаем бронирования всей группы
            group_departments = AvailabilitySettings.objects.filter(
                shared_group=availability_settings.shared_group
            ).values_list('department_id', flat=True)

            group_bookings = DateBooking.objects.filter(
                booking_date=booking_date,
                service_request__responsible_dept_id__in=group_departments,
                status__in=['PENDING', 'CONFIRMED']
            ).count()

            max_requests = availability_settings.max_concurrent_bookings
            current_bookings = group_bookings
        else:
            # Индивидуальные настройки отдела
            dept_bookings = DateBooking.objects.filter(
                booking_date=booking_date,
                service_request__responsible_dept=self.responsible_dept,
                status__in=['PENDING', 'CONFIRMED']
            ).count()

            max_requests = date_check['max_requests']
            current_bookings = dept_bookings

        if current_bookings >= max_requests:
            group_info = f' для группы "{availability_settings.shared_group}"' if availability_settings.shared_group else ' для подразделения'
            return {
                'available': False,
                'reason': f'Превышен лимит бронирований{group_info} на дату {booking_date} '
                         f'({current_bookings}/{max_requests})'
            }

        return {'available': True, 'reason': 'Доступно для бронирования'}

    def update_address_from_fias(self):
        """Обновить строковый адрес на основе данных ФИАС"""
        if self.fias_address:
            self.service_address = self.fias_address.get_short_address()
            if self.fias_address.fias_id:
                self.service_address_fias = self.fias_address.fias_id
            if self.fias_address.address_data:
                self.service_address_fias_data = self.fias_address.address_data

    def sync_fias_data(self):
        """Синхронизировать данные ФИАС между полями заявки"""
        if self.fias_address:
            self.service_address_fias = self.fias_address.fias_id
            self.service_address_fias_data = self.fias_address.address_data
            if not self.service_address:
                self.service_address = self.fias_address.get_short_address()

    def clean(self):
        """Валидация данных заявки"""
        super().clean()

        # Валидация адреса - должен быть заполнен либо строковый адрес, либо структурированный
        if not self.service_address and not self.fias_address and not self.service_address_fias_data:
            raise ValidationError({
                'service_address': 'Необходимо указать адрес обслуживания.'
            })

        # Валидация ФИАС кода если он указан
        if self.fias_address and self.fias_address.fias_id and not self._validate_fias_id_format(self.fias_address.fias_id):
            raise ValidationError({
                'fias_address': 'Некорректный формат ФИАС ID адреса.'
            })

        # Валидация структурированных данных ФИАС
        if self.service_address_fias_data and not self._validate_fias_data_structure(self.service_address_fias_data):
            raise ValidationError({
                'service_address_fias_data': 'Некорректная структура данных ФИАС адреса.'
            })

        # Валидация ссылки на структурированный адрес
        if self.fias_address and not self.fias_address.is_valid:
            raise ValidationError({
                'fias_address': 'Выбранный адрес ФИАС не является валидным.'
            })

    def _validate_fias_id_format(self, fias_id):
        """Проверка формата ФИАС ID (UUID)"""
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        return bool(re.match(uuid_pattern, fias_id.lower()))

    def _validate_fias_data_structure(self, fias_data):
        """Проверка структуры данных ФИАС"""
        if not isinstance(fias_data, dict):
            return False

        # Проверяем наличие обязательных компонентов
        required_components = ['region', 'city']
        return any(component in fias_data for component in required_components)

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"
