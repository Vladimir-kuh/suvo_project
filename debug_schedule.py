import os
import django
import json

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "suvo_project.settings")
django.setup()

from services.models import AvailabilityGroup

def compare_schedules(group_ids):
    """Сравнивает настройки нескольких групп расписаний."""
    print("--- Сравнение групп расписаний ---")
    
    for group_id in group_ids:
        try:
            group = AvailabilityGroup.objects.get(id=group_id)
            print(f"\n--- Детали для группы ID: {group_id} ({group.name}) ---")
            display_group_details(group)
        except AvailabilityGroup.DoesNotExist:
            print(f"\n--- Группа с ID: {group_id} не найдена ---")
        except Exception as e:
            print(f"\n--- Ошибка при обработке группы ID: {group_id}: {e} ---")


def display_group_details(group):
    """Выводит детальную информацию о группе расписания."""
    print(f"  - ID группы: {group.id}")
    print(f"  - Название: {group.name}")
    print(f"  - Активна: {'Да' if group.is_active else 'Нет'}")
    print(f"  - Тип: {group.get_group_type_display()}")
    print(f"  - Дней до бронирования: {group.booking_open_days}")
    print(f"  - Длительность слота (мин): {group.service_duration_minutes}")
    print(f"  - Максимум заявок в день: {group.max_requests_per_day}")
    
    # Используем json.dumps для корректного отображения сложных полей
    print(f"  - Расписание по дням недели (weekly_schedule): {json.dumps(group.weekly_schedule, ensure_ascii=False, indent=4)}")
    print(f"  - Индивидуальные слоты по дням (daily_schedule): {json.dumps(group.daily_schedule, ensure_ascii=False, indent=4)}")
    print(f"  - Общие временные слоты (time_slots): {json.dumps(group.time_slots, ensure_ascii=False, indent=4)}")
    print(f"  - Специфические даты (specific_dates): {json.dumps(group.specific_dates, ensure_ascii=False, indent=4)}")


if __name__ == "__main__":
    # Сравниваем группы с ID 12 и 13
    compare_schedules([12, 13])