#!/usr/bin/env python
"""
Скрипт для диагностики проблемы с отделами
"""
import os
import sys
import django

# Настройка Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'suvo_project.settings')
django.setup()

import json
from personnel.models import Department

def debug_departments():
    print("=== ДИАГНОСТИКА ОТДЕЛОВ ===")

    # Получить только тестовые отделы
    departments = Department.objects.filter(name__startswith="ТЕСТ_")
    print(f"Тестовых отделов: {departments.count()}")

    for dept in departments:
        print(f"\nОтдел: {dept.name}")
        print(f"ID: {dept.id}")
        print(f"service_areas тип: {type(dept.service_areas)}")
        print(f"service_areas значение: '{dept.service_areas}'")

        if dept.service_areas:
            try:
                if isinstance(dept.service_areas, str):
                    parsed = json.loads(dept.service_areas)
                    print(f"Парсинг JSON успешен: {parsed}")
                else:
                    print(f"service_areas уже объект: {dept.service_areas}")

                # Тестируем методы
                cities = dept.get_cities()
                print(f"Города из get_cities(): {cities}")

                if cities:
                    for city in cities:
                        streets = dept.get_streets_for_city(city)
                        print(f"  Улицы для {city}: {streets}")

            except Exception as e:
                print(f"Ошибка при обработке service_areas: {e}")
        else:
            print("service_areas пустое")

if __name__ == "__main__":
    debug_departments()