from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.contrib import messages
from .models import Department, Employee, Driver, SyncLog

# 1. Администратор для Отделов (Department)
@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    # Добавлено поле ответственного сотрудника
    list_display = ('name', 'external_id', 'responsible_employee')
    search_fields = ('name', 'responsible_employee__fio')
    list_filter = ('external_id', 'responsible_employee')
    raw_id_fields = ('responsible_employee',)

    # Поля для редактирования
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'external_id', 'responsible_employee')
        }),
        ('Расписание', {
            'fields': ('availability_group',),
        }),
        ('Зоны обслуживания', {
            'fields': ('service_areas',),
            'classes': ('collapse',)
        }),
    )

# 2. Администратор для Сотрудников (Employee) - РАСШИРЕННЫЙ ДЛЯ AD СИНХРОНИЗАЦИИ
@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    # Расширенные поля для отображения
    list_display = ('fio', 'position', 'email', 'department', 'is_active', 'is_ad_synced', 'last_ad_sync', 'ad_user_id', 'view_sync_logs')
    search_fields = ('fio', 'position', 'email', 'ad_user_id')
    list_filter = ('department', 'is_dispatcher', 'is_supervisor', 'is_active', 'is_ad_synced', 'last_ad_sync')
    raw_id_fields = ('department',)

    # Добавляем кнопку для просмотра логов синхронизации
    def view_sync_logs(self, obj):
        from django.urls import reverse
        url = reverse('admin:personnel_synclog_changelist')
        return format_html('<a href="{}" target="_blank">📊 Логи синхронизации</a>', url)
    view_sync_logs.short_description = 'Синхронизация'

    # Поля только для чтения в админке
    readonly_fields = ('last_ad_sync', 'is_ad_synced')

    # Действия для списка
    actions = ['sync_all_employees', 'activate_selected_employees', 'deactivate_selected_employees']

    def get_queryset(self, request):
        """Оптимизированный запрос с предзагрузкой связанных данных"""
        return super().get_queryset(request).select_related('department')

    def ad_user_id_display(self, obj):
        """Сокращенное отображение AD User ID"""
        if obj.ad_user_id:
            return obj.ad_user_id[:50] + '...' if len(obj.ad_user_id) > 50 else obj.ad_user_id
        return '-'
    ad_user_id_display.short_description = 'AD User ID'

    def sync_all_employees(self, request, queryset):
        """Запуск полной синхронизации всех сотрудников с AD"""
        from django.core.management import call_command
        from io import StringIO

        try:
            # Запускаем команду синхронизации
            stdout = StringIO()
            call_command('sync_ad', stdout=stdout)

            # Получаем вывод команды
            output = stdout.getvalue()

            # Проверяем успешность выполнения
            if "Синхронизация завершена успешно" in output:
                # Извлекаем статистику из вывода
                lines = output.split('\n')
                for line in lines:
                    if 'Обновлено сотрудников:' in line or 'Создано сотрудников:' in line:
                        messages.info(request, line.strip())

                messages.success(request, "Полная синхронизация с Active Directory выполнена успешно")
            else:
                messages.error(request, "Ошибка при выполнении синхронизации")

        except Exception as e:
            messages.error(request, f"Ошибка запуска синхронизации: {e}")

    sync_all_employees.short_description = "Синхронизировать с AD (все)"

    def activate_selected_employees(self, request, queryset):
        """Активировать выделенных сотрудников"""
        updated = queryset.update(is_active=True)
        messages.success(request, f"Активировано {updated} сотрудников")
    activate_selected_employees.short_description = "Активировать сотрудников"

    def deactivate_selected_employees(self, request, queryset):
        """Деактивировать выделенных сотрудников"""
        updated = queryset.update(is_active=False)
        messages.success(request, f"Деактивировано {updated} сотрудников")
    deactivate_selected_employees.short_description = "Деактивировать сотрудников"

# 3. Администратор для Водителей (Driver)
@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    # Используем только существующие поля
    list_display = ('fio', 'car_model', 'license_number')
    search_fields = ('fio', 'car_model', 'license_number')
    # Фильтрация по существующему полю car_model
    list_filter = ('car_model',)


# 4. Администратор для Логов Синхронизации (SyncLog)
@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = ('sync_type', 'status', 'started_at', 'completed_at', 'total_processed', 'created', 'updated', 'errors', 'triggered_by', 'is_dry_run')
    search_fields = ('triggered_by', 'details', 'error_message')
    list_filter = ('sync_type', 'status', 'is_dry_run', 'started_at')
    readonly_fields = ('started_at', 'completed_at', 'duration', 'success_rate')

    def get_queryset(self, request):
        """Оптимизированный запрос"""
        return super().get_queryset(request).select_related()

    def duration(self, obj):
        """Отображение длительности"""
        duration = obj.duration()
        if duration:
            return f"{duration:.2f} сек"
        return '-'
    duration.short_description = 'Длительность'

    def success_rate(self, obj):
        """Отображение процента успеха"""
        rate = obj.success_rate()
        if rate > 0:
            return f"{rate:.1f}%"
        return '0%'
    success_rate.short_description = 'Успешность'


# ПРИМЕЧАНИЕ: ADSyncTask не регистрируется в админ-панели,
# так как наследуется от CronJobBase и предназначена для планировщика задач
