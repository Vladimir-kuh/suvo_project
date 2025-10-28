# services/admin.py

from django.contrib import admin
from .models import Client, ServiceRequest, FiasAddress, BenefitType, AvailabilityException, DateBooking, AvailabilityGroup
from .forms import AvailabilityGroupAdminForm, AvailabilityExceptionForm, ServiceRequestAdminForm


# Настройка отображения Клиентов
@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('fio', 'phone', 'has_benefit')
    search_fields = ('fio', 'phone')


# Настройка отображения Заявок
@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    form = ServiceRequestAdminForm
    # Отображаемые столбцы в общем списке
    list_display = (
        'id', 'status', 'date_created', 'applicant_name', 'applicant_phone', 'service_name', 'department',
        'start_time', 'end_time', 'service_time'
    )
    # Фильтрация (слева)
    list_filter = (
        'status', 'date_created', 'department',
    )
    # Поиск
    search_fields = (
        'applicant_name', 'applicant_phone', 'service_name', 'department__name'
    )
    # Поля только для чтения после создания
    readonly_fields = ('date_created',)

    # Поля для быстрого выбора связанных объектов
    raw_id_fields = ('department', 'assigned_employee', 'assigned_driver')

    # Организация полей в форме редактирования
    fieldsets = (
        ('Основные данные', {
            'fields': ('applicant_name', 'applicant_phone', 'department', 'service_name', 'status')
        }),
        ('Время', {
            'fields': ('service_time', 'start_time', 'end_time')
        }),
        ('Адрес', {
            'fields': ('service_address', 'fias_address', 'service_address_fias_data'),
            'classes': ('collapse',)
        }),
        ('Исполнители и Транспорт', {
            'fields': ('assigned_employee', 'need_car', 'assigned_driver')
        }),
        ('Финансы', {
            'fields': ('payment_date', 'payment_details')
        }),
    )


    class Media:
        css = {
            'all': ('https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/css/select2.min.css',)
        }
        js = ('https://code.jquery.com/jquery-3.6.0.min.js',
              'https://cdn.jsdelivr.net/npm/select2@4.1.0-rc.0/dist/js/select2.min.js',
              'js/admin_custom.js')


# Настройка отображения адресов ФИАС
@admin.register(FiasAddress)
class FiasAddressAdmin(admin.ModelAdmin):
    # Отображаемые столбцы в общем списке
    list_display = (
        'id', 'address_string', 'fias_id', 'region_name', 'city_name',
        'street_name', 'house_number', 'building_number', 'apartment_number',
        'postal_code', 'is_valid', 'last_verified'
    )

    # Фильтрация
    list_filter = (
        'is_valid', 'is_active', 'fias_level', 'last_verified',
        'region_name', 'city_name'
    )

    # Поиск
    search_fields = (
        'address_string', 'fias_id', 'kladr_id',
        'region_name', 'city_name', 'street_name'
    )

    # Поля только для чтения
    readonly_fields = (
        'fias_id', 'kladr_id', 'fias_level', 'latitude', 'longitude',
        'last_verified', 'get_full_hierarchy'
    )

    # Организация полей в форме редактирования
    fieldsets = (
        ('Основная информация', {
            'fields': ('address_string', 'address_data', 'is_valid')
        }),
        ('Идентификаторы ФИАС', {
            'fields': ('fias_id', 'kladr_id', 'fias_level'),
            'classes': ('collapse',)
        }),
        ('Регион и район', {
            'fields': (
                ('region_name', 'region_fias_id'),
                ('area_name', 'area_fias_id')
            ),
            'classes': ('collapse',)
        }),
        ('Город и поселение', {
            'fields': (
                ('city_name', 'city_fias_id'),
                ('settlement_name', 'settlement_fias_id')
            ),
            'classes': ('collapse',)
        }),
        ('Улица и дом', {
            'fields': (
                ('street_name', 'street_fias_id'),
                ('house_number', 'house_fias_id')
            ),
            'classes': ('collapse',)
        }),
        ('Помещение', {
            'fields': (
                ('building_number', 'apartment_number')
            ),
            'classes': ('collapse',)
        }),
        ('Координаты и почта', {
            'fields': (
                ('postal_code', 'latitude', 'longitude')
            ),
            'classes': ('collapse',)
        }),
        ('Системная информация', {
            'fields': ('is_active', 'last_verified', 'get_full_hierarchy'),
            'classes': ('collapse',)
        }),
    )

    def get_full_hierarchy(self, obj):
        """Отображение полной иерархии адреса"""
        if obj:
            return obj.get_full_address().replace('\n', '<br>')
        return ''
    get_full_hierarchy.short_description = 'Полная иерархия ФИАС'
    get_full_hierarchy.allow_tags = True

    def get_queryset(self, request):
        """Оптимизированный запрос с выборкой связанных данных"""
        return super().get_queryset(request).select_related()


# Настройка отображения типов льгот
@admin.register(BenefitType)
class BenefitTypeAdmin(admin.ModelAdmin):
    # Отображаемые столбцы в общем списке
    list_display = ('name', 'description')

    # Поиск
    search_fields = ('name', 'description')

    # Сортировка по умолчанию
    ordering = ('name',)

    # Организация полей в форме редактирования
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'description')
        }),
    )

    def get_queryset(self, request):
        """Оптимизированный запрос"""
        return super().get_queryset(request)


# =========================================================
# РАЗДЕЛ РАСПИСАНИЕ
# =========================================================

