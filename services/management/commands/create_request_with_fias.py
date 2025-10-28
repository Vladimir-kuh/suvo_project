"""
Команда для создания заявки с адресом ФИАС
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from services.models import ServiceRequest, Client, FiasAddress, BenefitType
from services.fias_service import FiasService
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Создает заявку с адресом ФИАС'

    def add_arguments(self, parser):
        parser.add_argument(
            '--client-fio',
            type=str,
            required=True,
            help='ФИО клиента'
        )
        parser.add_argument(
            '--client-phone',
            type=str,
            required=True,
            help='Телефон клиента'
        )
        parser.add_argument(
            '--address',
            type=str,
            required=True,
            help='Адрес для поиска в ФИАС'
        )
        parser.add_argument(
            '--service-name',
            type=str,
            default='Консультация',
            help='Название услуги'
        )
        parser.add_argument(
            '--create-client',
            action='store_true',
            help='Создать нового клиента если не найден'
        )

    def handle(self, *args, **options):
        client_fio = options.get('client_fio')
        client_phone = options.get('client_phone')
        address = options.get('address')
        service_name = options.get('service_name')
        create_client = options.get('create_client', False)

        self.stdout.write(
            self.style.SUCCESS(
                f"Создание заявки с ФИАС адресом: {address}"
            )
        )

        # Создаем сервис ФИАС
        fias_service = FiasService()

        try:
            # Ищем или создаем клиента
            client = self._get_or_create_client(client_fio, client_phone, create_client)

            # Ищем адрес в ФИАС
            cleaned_address = fias_service.clean_address(address)

            if not cleaned_address:
                raise CommandError(f'Адрес не найден в ФИАС: {address}')

            # Создаем или находим адрес ФИАС
            fias_address = fias_service.create_or_update_fias_address(cleaned_address)

            if not fias_address:
                raise CommandError('Не удалось создать адрес ФИАС')

            # Создаем заявку
            request = ServiceRequest.objects.create(
                client=client,
                service_name=service_name,
                service_quantity=1,
                service_address=fias_address.get_short_address(),
                fias_address=fias_address,
                service_address_fias=fias_address.fias_id,
                service_address_fias_data=fias_address.address_data,
                status='NEW'
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f"✓ Создана заявка №{request.id} с ФИАС адресом"
                )
            )
            self.stdout.write(
                f"  Адрес: {fias_address.get_short_address()}"
            )
            self.stdout.write(
                f"  ФИАС ID: {fias_address.fias_id}"
            )
            self.stdout.write(
                f"  Полная иерархия: {fias_address.get_full_address()}"
            )

        except Exception as e:
            raise CommandError(f'Ошибка создания заявки: {e}')

    def _get_or_create_client(self, fio, phone, create_if_not_found):
        """Получить или создать клиента"""
        try:
            # Пробуем найти существующего клиента
            client = Client.objects.get(phone=phone)
            self.stdout.write(f"Найден существующий клиент: {client.fio}")
            return client
        except Client.DoesNotExist:
            if create_if_not_found:
                # Создаем нового клиента
                client = Client.objects.create(
                    fio=fio,
                    phone=phone,
                    has_benefit=False
                )
                self.stdout.write(f"Создан новый клиент: {client.fio}")
                return client
            else:
                raise CommandError(f'Клиент с телефоном {phone} не найден. Используйте --create-client для создания нового.')