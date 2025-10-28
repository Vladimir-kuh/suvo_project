#!/usr/bin/env python
"""
Скрипт для отладки парсинга адресов
"""
import os
import sys
import django

# Настройка Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'suvo_project.settings')
django.setup()

from services.department_service import DepartmentAssignmentService

def test_address_parsing():
    service = DepartmentAssignmentService()

    test_addresses = [
        "390037, Рязанская обл, г Рязань, ул Тимуровцев, д 5",
        "125212, Москва, ул. Адмирала Макарова, д 6",
        "190000, г Санкт-Петербург, Невский пр., д 1"
    ]

    for address in test_addresses:
        print(f"\nИсходный адрес: {address}")
        try:
            city, street = service.parse_address(address)
            print(f"Результат: город='{city}', улица='{street}'")
        except Exception as e:
            print(f"Ошибка: {e}")

if __name__ == "__main__":
    test_address_parsing()
# debug_parsing.py

def test_fias_address_processing():
    """Тест обработки ФИАС адресов"""
    from services.dadata_service import DadataService

    dadata_service = DadataService()

    test_addresses = [
        "Москва, ул. Тверская, д. 1",
        "Санкт-Петербург, Невский проспект, д. 5",
        "Екатеринбург, ул. Ленина, д. 10"
    ]

    print("\n=== ТЕСТИРОВАНИЕ ОБРАБОТКИ ФИАС АДРЕСОВ ===")

    for address in test_addresses:
        print(f"\nИсходный адрес: {address}")

        # Тестируем получение предложений
        suggestions = dadata_service.suggest_address(address, count=3)
        print(f"Найдено предложений: {len(suggestions)}")

        if suggestions:
            # Берем первое предложение
            suggestion = suggestions[0]
            print(f"Лучшее предложение: {suggestion.get('value', '')}")

            # Извлекаем ФИАС информацию
            fias_info = dadata_service.extract_fias_info(suggestion)
            print(f"ФИАС код: {fias_info['fias_id']}")
            print(f"Уровень ФИАС: {fias_info['fias_level']}")

            # Форматируем для отображения
            formatted = dadata_service.format_address_suggestion(suggestion)
            print(f"Форматированный текст: {formatted['display_text']}")

        # Тестируем очистку адреса
        cleaned = dadata_service.clean_address_with_fias(address)
        if cleaned:
            print(f"Очищенный адрес: {cleaned['cleaned_address']}")
            print(f"ФИАС код: {cleaned['fias_id']}")

def test_address_parsing():
    from services.department_service import DepartmentAssignmentService

    service = DepartmentAssignmentService()

    test_addresses = [
        "390037, Рязанская обл, г Рязань, ул Тимуровцев, д 5",
        "125212, Москва, ул. Адмирала Макарова, д 6",
        "190000, г Санкт-Петербург, Невский пр., д 1"
    ]

    print("\n=== ТЕСТИРОВАНИЕ ПАРСИНГА АДРЕСОВ ===")

    for address in test_addresses:
        print(f"\nИсходный адрес: {address}")
        try:
            city, street = service.parse_address(address)
            print(f"Результат: город='{city}', улица='{street}'")
        except Exception as e:
            print(f"Ошибка парсинга: {e}")

if __name__ == "__main__":
    test_address_parsing()
    test_fias_address_processing()