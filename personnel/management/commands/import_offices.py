import re
import os
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from personnel.models import Department
# Импортируем BASE_DIR для корректного построения пути к файлу
from suvo_project.settings import BASE_DIR


class Command(BaseCommand):
    """
    Команда управления Django для импорта отделов/ТО из файла offices.txt
    в модель Department.
    """
    help = 'Импортирует отделы/ТО из файла offices.txt в модель Department.'

    def handle(self, *args, **options):
        # 1. Определяем путь к файлу
        # Предполагаем, что файл offices.txt находится в корневом каталоге проекта (suvo_project)
        file_path = os.path.join(BASE_DIR, 'suvo_project', 'offices.txt')

        if not os.path.exists(file_path):
            # Вывод ошибки и остановка, если файл не найден
            raise CommandError(
                f'Файл не найден по пути: {file_path}. Убедитесь, что он находится в suvo_project/offices.txt')

        self.stdout.write(self.style.NOTICE(f'Начало импорта из файла: {file_path}'))

        # 2. Регулярное выражение для парсинга
        # Пример строки: {ID = 35,  name = Отдел по Железнодорожному р-ну (...)}
        # Группа 1: (\d+) - числовой ID
        # Группа 2: (.*) - имя
        line_pattern = re.compile(r'\{ID\s*=\s*(\d+),\s*name\s*=\s*(.*)\}')

        imported_count = 0
        updated_count = 0

        # 3. Чтение файла и обработка данных
        try:
            with transaction.atomic():
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line_number, line in enumerate(f, 1):
                        line = line.strip()
                        if not line:
                            continue

                        match = line_pattern.match(line)

                        if not match:
                            self.stderr.write(self.style.WARNING(
                                f'Предупреждение: Пропущена строка {line_number} (Неверный формат): {line}'))
                            continue

                        # Извлекаем ID и Name
                        try:
                            office_id = int(match.group(1))
                            # Убираем закрывающую скобку '}' и лишние пробелы из имени
                            office_name = match.group(2).strip().rstrip('}')
                        except ValueError:
                            self.stderr.write(self.style.ERROR(f'Ошибка парсинга ID в строке {line_number}: {line}'))
                            continue

                        # 4. Сохранение или обновление (get_or_create)
                        # Ищем по external_id. Если запись найдена, она обновляется. Если нет, создается.
                        obj, created = Department.objects.get_or_create(
                            external_id=office_id,
                            defaults={'name': office_name}
                        )

                        if created:
                            imported_count += 1
                            self.stdout.write(self.style.SUCCESS(f'Импортирован: [ID:{office_id}] {office_name}'))
                        else:
                            # Проверяем, нужно ли обновить имя
                            if obj.name != office_name:
                                obj.name = office_name
                                obj.save()
                                updated_count += 1
                                self.stdout.write(self.style.SUCCESS(f'Обновлен: [ID:{office_id}] {office_name}'))
                            # else:
                            # self.stdout.write(self.style.NOTICE(f'Пропущен: [ID:{office_id}] уже существует и актуален.'))

        except Exception as e:
            # Откат транзакции в случае любой ошибки
            raise CommandError(f'Критическая ошибка во время импорта: {e}')

        # 5. Финальный отчет
        self.stdout.write(self.style.SUCCESS(
            f'\nИмпорт завершен успешно!\n'
            f'Добавлено новых отделов: {imported_count}\n'
            f'Обновлено существующих: {updated_count}'
        ))
