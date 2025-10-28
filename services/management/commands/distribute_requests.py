"""
Команда для распределения заявок по отделам
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db import models
from services.models import ServiceRequest
from services.department_service import DepartmentAssignmentService
from personnel.exceptions import (
    NoDepartmentFoundException,
    StreetNotServicedException,
    InvalidAddressFormatException,
    DepartmentAssignmentError
)
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Распределяет заявки по отделам на основе адресов'

    def add_arguments(self, parser):
        parser.add_argument(
            '--only-unassigned',
            action='store_true',
            default=True,
            help='Распределять только заявки без назначенных отделов'
        )
        parser.add_argument(
            '--max-requests',
            type=int,
            default=100,
            help='Максимальное количество заявок для обработки'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Тестовый прогон без сохранения изменений'
        )
        parser.add_argument(
            '--request-id',
            type=int,
            help='Распределить конкретную заявку по ID'
        )

    def handle(self, *args, **options):
        only_unassigned = options.get('only_unassigned', True)
        max_requests = options.get('max_requests', 100)
        dry_run = options.get('dry_run', False)
        request_id = options.get('request_id', None)

        self.stdout.write(
            self.style.SUCCESS(
                f"Запуск распределения заявок (dry_run={dry_run})"
            )
        )

        # Создаем сервис распределения
        assignment_service = DepartmentAssignmentService()

        # Получаем заявки для распределения
        if options.get('request_id'):
            requests = ServiceRequest.objects.filter(id=options['request_id'])
        elif only_unassigned:
            requests = ServiceRequest.objects.filter(
                responsible_dept__isnull=True
            ).filter(
                # Проверяем наличие адреса в любом формате
                models.Q(service_address__isnull=False) |
                models.Q(fias_address__isnull=False) |
                models.Q(service_address_fias_data__isnull=False)
            ).exclude(
                # Исключаем заявки без адреса вообще
                service_address='',
                fias_address__isnull=True,
                service_address_fias_data={}
            )[:max_requests]
        else:
            requests = ServiceRequest.objects.filter(
                # Проверяем наличие адреса в любом формате
                models.Q(service_address__isnull=False) |
                models.Q(fias_address__isnull=False) |
                models.Q(service_address_fias_data__isnull=False)
            ).exclude(
                # Исключаем заявки без адреса вообще
                service_address='',
                fias_address__isnull=True,
                service_address_fias_data={}
            )[:max_requests]

        total_requests = requests.count()

        if total_requests == 0:
            self.stdout.write(
                self.style.WARNING("Нет заявок для распределения")
            )
            return {
                'distributed': 0,
                'errors': 0,
                'total': 0
            }

        self.stdout.write(
            f"Найдено заявок для распределения: {total_requests}"
        )

        distributed_count = 0
        errors_count = 0

        # Обрабатываем каждую заявку
        for request in requests:
            try:
                # Получаем адрес для распределения с приоритетом ФИАС данных
                address_for_distribution, city, street, area, settlement = self._get_address_for_distribution(request)

                self.stdout.write(
                    f"Обрабатываем заявку {request.id}: {address_for_distribution}"
                )

                if city or area or settlement or street:
                    self.stdout.write(
                        f"  ФИАС компоненты: город='{city}', район='{area}', поселение='{settlement}', улица='{street}'"
                    )

                # Находим подходящий отдел с использованием ФИАС данных
                department = assignment_service.find_department_for_address(
                    address_for_distribution,
                    city=city,
                    street=street,
                    area=area,
                    settlement=settlement
                )

                if department:
                    if not dry_run:
                        request.responsible_dept = department
                        request.save()

                    distributed_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"  ✓ Назначен отдел: {department.name}"
                        )
                    )
                else:
                    errors_count += 1
                    self.stdout.write(
                        self.style.ERROR(
                            "  ✗ Не найден подходящий отдел"
                        )
                    )

            except NoDepartmentFoundException as e:
                errors_count += 1
                self.stdout.write(
                    self.style.ERROR(f"  ✗ Город не обслуживается: {e}")
                )
            except StreetNotServicedException as e:
                errors_count += 1
                self.stdout.write(
                    self.style.ERROR(f"  ✗ Улица не обслуживается: {e}")
                )
            except InvalidAddressFormatException as e:
                errors_count += 1
                self.stdout.write(
                    self.style.ERROR(f"  ✗ Некорректный адрес: {e}")
                )
            except Exception as e:
                errors_count += 1
                self.stdout.write(
                    self.style.ERROR(f"  ✗ Неожиданная ошибка: {e}")
                )

        # Выводим итоговую статистику
        self.stdout.write("\n" + "="*50)
        self.stdout.write(
            self.style.SUCCESS(f"Распределено заявок: {distributed_count}")
        )
        if errors_count > 0:
            self.stdout.write(
                self.style.ERROR(f"Ошибок: {errors_count}")
            )
        self.stdout.write(f"Обработано всего: {total_requests}")

        # Возвращаем None вместо словаря, чтобы избежать ошибок при использовании команды
        return None

    def _get_address_for_distribution(self, request):
        """
        Получает адрес для распределения с использованием ФИАС данных

        Args:
            request: Объект заявки ServiceRequest

        Returns:
            tuple: (address_string, city, street, area, settlement)
        """
        # Приоритет 1: Структурированный ФИАС адрес
        if request.fias_address:
            components = request.fias_address.get_address_components()
            city = request.fias_address.city_name or components.get('city', '')
            area = request.fias_address.area_name or components.get('area', '')
            settlement = request.fias_address.settlement_name or components.get('settlement', '')
            street = request.fias_address.street_name or components.get('street', '')
            address_string = request.fias_address.get_short_address()
            return address_string, city, street, area, settlement

        # Приоритет 2: Структурированные ФИАС данные в JSON
        if request.service_address_fias_data and isinstance(request.service_address_fias_data, dict):
            fias_data = request.service_address_fias_data
            city = fias_data.get('city_with_type', '') or fias_data.get('city', '')
            area = fias_data.get('area_with_type', '') or fias_data.get('area', '')
            settlement = fias_data.get('settlement_with_type', '') or fias_data.get('settlement', '')
            street = fias_data.get('street_with_type', '') or fias_data.get('street', '')
            address_string = fias_data.get('result', '') or request.service_address
            return address_string, city, street, area, settlement

        # Приоритет 3: Строковый адрес (fallback)
        city = request.get_city_for_distribution()
        street = request.get_street_for_distribution()
        area = ''
        settlement = ''
        address_string = request.get_address_string() or request.service_address
        return address_string, city, street, area, settlement