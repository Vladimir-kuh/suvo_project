# Generated manually for availability group types and exceptions

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('services', '0003_availability_group_hierarchy'),
    ]

    operations = [
        # Add group_type field to AvailabilityGroup
        migrations.AddField(
            model_name='availabilitygroup',
            name='group_type',
            field=models.CharField(
                choices=[('SHARED', 'Общие слоты для всех подразделений'), ('INDIVIDUAL', 'Индивидуальные слоты для каждого подразделения')],
                default='INDIVIDUAL',
                help_text='Тип использования слотов: общие или индивидуальные',
                max_length=20,
                verbose_name='Тип группы'
            ),
        ),

        # Add schedule fields to AvailabilityGroup
        migrations.AddField(
            model_name='availabilitygroup',
            name='booking_open_days',
            field=models.PositiveIntegerField(default=7, help_text='За сколько дней открывается бронирование', verbose_name='Дни открытия бронирования'),
        ),

        migrations.AddField(
            model_name='availabilitygroup',
            name='max_requests_per_day',
            field=models.PositiveIntegerField(default=10, help_text='Максимальное количество заявок на один день', verbose_name='Максимум заявок в день'),
        ),

        migrations.AddField(
            model_name='availabilitygroup',
            name='service_duration_minutes',
            field=models.PositiveIntegerField(default=60, help_text='Длительность одного обслуживания в минутах', verbose_name='Время обслуживания (мин)'),
        ),

        migrations.AddField(
            model_name='availabilitygroup',
            name='time_slots',
            field=models.JSONField(default=list, help_text='[{"start": "09:00", "end": "10:00"}, {"start": "10:00", "end": "11:00"}, ...]', verbose_name='Временные слоты'),
        ),

        migrations.AddField(
            model_name='availabilitygroup',
            name='weekly_schedule',
            field=models.JSONField(default=dict, help_text='{"monday": true, "tuesday": false, "wednesday": true, ...}', verbose_name='Расписание по дням недели'),
        ),

        migrations.AddField(
            model_name='availabilitygroup',
            name='specific_dates',
            field=models.JSONField(default=list, help_text='[{"date": "2025-01-01", "available": false, "reason": "Новый год"}, ...]', verbose_name='Специфические даты'),
        ),

        migrations.AddField(
            model_name='availabilitygroup',
            name='monthly_pattern',
            field=models.JSONField(default=list, help_text='[{"day": 1, "available": true}, {"day": 15, "available": true}, ...]', verbose_name='Ежемесячный паттерн'),
        ),

        # Remove old fields from AvailabilitySettings
        migrations.RemoveField(
            model_name='availabilitysettings',
            name='level',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='group',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='departments',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='is_active',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='booking_open_days',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='booking_start_time',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='booking_end_time',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='max_requests_per_day',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='weekly_schedule',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='specific_dates',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='monthly_pattern',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='shared_time_slots',
        ),

        migrations.RemoveField(
            model_name='availabilitysettings',
            name='max_concurrent_bookings',
        ),

        # Change AvailabilitySettings structure
        migrations.AlterField(
            model_name='availabilitysettings',
            name='department',
            field=models.OneToOneField(
                help_text='Отдел, для которого применяются эти настройки',
                on_delete=django.db.models.deletion.CASCADE,
                related_name='individual_availability_settings',
                to='personnel.Department',
                verbose_name='Подразделение'
            ),
        ),

        migrations.AddField(
            model_name='availabilitysettings',
            name='group',
            field=models.ForeignKey(
                help_text='Группа, для которой применяются эти индивидуальные настройки',
                limit_choices_to={'group_type': 'INDIVIDUAL'},
                on_delete=django.db.models.deletion.CASCADE,
                related_name='individual_settings',
                to='services.AvailabilityGroup',
                verbose_name='Группа индивидуальных настроек'
            ),
        ),

        migrations.AddField(
            model_name='availabilitysettings',
            name='is_active',
            field=models.BooleanField(default=True, help_text='Включить/выключить настройку доступности', verbose_name='Активна'),
        ),

        migrations.AddField(
            model_name='availabilitysettings',
            name='max_concurrent_bookings',
            field=models.PositiveIntegerField(default=5, help_text='Максимальное количество одновременных бронирований на один день для этого отдела', verbose_name='Максимум одновременных бронирований'),
        ),

        # Add fields to AvailabilityException
        migrations.AddField(
            model_name='availabilityexception',
            name='start_time',
            field=models.TimeField(blank=True, help_text='Время начала блокировки (для блокировки времени)', null=True, verbose_name='Время начала'),
        ),

        migrations.AddField(
            model_name='availabilityexception',
            name='end_time',
            field=models.TimeField(blank=True, help_text='Время окончания блокировки (для блокировки времени)', null=True, verbose_name='Время окончания'),
        ),

        migrations.AddField(
            model_name='availabilityexception',
            name='availability_groups',
            field=models.ManyToManyField(
                blank=True,
                help_text='Группы, к которым применяется исключение',
                related_name='exceptions',
                to='services.AvailabilityGroup',
                verbose_name='Группы доступности'
            ),
        ),

        # Update exception types
        migrations.AlterField(
            model_name='availabilityexception',
            name='exception_type',
            field=models.CharField(
                choices=[('HOLIDAY', 'Праздник'), ('NON_WORKING', 'Нерабочий день'), ('MAINTENANCE', 'Техническое обслуживание'), ('TIME_BLOCK', 'Блокировка времени'), ('OTHER', 'Другое')],
                default='HOLIDAY',
                max_length=20,
                verbose_name='Тип исключения'
            ),
        ),

        # Add unique constraint to AvailabilitySettings
        migrations.AlterUniqueTogether(
            name='availabilitysettings',
            unique_together={('group', 'department')},
        ),
    ]