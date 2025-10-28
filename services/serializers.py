from rest_framework import serializers
from .models import Client, ServiceRequest, BenefitType, FiasAddress, DateBooking, AvailabilityGroup
from personnel.models import Department
from .views import BookingService
from datetime import datetime, time, timedelta
from django.utils import timezone
from django.db import transaction # Импортируем transaction
from django.conf import settings # Импортируем settings
import pytz

class BenefitTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = BenefitType
        fields = ['id', 'name', 'description']

from services.fias_service import FiasService # Импортируем FiasService
from services.department_service import DepartmentAssignmentService # Импортируем DepartmentAssignmentService
from personnel.exceptions import (
    NoDepartmentFoundException,
    StreetNotServicedException,
    InvalidAddressFormatException,
    DepartmentAssignmentError
)

class ServiceRequestSerializer(serializers.ModelSerializer):
    applicant_name = serializers.CharField(write_only=True, help_text="ФИО заявителя")
    applicant_phone = serializers.CharField(write_only=True, help_text="Телефон заявителя")
    department_id = serializers.IntegerField(write_only=True, help_text="ID подразделения")
    fias_id = serializers.CharField(required=False, allow_null=True, write_only=True, help_text="GUID ФИАС адреса")
    booking_date = serializers.DateField(write_only=True, help_text="Дата бронирования (YYYY-MM-DD)")
    booking_time = serializers.TimeField(write_only=True, help_text="Время бронирования (HH:MM)")
    service_address = serializers.CharField(required=False, allow_blank=True, help_text="Полный адрес оказания услуги")

    class Meta:
        model = ServiceRequest
        fields = [
            'id', 'service_name', 'department_id', 'service_address', 'fias_address',
            'need_car', 'is_paid_visit', 'benefit_type', 'applicant_name', 'applicant_phone',
            'comments', 'fias_id', 'booking_date', 'booking_time'
        ]
        read_only_fields = ['id']

    def validate(self, data):
        department_id = data.get('department_id')
        fias_id = data.get('fias_id')
        booking_date = data.get('booking_date')
        booking_time = data.get('booking_time')
        service_address = data.get('service_address')

        if not all([department_id, booking_date, booking_time]):
            raise serializers.ValidationError("department_id, booking_date и booking_time обязательны.")

        if not fias_id and not service_address:
            raise serializers.ValidationError("Необходимо указать 'fias_id' или 'service_address'.")

        fias_address_obj = None
        city = None
        street = None
        area = None
        settlement = None

        if fias_id:
            fias_service = FiasService()
            fias_address_obj = fias_service.get_address_by_fias_id(fias_id)
            if not fias_address_obj:
                suggestions = fias_service.dadata.suggest("address", fias_id, count=1)
                if not suggestions or not suggestions[0].get('data', {}).get('fias_id') == fias_id:
                    raise serializers.ValidationError("Адрес с указанным fias_id не найден в системе.")
                enriched_suggestion = fias_service._enrich_suggestion_with_fias(suggestions[0])
                fias_address_obj = fias_service.create_or_update_fias_address(enriched_suggestion)
                if not fias_address_obj:
                    raise serializers.ValidationError("Не удалось создать или обновить FiasAddress.")
            
            data['fias_address'] = fias_address_obj
            data['service_address'] = fias_address_obj.address_string
            city = fias_address_obj.city_name
            street = fias_address_obj.street_name
            area = fias_address_obj.area_name
            settlement = fias_address_obj.settlement_name
        elif service_address:
            assignment_service = DepartmentAssignmentService()
            try:
                parsed_city, parsed_street = assignment_service.parse_address(service_address)
                city = parsed_city
                street = parsed_street
            except InvalidAddressFormatException as e:
                raise serializers.ValidationError(f"Некорректный формат service_address: {e}")


        # # Проверка и назначение отдела на основе адреса (ОТКЛЮЧЕНО для формы бронирования)
        # assignment_service = DepartmentAssignmentService()
        # try:
        #     assigned_department = assignment_service.find_department_for_address(
        #         address=service_address,
        #         city=city,
        #         street=street,
        #         area=area,
        #         settlement=settlement
        #     )
        # except (NoDepartmentFoundException, StreetNotServicedException, InvalidAddressFormatException, DepartmentAssignmentError) as e:
        #     raise serializers.ValidationError(f"Ошибка определения подразделения: {e}")
        # except Exception as e:
        #     raise serializers.ValidationError(f"Внутренняя ошибка при определении подразделения: {e}")

        # if assigned_department.id != department_id:
        #     raise serializers.ValidationError("Указанный department_id не соответствует подразделению, определенному по адресу.")

        if not all([department_id, booking_date, booking_time]):
            raise serializers.ValidationError("department_id, booking_date и booking_time обязательны.")

        try:
            department = Department.objects.get(pk=department_id)
        except Department.DoesNotExist:
            raise serializers.ValidationError("Указанное подразделение не найдено.")
        
        # Проверяем, привязано ли подразделение к активной группе доступности
        availability_group = department.availability_groups.filter(is_active=True).first()
        if not availability_group:
            raise serializers.ValidationError(f"Подразделение '{department.name}' не привязано ни к одной активной группе доступности.")

        # Создаем datetime объекты для проверки
        # Убедимся, что datetime aware, если USE_TZ = True
        if settings.USE_TZ:
            try:
                # Используем часовой пояс, указанный в настройках Django
                tz = pytz.timezone(settings.TIME_ZONE)
                slot_start_datetime = tz.localize(datetime.combine(booking_date, booking_time))
            except pytz.UnknownTimeZoneError:
                raise serializers.ValidationError(f"Неизвестный часовой пояс: {settings.TIME_ZONE}")
        else:
            slot_start_datetime = datetime.combine(booking_date, booking_time)


        # Вычисляем время окончания слота
        # NOTE: service_duration_minutes берется из AvailabilityGroup.
        # Если нужно, чтобы оно могло быть переопределено в заявке,
        # это поле должно быть добавлено в ServiceRequest и сериализатор.
        service_duration = availability_group.service_duration_minutes
        slot_end_datetime = slot_start_datetime + timedelta(minutes=service_duration)

        # Валидация доступности слота с помощью BookingService
        booking_service = BookingService(department)
        available_slots_data = booking_service.get_available_slots(booking_date, booking_date)
        
        # Получаем слоты для конкретной даты
        slots_for_date = available_slots_data.get(booking_date.strftime('%Y-%m-%d'), []) # Используем строковое представление даты

        # Проверяем, что запрошенный слот существует в доступных слотах
        requested_slot_exists = False
        for slot in slots_for_date:
            slot_start_time = datetime.strptime(slot['start_time'], '%H:%M').time()
            slot_end_time = datetime.strptime(slot['end_time'], '%H:%M').time()
            if slot_start_time == booking_time and slot_end_time == slot_end_datetime.time():
                requested_slot_exists = True
                break
        
        if not requested_slot_exists:
            raise serializers.ValidationError("Выбранный слот недоступен или уже занят.")

        # Сохраняем department и calculated start_time/end_time в validated_data
        data['department'] = department
        data['start_time'] = slot_start_datetime
        data['end_time'] = slot_end_datetime
        data['service_time'] = service_duration

        # Здесь мы можем добавить city и street в data, если они были извлечены
        if city:
            data['city'] = city
        if street:
            data['street'] = street

        # Удаляем fias_id из data, чтобы он не мешал созданию ServiceRequest
        data.pop('fias_id', None)

        return data

    @transaction.atomic
    def create(self, validated_data):
        booking_date = validated_data.pop('booking_date')
        booking_time = validated_data.pop('booking_time')
        fias_address_obj = validated_data.pop('fias_address', None)
        # Удаляем city и street из validated_data, так как они не являются полями модели ServiceRequest
        validated_data.pop('city', None)
        validated_data.pop('street', None)

        # Создаем заявку
        service_request = ServiceRequest.objects.create(fias_address=fias_address_obj, **validated_data)

        # Создаем запись в DateBooking
        DateBooking.objects.create(
            service_request=service_request,
            booking_date=booking_date,
            booking_time=booking_time,
            status='PENDING'
        )

        return service_request
