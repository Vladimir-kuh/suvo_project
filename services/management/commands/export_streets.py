import json
from django.core.management.base import BaseCommand
from services.fias_service import FiasService, DadataApiError

class Command(BaseCommand):
    help = 'Экспортирует все улицы для указанного города с помощью Dadata'

    def add_arguments(self, parser):
        parser.add_argument('city_name', type=str, help='Название города (например, "Рязань")')
        parser.add_argument('output_file', type=str, help='Путь к файлу для сохранения результата (например, ryazan_streets.json)')

    def handle(self, *args, **options):
        city_name = options['city_name']
        output_file = options['output_file']

        self.stdout.write(f"Начинаю экспорт улиц для города: {city_name}")

        fias_service = FiasService()
        all_streets = set()

        # Используем более осмысленные префиксы для поиска улиц
        search_prefixes = [
            "ул ", "пр ", "пер ", "пл ", "ш ", "бул ",
            "наб ", "проезд ", "линия ", "аллея ", "квартал "
        ]
        alphabet = list('абвгдеёжзийклмнопрстуфхцчшщъыьэюя')

        for street_type in search_prefixes:
            for letter in alphabet:
                query = f"{city_name}, {street_type}{letter}"
                self.stdout.write(f"Ищу: '{query}'...")
                try:
                    suggestions = fias_service.suggest_address(query, count=20)
                    
                    for suggestion in suggestions:
                        data = suggestion.get('full_data', {})
                        if data.get('street_with_type'):
                            all_streets.add(data['street_with_type'])

                except DadataApiError as e:
                    self.stderr.write(self.style.ERROR(f"Ошибка API Dadata: {e}"))
                except Exception as e:
                    self.stderr.write(self.style.ERROR(f"Произошла ошибка: {e}"))

        self.stdout.write(f"Найдено {len(all_streets)} уникальных улиц.")

        # Сохраняем результат в файл
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(list(all_streets), f, ensure_ascii=False, indent=4)
            self.stdout.write(self.style.SUCCESS(f"Улицы успешно сохранены в файл: {output_file}"))
        except IOError as e:
            self.stderr.write(self.style.ERROR(f"Ошибка записи в файл: {e}"))
