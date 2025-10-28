"""
Сервис для автоматического назначения отделов на основе адреса
"""
import re
import json
import logging
from typing import Optional
from personnel.models import Department
from personnel.exceptions import (
    NoDepartmentFoundException,
    StreetNotServicedException,
    MultipleDepartmentsFoundException,
)

logger = logging.getLogger(__name__)


class DepartmentAssignmentService:
    """Сервис для автоматического назначения отделов на основе адреса"""

    def find_department_for_address(self, city: str, area: str, street: str, settlement: str) -> Optional[Department]:
        """
        Находит отдел для указанного адреса.
        """
        logger.info(f"Поиск отдела для: город='{city}', район='{area}', поселение='{settlement}', улица='{street}'")

        city = city.lower().strip() if city else ""
        area = area.lower().strip() if area else ""
        street = street.lower().strip() if street else ""
        settlement = settlement.lower().strip() if settlement else ""

        # Ключевые точки для поиска
        search_locations = [loc for loc in [city, area, settlement] if loc]

        if not search_locations:
            raise NoDepartmentFoundException("Не указан ни город, ни район, ни поселение.")

        matching_departments = []
        
        all_departments = Department.objects.exclude(service_areas='{}').exclude(service_areas__isnull=True)

        for dept in all_departments:
            service_cities = dept.get_cities() # Получаем ключи из JSON: ["г Кораблино", "Кораблинский"]
            
            for service_location in service_cities:
                service_location_lower = service_location.lower()
                
                # Проверяем, совпадает ли какая-либо из ключевых точек адреса с зоной обслуживания
                if any(loc in service_location_lower for loc in search_locations):
                    
                    service_streets = dept.get_streets_for_city(service_location)
                    
                    if not service_streets: # Если для зоны улицы не указаны, отдел подходит
                        if dept not in matching_departments:
                            matching_departments.append(dept)
                    elif street and any(s.lower() in street for s in service_streets): # Если улицы указаны, проверяем
                        if dept not in matching_departments:
                            matching_departments.append(dept)

        if not matching_departments:
            raise NoDepartmentFoundException(f"Не найдено отделов для '{', '.join(search_locations)}'")

        if len(matching_departments) > 1:
            logger.warning(f"Найдено несколько подходящих отделов: {[d.name for d in matching_departments]}")
            # Возвращаем первый, как и было в старой логике
            return matching_departments[0]
            
        return matching_departments[0]
