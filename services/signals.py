"""
Сигналы для автоматического назначения отделов заявкам
"""
import logging
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.db import transaction
from .models import ServiceRequest
from .department_service import DepartmentAssignmentService
from personnel.exceptions import (
    NoDepartmentFoundException,
    StreetNotServicedException,
    MultipleDepartmentsFoundException,
    InvalidAddressFormatException
)

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=ServiceRequest)
def assign_department_to_request(sender, instance, **kwargs):
    """
    Автоматически назначает отдел заявке на основе адреса перед сохранением

    Args:
        sender: Модель отправителя сигнала (ServiceRequest)
        instance: Экземпляр заявки
        **kwargs: Дополнительные аргументы сигнала
    """
    # Назначаем отдел только для новых заявок или если адрес изменился
    if instance.pk is None or _address_changed(instance):
        _assign_department_automatically(instance)


def _assign_department_automatically(instance):
    """Автоматическое назначение отдела для заявки"""
    if not instance.service_address:
        logger.info(f"Заявка {instance.id}: пропуск назначения отдела - отсутствует адрес")
        return

    try:
        # Создаем сервис назначения отделов
        assignment_service = DepartmentAssignmentService()

        # Назначаем отдел на основе адреса
        department = assignment_service.find_department_for_address(
            instance.service_address,
            strategy='first'  # В случае нескольких совпадений выбираем первый
        )

        if department:
            instance.responsible_dept = department
            logger.info(f"Заявка {instance.id}: автоматически назначен отдел '{department.name}' для адреса '{instance.service_address}'")
        else:
            logger.warning(f"Заявка {instance.id}: не удалось найти отдел для адреса '{instance.service_address}'")
            _log_assignment_error(instance, "Не найден подходящий отдел")

    except (NoDepartmentFoundException, StreetNotServicedException,
            MultipleDepartmentsFoundException, InvalidAddressFormatException) as e:
        logger.error(f"Заявка {instance.id}: ошибка назначения отдела для адреса '{instance.service_address}': {e}")
        _log_assignment_error(instance, str(e))

    except Exception as e:
        logger.error(f"Заявка {instance.id}: неожиданная ошибка при назначении отдела: {e}")
        _log_assignment_error(instance, f"Непредвиденная ошибка: {str(e)}")


def _address_changed(instance):
    """Проверяет, изменился ли адрес в заявке"""
    if not instance.pk:
        return True

    try:
        old_instance = ServiceRequest.objects.get(pk=instance.pk)
        return old_instance.service_address != instance.service_address
    except ServiceRequest.DoesNotExist:
        return True


def _log_assignment_error(instance, error_message):
    """Логирует ошибку назначения отдела в заявке"""
    # Можно расширить для сохранения ошибок в отдельную модель логов
    logger.error(f"Ошибка назначения отдела для заявки {instance.id}: {error_message}")

    # Здесь можно добавить дополнительную логику, например:
    # - Сохранение ошибки в поле заметок заявки
    # - Отправка уведомления администратору
    # - Создание записи в таблице логов ошибок

    # Пока просто логируем в консоль
    print(f"ОШИБКА НАЗНАЧЕНИЯ ОТДЕЛА: Заявка {instance.id} - {error_message}")


@receiver(pre_save, sender=ServiceRequest)
def validate_request_address(sender, instance, **kwargs):
    """
    Валидация адреса заявки перед сохранением

    Args:
        sender: Модель отправителя сигнала
        instance: Экземпляр заявки
        **kwargs: Дополнительные аргументы сигнала
    """
    if instance.service_address:
        # Базовая валидация адреса
        if len(instance.service_address.strip()) < 5:
            logger.warning(f"Заявка {instance.id}: подозрительно короткий адрес '{instance.service_address}'")

        # Проверка на наличие города в адресе
        address_lower = instance.service_address.lower()
        city_indicators = ['москва', 'спб', 'питер', 'санкт-петербург', 'екатеринбург', 'новосибирск']

        has_city = any(city in address_lower for city in city_indicators)
        if not has_city:
            logger.info(f"Заявка {instance.id}: адрес '{instance.service_address}' может не содержать название города")