"""
Команда для импорта адресов ФИАС из внешних источников
"""
from django.core.management.base import BaseCommand, CommandError
from services.models import FiasAddress
from services.fias_service import FiasService
import csv
import json
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Импортирует адреса ФИАС из CSV файла или другого источника'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            help='Путь к CSV файлу с адресами для импорта'
        )
        parser.add_argument(
            '--format',
            type=str,
            choices=['csv', 'json'],
            default='csv',
            help='Формат файла для импорта'
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Размер пачки для обработки'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Тестовый прогон без сохранения'
        )

    def handle(self, *args, **options):
        file_path = options.get('file')
        format_type = options.get('format', 'csv')
        batch_size = options.get('batch_size', 100)
        dry_run = options.get('dry_run', False)

        if not file_path:
            raise CommandError('Необходимо указать файл для импорта (--file)')

        self.stdout.write(
            self.style.SUCCESS(
                f"Запуск импорта адресов ФИАС из {file_path} (формат: {format_type}, dry_run={dry_run})"
            )
        )

        # Создаем сервис ФИАС
        fias_service = FiasService()

        try:
            if format_type == 'csv':
                self._import_from_csv(file_path, fias_service, batch_size, dry_run)
            elif format_type == 'json':
                self._import_from_json(file_path, fias_service, batch_size, dry_run)
            else:
                raise CommandError(f'Неподдерживаемый формат: {format_type}')

        except FileNotFoundError:
            raise CommandError(f'Файл не найден: {file_path}')
        except Exception as e:
            raise CommandError(f'Ошибка импорта: {e}')

    def _import_from_csv(self, file_path, fias_service, batch_size, dry_run):
        """Импорт из CSV файла"""
        imported_count = 0
        skipped_count = 0
        error_count = 0

        try:
            with open(file_path, 'r', encoding='utf-8') as csvfile:
                # Определяем диалект CSV файла
                sample = csvfile.read(1024)
                csvfile.seek(0)
                sniffer = csv.Sniffer()
                dialect = sniffer.sniff(sample)

                reader = csv.DictReader(csvfile, dialect=dialect)

                batch = []
                for row_num, row in enumerate(reader, start=2):  # Начинаем с 2 (после заголовка)
                    try:
                        # Извлекаем адрес из строки
                        address_string = self._extract_address_from_csv_row(row)

                        if not address_string:
                            skipped_count += 1
                            continue

                        # Обрабатываем адрес через сервис ФИАС
                        cleaned_address = fias_service.clean_address(address_string)

                        if cleaned_address:
                            # Создаем адрес ФИАС
                            fias_address = fias_service.create_or_update_fias_address(cleaned_address)

                            if fias_address:
                                if not dry_run:
                                    batch.append(fias_address)

                                    # Сохраняем пачку
                                    if len(batch) >= batch_size:
                                        FiasAddress.objects.bulk_create(batch, ignore_conflicts=True)
                                        self.stdout.write(
                                            f"Сохранена пачка из {len(batch)} адресов"
                                        )
                                        batch = []

                                imported_count += 1
                                self.stdout.write(
                                    self.style.SUCCESS(
                                        f"  ✓ Импортирован адрес: {address_string}"
                                    )
                                )
                            else:
                                error_count += 1
                                self.stdout.write(
                                    self.style.ERROR(
                                        f"  ✗ Не удалось создать адрес ФИАС для: {address_string}"
                                    )
                                )
                        else:
                            skipped_count += 1
                            self.stdout.write(
                                self.style.WARNING(
                                    f"  ⚠ Адрес не найден в ФИАС: {address_string}"
                                )
                            )

                    except Exception as e:
                        error_count += 1
                        self.stdout.write(
                            self.style.ERROR(
                                f"  ✗ Ошибка обработки строки {row_num}: {e}"
                            )
                        )

                # Сохраняем остаток пачки
                if batch and not dry_run:
                    FiasAddress.objects.bulk_create(batch, ignore_conflicts=True)
                    self.stdout.write(
                        f"Сохранен остаток пачки из {len(batch)} адресов"
                    )

        except Exception as e:
            raise CommandError(f'Ошибка чтения CSV файла: {e}')

        # Выводим статистику
        self.stdout.write("\n" + "="*50)
        self.stdout.write(
            self.style.SUCCESS(f"Успешно импортировано: {imported_count}")
        )
        if skipped_count > 0:
            self.stdout.write(
                self.style.WARNING(f"Пропущено: {skipped_count}")
            )
        if error_count > 0:
            self.stdout.write(
                self.style.ERROR(f"Ошибок: {error_count}")
            )

    def _import_from_json(self, file_path, fias_service, batch_size, dry_run):
        """Импорт из JSON файла"""
        # Реализация для JSON импорта
        self.stdout.write(
            self.style.WARNING("Импорт из JSON пока не реализован")
        )

    def _extract_address_from_csv_row(self, row):
        """Извлекает адрес из строки CSV"""
        # Возможные названия колонок с адресом
        address_columns = ['address', 'адрес', 'service_address', 'адрес_обслуживания']

        for col in address_columns:
            if col in row and row[col]:
                return row[col].strip()

        # Если колонка с адресом не найдена, ищем в других колонках
        for key, value in row.items():
            if 'адрес' in key.lower() and value:
                return value.strip()

        return None