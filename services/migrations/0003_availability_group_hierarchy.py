# Generated manually for availability group hierarchy

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('services', '0002_availabilitysettings_shared_group'),
        ('personnel', '0001_initial'),  # Assuming personnel app exists
    ]

    operations = [
        # Create AvailabilityGroup model
        migrations.CreateModel(
            name='AvailabilityGroup',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text='Уникальное название группы настроек', max_length=100, unique=True, verbose_name='Название группы')),
                ('description', models.TextField(blank=True, help_text='Описание назначения группы', verbose_name='Описание')),
                ('is_active', models.BooleanField(default=True, help_text='Включить/выключить группу настроек', verbose_name='Активна')),
                ('departments', models.ManyToManyField(blank=True, help_text='Отделы, входящие в эту группу настроек', related_name='availability_groups', to='personnel.Department', verbose_name='Подразделения')),
            ],
            options={
                'verbose_name': 'Группа настроек доступности',
                'verbose_name_plural': 'Группы настроек доступности',
            },
        ),

        # Add level field to AvailabilitySettings
        migrations.AddField(
            model_name='availabilitysettings',
            name='level',
            field=models.CharField(
                choices=[('GLOBAL', 'Глобальные настройки'), ('GROUP', 'Групповые настройки'), ('DEPARTMENT', 'Индивидуальные настройки')],
                default='DEPARTMENT',
                help_text='Уровень применения настроек (глобальные/групповые/индивидуальные)',
                max_length=20,
                verbose_name='Уровень настроек'
            ),
        ),

        # Add group field to AvailabilitySettings
        migrations.AddField(
            model_name='availabilitysettings',
            name='group',
            field=models.OneToOneField(
                blank=True,
                help_text='Группа для групповых настроек',
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='availability_settings',
                to='services.AvailabilityGroup',
                verbose_name='Группа настроек'
            ),
        ),

        # Add departments field to AvailabilitySettings
        migrations.AddField(
            model_name='availabilitysettings',
            name='departments',
            field=models.ManyToManyField(
                blank=True,
                help_text='Отделы для глобальных настроек (если не выбраны - применяются ко всем)',
                related_name='global_availability_settings',
                to='personnel.Department',
                verbose_name='Подразделения'
            ),
        ),

        # Make department field nullable
        migrations.AlterField(
            model_name='availabilitysettings',
            name='department',
            field=models.OneToOneField(
                blank=True,
                help_text='Подразделение для индивидуальных настроек',
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='availability_settings',
                to='personnel.Department',
                verbose_name='Подразделение'
            ),
        ),

        # Remove shared_group field (replaced by new hierarchy)
        migrations.RemoveField(
            model_name='availabilitysettings',
            name='shared_group',
        ),
    ]