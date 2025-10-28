from django.core.management.base import BaseCommand
from services.models import AvailabilityGroup

class Command(BaseCommand):
    help = 'Принудительно исправляет настройки для тестовой группы доступности (ID=1)'

    def handle(self, *args, **options):
        try:
            group = AvailabilityGroup.objects.first()
            if not group:
                self.stdout.write(self.style.ERROR("Не найдено ни одной группы доступности."))
                return
                
            self.stdout.write(f"Найдена первая группа: '{group.name}' (ID={group.id}). Применяю исправления...")
            
            # Устанавливаем корректные значения
            group.booking_open_days = 1
            group.weekly_schedule = {
                "monday": True,
                "tuesday": True,
                "wednesday": True,
                "thursday": True,
                "friday": True,
                "saturday": False,
                "sunday": False
            }
            
            # Убедимся, что есть хоть какие-то слоты для теста
            if not group.time_slots:
                group.time_slots = [
                    {"start": "10:00", "end": "13:00"},
                    {"start": "14:00", "end": "17:00"}
                ]
                self.stdout.write(self.style.WARNING("Добавлены тестовые временные слоты (time_slots), так как они отсутствовали."))

            group.save()
            
            self.stdout.write(self.style.SUCCESS(
                f"Группа '{group.name}' успешно обновлена: \n"
                f"- booking_open_days установлен на 1.\n"
                f"- weekly_schedule обновлен (Пн-Пт рабочие)."
            ))

        except AvailabilityGroup.DoesNotExist:
            self.stdout.write(self.style.ERROR("Группа доступности с ID=1 не найдена."))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Произошла ошибка: {e}"))