# Настройка отображения настроек расписания выездов
@admin.register(AvailabilityGroup)
class AvailabilityGroupAdmin(admin.ModelAdmin):
    form = AvailabilityGroupAdminForm
    change_form_template = 'services/admin_availability_group_change_form.html'

    # Отображаемые столбцы в общем списке
    list_display = ('name', 'group_type', 'is_active', 'get_departments_count', 'booking_open_days', 'max_requests_per_day')

    # Фильтрация
    list_filter = ('is_active', 'group_type')

    # Поиск
    search_fields = ('name', 'description')

    # Организация полей в форме редактирования
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'description', 'is_active')
        }),
        ('Тип группы и подразделения', {
            'fields': ('group_type_choice', 'selected_departments'),
            'description': 'Выберите тип группы и подразделения для неё'
        }),
        ('Расписание и ограничения', {
            'fields': ('booking_open_days', 'max_requests_per_day', 'service_duration_minutes'),
            'description': 'Общие настройки для группы'
        }),
        ('Индивидуальное расписание по дням', {
            'fields': ('daily_schedule_text',),
            'description': 'Настройте индивидуальные временные слоты для каждого дня недели',
            'classes': ('collapse',)  # Скрываем поле, так как используем кастомный интерфейс
        }),
        ('Специфические даты', {
            'fields': ('specific_dates_text',),
            'description': 'Укажите даты с диапазонами времени и комментариями',
            'classes': ('collapse',)  # Скрываем поле, так как используем кастомный интерфейс
        }),
    )

    def save_model(self, request, obj, form, change):
        """Переопределение сохранения для корректной работы с формой"""
        # Сначала сохраняем объект через форму
        form.save()
        # Обновляем связанные данные
        obj.departments.set(form.cleaned_data['selected_departments'])
        obj.save()

    def get_departments_count(self, obj):
        """Количество подразделений в группе"""
        count = obj.departments.count()
        return f"{count} подразделени{'е' if count == 1 else 'й'}"

    get_departments_count.short_description = 'Подразделений'




# Настройка отображения исключений расписания
@admin.register(AvailabilityException)
class AvailabilityExceptionAdmin(admin.ModelAdmin):
    form = AvailabilityExceptionForm
    # Отображаемые столбцы в общем списке
    list_display = (
        'title', 'exception_type', 'start_date', 'end_date',
        'start_time', 'end_time', 'is_active', 'get_targets_count'
    )

    # Фильтрация
    list_filter = ('exception_type', 'is_active', 'start_date')

    # Поиск
    search_fields = ('title', 'description')

    # Поля для быстрого выбора
    filter_horizontal = ('availability_groups', 'departments')

    # Организация полей в форме редактирования
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'exception_type', 'is_active')
        }),
        ('Период действия', {
            'fields': ('start_date', 'end_date')
        }),
        ('Время действия', {
            'fields': ('start_time', 'end_time'),
            'description': 'Укажите время для блокировки конкретных часов'
        }),
        ('Применение', {
            'fields': ('availability_groups', 'departments'),
            'description': 'Выберите группы или индивидуальные отделы. Если ничего не выбрано - применяется ко всем.'
        }),
        ('Описание', {
            'fields': ('description',),
            'classes': ('collapse',)
        }),
    )

    def get_targets_count(self, obj):
        """Количество связанных целей (групп + отделов)"""
        groups_count = obj.availability_groups.count()
        depts_count = obj.departments.count()

        if groups_count == 0 and depts_count == 0:
            return "Все"

        parts = []
        if groups_count > 0:
            parts.append(f"{groups_count} групп{'а' if groups_count == 1 else ''}")
        if depts_count > 0:
            parts.append(f"{depts_count} отдел{'ов' if depts_count != 1 else ''}")

        return ", ".join(parts)

    get_targets_count.short_description = 'Применяется к'


# Настройка отображения бронирований
@admin.register(DateBooking)
class DateBookingAdmin(admin.ModelAdmin):
    # Отображаемые столбцы в общем списке
    list_display = (
        'service_request', 'booking_date', 'booking_time',
        'status', 'approved_by', 'created_at'
    )

    # Фильтрация
    list_filter = ('status', 'booking_date', 'approved_by')

    # Поиск
    search_fields = (
        'service_request__client__fio',
        'service_request__service_name',
        'approved_by__fio'
    )

    # Поля только для чтения
    readonly_fields = ('created_at', 'updated_at')

    # Поля для быстрого выбора
    raw_id_fields = ('service_request', 'approved_by')

    # Организация полей в форме редактирования
    fieldsets = (
        ('Бронирование', {
            'fields': ('service_request', 'booking_date', 'booking_time')
        }),
        ('Статус и подтверждение', {
            'fields': ('status', 'approved_by')
        }),
        ('Дополнительно', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Системная информация', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    # Действия для списка
    actions = ['confirm_bookings', 'cancel_bookings']

    def confirm_bookings(self, request, queryset):
        """Подтвердить выбранные бронирования"""
        updated = queryset.filter(status='PENDING').update(status='CONFIRMED')
        self.message_user(request, f"Подтверждено {updated} бронирований")

    confirm_bookings.short_description = "Подтвердить бронирования"

    def cancel_bookings(self, request, queryset):
        """Отменить выбранные бронирования"""
        updated = queryset.filter(status__in=['PENDING', 'CONFIRMED']).update(status='CANCELLED')
        self.message_user(request, f"Отменено {updated} бронирований")

    cancel_bookings.short_description = "Отменить бронирования"