"""
Команда для валидации и проверки адресов ФИАС
"""
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from services.models import ServiceRequest, FiasAddress
from services.fias_service import FiasService
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Валидирует и проверяет адреса ФИАС в заявках'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fix-invalid',
            action='store_true',
            help='Исправлять некорректные адреса'
        )
        parser.add_argument(
            '--create-missing',
            action='store_true',
            help='Создавать отсутствующие адреса ФИАС'
        )
        parser.add_argument(
            '--request-id',
            type=int,
            help='Проверить конкретную заявку по ID'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Тестовый прогон без сохранения изменений'
        )

    def handle(self, *args, **options):
        fix_invalid = options.get('fix_invalid', False)
        create_missing = options.get('create_missing', False)
        request_id = options.get('request_id', None)
        dry_run = options.get('dry_run', False)

        self.stdout.write(
            self.style.SUCCESS(
                f"Запуск валидации адресов ФИАС (dry_run={dry_run})"
            )
        )

        # Создаем сервис ФИАС
        fias_service = FiasService()

        # Получаем заявки для проверки
        if request_id:
            requests = ServiceRequest.objects.filter(id=request_id)
        else:
            requests = ServiceRequest.objects.filter(
                Q(service_address__isnull=False) |
                Q(fias_address__isnull=False) |
                Q(service_address_fias_data__isnull=False)
            ).exclude(
                service_address='',
                fias_address__isnull=True,
                service_address_fias_data={}
            )

        total_requests = requests.count()

        if total_requests == 0:
            self.stdout.write(
                self.style.WARNING("Нет заявок для проверки")
            )
            return

        self.stdout.write(
            f"Найдено заявок для проверки: {total_requests}"
        )

        valid_count = 0
        invalid_count = 0
        fixed_count = 0
        created_count = 0

        # Обрабатываем каждую заявку
        for request in requests:
            try:
                # Получаем адрес для проверки
                address_string = request.get_address_string() or request.service_address

                if not address_string:
                    self.stdout.write(
                        self.style.WARNING(
                            f"Заявка {request.id}: пустой адрес - пропуск"
                        )
                    )
                    continue

                self.stdout.write(
                    f"Проверяем заявку {request.id}: {address_string}"
                )

                # Проверяем адрес через сервис ФИАС
                cleaned_address = fias_service.clean_address(address_string)

                if cleaned_address:
                    # Адрес найден в ФИАС
                    fias_address = fias_service.create_or_update_fias_address(cleaned_address)

                    if fias_address:
                        # Обновляем заявку если нужно
                        if not dry_run and (fix_invalid or create_missing):
                            request.fias_address = fias_address
                            request.service_address_fias = cleaned_address.get('fias_id', '')
                            request.service_address_fias_data = cleaned_address.get('address_components', {})
                            request.sync_fias_data()  # Синхронизируем все данные ФИАС
                            request.save()

                            if fix_invalid:
                                fixed_count += 1
                            if create_missing:
                                created_count += 1

                        valid_count += 1
                        self.stdout.write(
                            self.style.SUCCESS(
                                f"  ✓ Адрес корректен: ФИАС {cleaned_address.get('fias_id', '')}"
                            )
                        )
                    else:
                        invalid_count += 1
                        self.stdout.write(
                            self.style.ERROR(
                                "  ✗ Не удалось создать адрес ФИАС"
                            )
                        )
                else:
                    # Адрес не найден в ФИАС
                    invalid_count += 1
                    self.stdout.write(
                        self.style.ERROR(
                            f"  ✗ Адрес не найден в ФИАС: {address_string}"
                        )
                    )

                    # Попытаемся исправить адрес если включен режим исправления
                    if fix_invalid and not dry_run:
                        # Здесь можно добавить логику исправления адреса
                        self.stdout.write(
                            self.style.WARNING(
                                "  ⚠ Попытка исправления адреса не реализована"
                            )
                        )

            except Exception as e:
                invalid_count += 1
                self.stdout.write(
                    self.style.ERROR(f"  ✗ Ошибка проверки заявки {request.id}: {e}")
                )

        # Выводим итоговую статистику
        self.stdout.write("\n" + "="*50)
        self.stdout.write(
            self.style.SUCCESS(f"Корректных адресов: {valid_count}")
        )
        if invalid_count > 0:
            self.stdout.write(
                self.style.ERROR(f"Некорректных адресов: {invalid_count}")
            )
        if fixed_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f"Исправлено адресов: {fixed_count}")
            )
        if created_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f"Создано адресов ФИАС: {created_count}")
            )
        self.stdout.write(f"Обработано всего: {total_requests}")

        if not dry_run:
            self.stdout.write(
                self.style.SUCCESS("Валидация завершена с сохранением изменений")
            )
        else:
            self.stdout.write(
                self.style.WARNING("Тестовый прогон завершен (без сохранения)")
            )