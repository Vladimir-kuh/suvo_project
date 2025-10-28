# services/api_views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import AvailabilityGroup, DateBooking, BenefitType
from personnel.models import Department
from .views import BookingService
from datetime import datetime, timedelta
from .serializers import ServiceRequestSerializer, BenefitTypeSerializer
from services.department_service import DepartmentAssignmentService
from services.fias_service import FiasService
from personnel.exceptions import (
    NoDepartmentFoundException,
    StreetNotServicedException,
    InvalidAddressFormatException,
    DepartmentAssignmentError
)

class BenefitTypeListAPIView(APIView):
    """
    API для получения списка типов льгот.
    """
    def get(self, request, *args, **kwargs):
        benefit_types = BenefitType.objects.all()
        serializer = BenefitTypeSerializer(benefit_types, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class AvailableDatesAPIView(APIView):
    """
    API для получения доступных дат и слотов для записи в определенном диапазоне.
    """

    def get(self, request, *args, **kwargs):
        department_id = request.query_params.get('department_id')
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        duration = int(request.query_params.get('duration', 60))

        if not all([department_id, start_date_str, end_date_str]):
            return Response(
                {"error": "Параметры department_id, start_date и end_date обязательны."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            department = Department.objects.get(pk=department_id)
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except Department.DoesNotExist:
            return Response({"error": "Указанный отдел не найден."}, status=status.HTTP_404_NOT_FOUND)
        except ValueError:
            return Response(
                {"error": "Неверный формат даты. Используйте YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            booking_service = BookingService(department)
            available_dates = booking_service.get_available_slots(start_date, end_date)
            return Response(available_dates, status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ServiceRequestCreateAPIView(APIView):
    """
    API для создания новой заявки на бронирование.
    """
    def post(self, request, *args, **kwargs):
        serializer = ServiceRequestSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DepartmentByAddressAPIView(APIView):
    """
    API для определения подходящего подразделения по адресу.
    Принимает строку адреса или структурированные данные ФИАС.
    """
    def post(self, request, *args, **kwargs):
        fias_id = request.data.get('fias_id')

        if not fias_id:
            return Response(
                {"error": "Необходимо указать 'fias_id'."},
                status=status.HTTP_400_BAD_REQUEST
            )

        assignment_service = DepartmentAssignmentService()
        fias_service = FiasService()

        try:
            # Получаем объект FiasAddress по fias_id
            fias_address_obj = fias_service.get_address_by_fias_id(fias_id)
            if not fias_address_obj:
                # Если адреса нет в локальной базе, получаем его из Dadata и сохраняем
                suggestions = fias_service.dadata.suggest("address", fias_id, count=1)
                if not suggestions or not suggestions[0].get('data', {}).get('fias_id') == fias_id:
                     return Response(
                        {"error": "Адрес с указанным fias_id не найден в системе."},
                        status=status.HTTP_404_NOT_FOUND
                    )
                # Обогащаем предложение полной информацией ФИАС
                enriched_suggestion = fias_service._enrich_suggestion_with_fias(suggestions[0])
                fias_address_obj = fias_service.create_or_update_fias_address(enriched_suggestion)
                if not fias_address_obj:
                     return Response(
                        {"error": "Не удалось создать или обновить FiasAddress."},
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR
                    )

            # Извлекаем компоненты адреса из объекта FiasAddress
            city = fias_address_obj.city_name
            street = fias_address_obj.street_name
            area = fias_address_obj.area_name
            settlement = fias_address_obj.settlement_name
            address_string = fias_address_obj.address_string

            department = assignment_service.find_department_for_address(
                city=city,
                street=street,
                area=area,
                settlement=settlement
            )

            if department:
                return Response({
                    "department_id": department.id,
                    "department_name": department.name
                }, status=status.HTTP_200_OK)
            else:
                return Response(
                    {"error": "Не удалось определить подходящее подразделение для данного адреса."},
                    status=status.HTTP_404_NOT_FOUND
                )

        except (NoDepartmentFoundException, StreetNotServicedException, InvalidAddressFormatException, DepartmentAssignmentError) as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": f"Внутренняя ошибка сервера: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            if department:
                return Response({
                    "department_id": department.id,
                    "department_name": department.name
                }, status=status.HTTP_200_OK)
            else:
                return Response(
                    {"error": "Не удалось определить подходящее подразделение для данного адреса."},
                    status=status.HTTP_404_NOT_FOUND
                )

        except (NoDepartmentFoundException, StreetNotServicedException, InvalidAddressFormatException, DepartmentAssignmentError) as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": f"Внутренняя ошибка сервера: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
