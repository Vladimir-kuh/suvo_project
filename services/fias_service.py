# services/fias_service.py

from dadata import Dadata
from django.conf import settings
from django.utils import timezone
from .models import FiasAddress
from .exceptions import FiasProcessingError, DadataApiError
import logging
import re

logger = logging.getLogger(__name__)


class FiasService:
    """Расширенный сервис для работы с ФИАС адресами"""

    def __init__(self):
        self.api_key = settings.DADATA_API_KEY
        self.secret_key = settings.DADATA_SECRET_KEY
        self.dadata = Dadata(self.api_key, self.secret_key)

        # Шаблоны для парсинга адресов
        self.ADDRESS_PATTERNS = [
            r'^(.+?),\s*ул\.?\s+(.+?)(?:,|\s*д\.?\s*\d+|$)',
            r'^(.+?),\s*пр\.?\s+(.+?)(?:,|\s*д\.?\s*\d+|$)',
            r'^(.+?),\s*пер\.?\s+(.+?)(?:,|\s*д\.?\s*\d+|$)',
            r'^(.+?),\s*бул\.?\s+(.+?)(?:,|\s*д\.?\s*\d+|$)',
            r'^(.+?),\s*ш\.?\s+(.+?)(?:,|\s*д\.?\s*\d+|$)',
            r'^(.+?),\s*пл\.?\s+(.+?)(?:,|\s*д\.?\s*\d+|$)',
        ]

    def suggest_address(self, query, count=10):
        """
        Получает предложения адресов от Dadata с полной информацией ФИАС

        Args:
            query (str): Поисковый запрос
            count (int): Количество результатов

        Returns:
            list: Список предложений с полной информацией ФИАС
        """
        try:
            result = self.dadata.suggest("address", query, count=count)

            # Обрабатываем каждое предложение для извлечения полной информации ФИАС
            enriched_suggestions = []
            for suggestion in result:
                enriched = self._enrich_suggestion_with_fias(suggestion)
                enriched_suggestions.append(enriched)

            return enriched_suggestions
        except Exception as e:
            logger.error(f"Ошибка при запросе к Dadata API: {e}")
            return []

    def _enrich_suggestion_with_fias(self, suggestion):
        """
        Обогащает предложение адреса дополнительной информацией ФИАС

        Args:
            suggestion (dict): Исходное предложение от Dadata

        Returns:
            dict: Обогащенное предложение
        """
        data = suggestion.get('data', {})

        # Извлекаем компоненты адреса
        address_components = self._extract_address_components(data)

        return {
            'value': suggestion.get('value', ''),
            'unrestricted_value': suggestion.get('unrestricted_value', suggestion.get('value', '')),
            'display_text': suggestion.get('unrestricted_value', suggestion.get('value', '')),

            # ФИАС идентификаторы
            'fias_id': data.get('fias_id', ''),
            'fias_level': data.get('fias_level', ''),

            # Детальные компоненты ФИАС
            'region_fias_id': data.get('region_fias_id', ''),
            'area_fias_id': data.get('area_fias_id', ''),
            'city_fias_id': data.get('city_fias_id', ''),
            'settlement_fias_id': data.get('settlement_fias_id', ''),
            'street_fias_id': data.get('street_fias_id', ''),
            'house_fias_id': data.get('house_fias_id', ''),

            # КЛАДР идентификаторы
            'kladr_id': data.get('kladr_id', ''),

            # Компоненты адреса
            'address_components': address_components,

            # Почтовый индекс
            'postal_code': data.get('postal_code', ''),

            # Координаты
            'latitude': data.get('geo_lat', ''),
            'longitude': data.get('geo_lon', ''),

            # Полные данные для создания объекта FiasAddress
            'full_data': data
        }

    def _extract_address_components(self, data):
        """
        Извлекает компоненты адреса из данных Dadata

        Args:
            data (dict): Данные адреса от Dadata

        Returns:
            dict: Компоненты адреса
        """
        return {
            'region': data.get('region_with_type', ''),
            'area': data.get('area_with_type', ''),
            'city': data.get('city_with_type', ''),
            'settlement': data.get('settlement_with_type', ''),
            'street': data.get('street_with_type', ''),
            'house': data.get('house', ''),
            'building': data.get('block', ''),
            'apartment': '',  # Dadata не всегда предоставляет квартиру отдельно
            'postal_code': data.get('postal_code', '')
        }

    def clean_address(self, address):
        """
        Очищает и стандартизирует адрес через Dadata с получением полной информации ФИАС

        Args:
            address (str): Исходный адрес

        Returns:
            dict: Стандартизированный адрес с полной информацией ФИАС или None

        Raises:
            DadataApiError: При ошибке API DaData
            FiasProcessingError: При ошибке обработки данных ФИАС
        """
        if not address or not isinstance(address, str):
            raise FiasProcessingError("Адрес не может быть пустым", error_type="empty_address")

        try:
            result = self.dadata.clean("address", address.strip())

            if not result:
                logger.warning("API DaData вернул пустой результат")
                return None

            if not result.get('data'):
                logger.warning("API DaData не вернул данные адреса")
                return None

            return self._enrich_suggestion_with_fias(result)

        except Exception as e:
            logger.error(f"Ошибка при очистке адреса через Dadata: {e}")
            if isinstance(e, (FiasProcessingError, DadataApiError)):
                raise
            raise DadataApiError(f"Ошибка API DaData: {str(e)}") from e

    def create_or_update_fias_address(self, suggestion_data):
        """
        Создает или обновляет объект FiasAddress на основе данных от Dadata

        Args:
            suggestion_data (dict): Обогащенные данные предложения адреса

        Returns:
            FiasAddress: Объект адреса ФИАС
        """
        fias_id = suggestion_data.get('fias_id', '')

        if not fias_id:
            return None

        # Ищем существующий адрес
        fias_address, created = FiasAddress.objects.get_or_create(
            fias_id=fias_id,
            defaults={
                'address_string': suggestion_data.get('unrestricted_value', ''),
                'address_data': suggestion_data.get('address_components', {}),
                'kladr_id': suggestion_data.get('kladr_id', ''),
                'fias_level': suggestion_data.get('fias_level', ''),
                'region_fias_id': suggestion_data.get('region_fias_id', ''),
                'area_fias_id': suggestion_data.get('area_fias_id', ''),
                'city_fias_id': suggestion_data.get('city_fias_id', ''),
                'settlement_fias_id': suggestion_data.get('settlement_fias_id', ''),
                'street_fias_id': suggestion_data.get('street_fias_id', ''),
                'house_fias_id': suggestion_data.get('house_fias_id', ''),
                'postal_code': suggestion_data.get('postal_code', ''),
                'latitude': suggestion_data.get('latitude', ''),
                'longitude': suggestion_data.get('longitude', ''),
                'is_valid': True,
                'last_verified': timezone.now()
            }
        )

        if not created:
            # Обновляем данные существующего адреса
            fias_address.address_string = suggestion_data.get('unrestricted_value', '')
            fias_address.address_data = suggestion_data.get('address_components', {})
            fias_address.last_verified = timezone.now()
            fias_address.save()

        return fias_address

    def parse_address_string(self, address_string):
        """
        Парсит строковое представление адреса и извлекает компоненты

        Args:
            address_string (str): Строка адреса

        Returns:
            dict: Компоненты адреса
        """
        if not address_string or not isinstance(address_string, str):
            return {}

        # Нормализуем адрес
        address = address_string.strip().lower()
        address = re.sub(r'\s+', ' ', address)

        components = {
            'region': '',
            'city': '',
            'street': '',
            'house': '',
            'building': '',
            'apartment': ''
        }

        # Ищем регион/область
        regions = [
            'московская обл', 'ленинградская обл', 'свердловская обл',
            'рязанская обл', 'республика татарстан', 'краснодарский край'
        ]

        for region in regions:
            if region in address:
                components['region'] = region
                break

        # Ищем город
        cities = [
            'москва', 'санкт-петербург', 'екатеринбург', 'рязань',
            'казань', 'краснодар', 'новосибирск'
        ]

        for city in cities:
            if city in address:
                components['city'] = city
                break

        # Ищем улицу (ул, пр, пер, бул, ш, пл)
        for pattern in self.ADDRESS_PATTERNS:
            match = re.match(pattern, address)
            if match:
                components['street'] = match.group(2)
                break

        # Ищем номер дома
        house_match = re.search(r'д\.?\s*(\d+)', address)
        if house_match:
            components['house'] = house_match.group(1)

        return components

    def validate_address_structure(self, address_data):
        """
        Валидирует структуру адреса ФИАС

        Args:
            address_data (dict): Данные адреса

        Returns:
            bool: Корректна ли структура адреса
        """
        required_fields = ['region', 'city']
        return all(field in address_data for field in required_fields)

    def get_address_by_fias_id(self, fias_id):
        """
        Получает адрес по ФИАС ID из локальной базы или через Dadata.
        """
        if not fias_id:
            return None

        try:
            # 1. Попытка найти в локальной базе
            fias_address_obj = FiasAddress.objects.get(fias_id=fias_id)
            return fias_address_obj
        except FiasAddress.DoesNotExist:
            logger.info(f"FiasAddress с ID {fias_id} не найден в локальной базе. Запрос к Dadata.")
            try:
                # 2. Если нет в локальной базе, ищем через Dadata API find_by_id
                # Dadata find_by_id возвращает список, берем первый элемент
                suggestions = self.dadata.find_by_id("address", fias_id)
                
                if suggestions and suggestions[0].get('data', {}).get('fias_id') == fias_id:
                    # Обогащаем предложение полной информацией ФИАС
                    enriched_suggestion = self._enrich_suggestion_with_fias(suggestions[0])
                    # Создаем или обновляем FiasAddress в локальной базе
                    fias_address_obj = self.create_or_update_fias_address(enriched_suggestion)
                    if fias_address_obj:
                        logger.info(f"FiasAddress с ID {fias_id} успешно получен из Dadata и сохранен.")
                        return fias_address_obj
                    else:
                        logger.error(f"Не удалось создать или обновить FiasAddress для fias_id: {fias_id}")
                        return None
                else:
                    logger.warning(f"Dadata API не вернул адрес для fias_id: {fias_id}")
                    return None
            except Exception as e:
                logger.error(f"Ошибка при запросе к Dadata API find_by_id для fias_id {fias_id}: {e}")
                raise DadataApiError(f"Ошибка API DaData при поиске по fias_id: {str(e)}") from e
        except Exception as e:
            logger.error(f"Неожиданная ошибка при получении FiasAddress для fias_id {fias_id}: {e}")
            raise

    def search_addresses(self, **filters):
        """
        Поиск адресов ФИАС по различным критериям

        Args:
            **filters: Критерии поиска

        Returns:
            QuerySet: Результаты поиска
        """
        queryset = FiasAddress.objects.all()

        if 'city' in filters:
            queryset = queryset.filter(address_data__city__icontains=filters['city'])

        if 'street' in filters:
            queryset = queryset.filter(address_data__street__icontains=filters['street'])

        if 'postal_code' in filters:
            queryset = queryset.filter(postal_code=filters['postal_code'])

        return queryset

    def format_address_for_display(self, fias_address):
        """
        Форматирует адрес для отображения пользователю

        Args:
            fias_address (FiasAddress): Объект адреса ФИАС

        Returns:
            str: Форматированная строка адреса
        """
        return fias_address.get_short_address()

    def format_address_for_storage(self, fias_address):
        """
        Форматирует адрес для хранения в заявке

        Args:
            fias_address (FiasAddress): Объект адреса ФИАС

        Returns:
            dict: Данные для хранения в заявке
        """
        return {
            'address_string': fias_address.get_short_address(),
            'fias_data': fias_address.get_address_components(),
            'fias_id': fias_address.fias_id,
            'kladr_id': fias_address.kladr_id,
            'postal_code': fias_address.postal_code
        }

    def process_address_for_request(self, address_string, request_obj=None):
        """
        Полная обработка адреса для заявки: парсинг через DaData, создание/обновление FiasAddress,
        обновление данных заявки

        Args:
            address_string (str): Входная строка адреса
            request_obj (ServiceRequest, optional): Объект заявки для обновления

        Returns:
            dict: Результат обработки с данными адреса или ошибками

        Raises:
            FiasProcessingError: При ошибках обработки ФИАС
            DadataApiError: При ошибках API DaData
        """
        if not address_string or not isinstance(address_string, str):
            raise FiasProcessingError("Адрес не может быть пустым", error_type="empty_address")

        try:
            # 1. Сначала пробуем получить предложения автодополнения
            suggestions = self.suggest_address(address_string.strip(), count=5)

            if suggestions:
                # Используем лучшее предложение для обработки
                best_suggestion = suggestions[0]
                logger.info(f"Используем лучшее предложение автодополнения: {best_suggestion.get('unrestricted_value', '')}")

                # 2. Проверяем качество распознавания из предложения
                data = best_suggestion.get('full_data', {})
                qc = data.get('qc', 0) if data.get('qc') is not None else 0
                qc_complete = data.get('qc_complete', 0) if data.get('qc_complete') is not None else 0

                # Если адрес не полностью распознан (qc > 0 или qc_complete > 0)
                if qc > 0 or qc_complete > 0:
                    raise FiasProcessingError(
                        'Адрес распознан частично. Требуется уточнение.',
                        error_type='partial_recognition',
                        details={
                            'qc': qc,
                            'qc_complete': qc_complete,
                            'unparsed_parts': data.get('unparsed_parts'),
                            'partial_data': best_suggestion
                        }
                    )

                # 3. Создание или обновление объекта FiasAddress
                fias_address = self.create_or_update_fias_address(best_suggestion)

                if not fias_address:
                    raise FiasProcessingError("Не удалось создать объект адреса ФИАС", error_type="fias_creation_failed")

                # 4. Формирование полного структурированного адреса по ФИАС
                structured_address = self._build_full_fias_structure(best_suggestion)

                # 5. Обновление заявки, если передана
                if request_obj:
                    self._update_request_with_fias_data(request_obj, fias_address, structured_address)

                return {
                    'success': True,
                    'fias_address': fias_address,
                    'structured_address': structured_address,
                    'address_string': fias_address.get_short_address(),
                    'fias_id': fias_address.fias_id,
                    'coordinates': {
                        'lat': fias_address.latitude,
                        'lon': fias_address.longitude
                    } if fias_address.latitude and fias_address.longitude else None
                }
            else:
                # Если нет предложений, пробуем clean_address как fallback
                logger.warning(f"Нет предложений автодополнения для адреса: {address_string}")
                cleaned_data = self.clean_address(address_string.strip())

                if cleaned_data:
                    # Используем данные из clean_address
                    data = cleaned_data.get('full_data', {})
                    qc = data.get('qc', 0) if data.get('qc') is not None else 0
                    qc_complete = data.get('qc_complete', 0) if data.get('qc_complete') is not None else 0

                    if qc > 0 or qc_complete > 0:
                        raise FiasProcessingError(
                            'Адрес распознан частично. Требуется уточнение.',
                            error_type='partial_recognition',
                            details={
                                'qc': qc,
                                'qc_complete': qc_complete,
                                'unparsed_parts': data.get('unparsed_parts'),
                                'partial_data': cleaned_data
                            }
                        )

                    fias_address = self.create_or_update_fias_address(cleaned_data)
                    if fias_address:
                        structured_address = self._build_full_fias_structure(cleaned_data)

                        if request_obj:
                            self._update_request_with_fias_data(request_obj, fias_address, structured_address)

                        return {
                            'success': True,
                            'fias_address': fias_address,
                            'structured_address': structured_address,
                            'address_string': fias_address.get_short_address(),
                            'fias_id': fias_address.fias_id,
                            'coordinates': {
                                'lat': fias_address.latitude,
                                'lon': fias_address.longitude
                            } if fias_address.latitude and fias_address.longitude else None
                        }

                # Если ничего не получилось, создаем базовый адрес без ФИАС данных
                raise FiasProcessingError(
                    "Не удалось распознать адрес. Создан базовый адрес без данных ФИАС.",
                    error_type="no_recognition",
                    details={'original_address': address_string}
                )

        except (FiasProcessingError, DadataApiError):
            # Передаем исключения дальше
            raise
        except Exception as e:
            logger.error(f"Неожиданная ошибка обработки адреса: {e}")
            raise FiasProcessingError(f'Внутренняя ошибка обработки адреса: {str(e)}', error_type='internal_error') from e

    def _build_full_fias_structure(self, cleaned_data):
        """
        Строит полный структурированный адрес по ФИАС на основе данных DaData

        Args:
            cleaned_data (dict): Очищенные данные от DaData

        Returns:
            dict: Полная структура адреса ФИАС
        """
        data = cleaned_data.get('full_data', {})

        # Базовая структура
        structured = {
            "source": cleaned_data.get('value', ''),
            "result": cleaned_data.get('unrestricted_value', ''),
            "postal_code": data.get('postal_code', ''),
            "country": data.get('country', 'Россия'),
            "country_iso_code": data.get('country_iso_code', 'RU'),
            "federal_district": data.get('federal_district', ''),
            "region_fias_id": data.get('region_fias_id', ''),
            "region_kladr_id": data.get('region_kladr_id', ''),
            "region_iso_code": data.get('region_iso_code', ''),
            "region_with_type": data.get('region_with_type', ''),
            "region_type": data.get('region_type', ''),
            "region_type_full": data.get('region_type_full', ''),
            "region": data.get('region', ''),
            "area_fias_id": data.get('area_fias_id', ''),
            "area_kladr_id": data.get('area_kladr_id', ''),
            "area_with_type": data.get('area_with_type', ''),
            "area_type": data.get('area_type', ''),
            "area_type_full": data.get('area_type_full', ''),
            "area": data.get('area', ''),
            "city_fias_id": data.get('city_fias_id', ''),
            "city_kladr_id": data.get('city_kladr_id', ''),
            "city_with_type": data.get('city_with_type', ''),
            "city_type": data.get('city_type', ''),
            "city_type_full": data.get('city_type_full', ''),
            "city": data.get('city', ''),
            "city_area": data.get('city_area', ''),
            "city_district_fias_id": data.get('city_district_fias_id', ''),
            "city_district_kladr_id": data.get('city_district_kladr_id', ''),
            "city_district_with_type": data.get('city_district_with_type', ''),
            "city_district_type": data.get('city_district_type', ''),
            "city_district_type_full": data.get('city_district_type_full', ''),
            "city_district": data.get('city_district', ''),
            "settlement_fias_id": data.get('settlement_fias_id', ''),
            "settlement_kladr_id": data.get('settlement_kladr_id', ''),
            "settlement_with_type": data.get('settlement_with_type', ''),
            "settlement_type": data.get('settlement_type', ''),
            "settlement_type_full": data.get('settlement_type_full', ''),
            "settlement": data.get('settlement', ''),
            "street_fias_id": data.get('street_fias_id', ''),
            "street_kladr_id": data.get('street_kladr_id', ''),
            "street_with_type": data.get('street_with_type', ''),
            "street_type": data.get('street_type', ''),
            "street_type_full": data.get('street_type_full', ''),
            "street": data.get('street', ''),
            "stead_fias_id": data.get('stead_fias_id', ''),
            "stead_kladr_id": data.get('stead_kladr_id', ''),
            "stead_cadnum": data.get('stead_cadnum', ''),
            "stead_type": data.get('stead_type', ''),
            "stead_type_full": data.get('stead_type_full', ''),
            "stead": data.get('stead', ''),
            "house_fias_id": data.get('house_fias_id', ''),
            "house_kladr_id": data.get('house_kladr_id', ''),
            "house_cadnum": data.get('house_cadnum', ''),
            "house_type": data.get('house_type', ''),
            "house_type_full": data.get('house_type_full', ''),
            "house": data.get('house', ''),
            "house_flat_count": data.get('house_flat_count', ''),
            "block_type": data.get('block_type', ''),
            "block_type_full": data.get('block_type_full', ''),
            "block": data.get('block', ''),
            "entrance": data.get('entrance', ''),
            "floor": data.get('floor', ''),
            "flat_fias_id": data.get('flat_fias_id', ''),
            "flat_cadnum": data.get('flat_cadnum', ''),
            "flat_type": data.get('flat_type', ''),
            "flat_type_full": data.get('flat_type_full', ''),
            "flat": data.get('flat', ''),
            "flat_area": data.get('flat_area', ''),
            "square_meter_price": data.get('square_meter_price', ''),
            "flat_price": data.get('flat_price', ''),
            "postal_box": data.get('postal_box', ''),
            "room_type": data.get('room_type', ''),
            "room_type_full": data.get('room_type_full', ''),
            "room": data.get('room', ''),
            "fias_id": data.get('fias_id', ''),
            "fias_code": data.get('fias_code', ''),
            "fias_level": data.get('fias_level', ''),
            "fias_actuality_state": data.get('fias_actuality_state', ''),
            "kladr_id": data.get('kladr_id', ''),
            "geoname_id": data.get('geoname_id', ''),
            "capital_marker": data.get('capital_marker', ''),
            "okato": data.get('okato', ''),
            "oktmo": data.get('oktmo', ''),
            "tax_office": data.get('tax_office', ''),
            "tax_office_legal": data.get('tax_office_legal', ''),
            "timezone": data.get('timezone', ''),
            "geo_lat": data.get('geo_lat', ''),
            "geo_lon": data.get('geo_lon', ''),
            "beltway_hit": data.get('beltway_hit', ''),
            "beltway_distance": data.get('beltway_distance', ''),
            "qc_geo": data.get('qc_geo', ''),
            "qc_complete": data.get('qc_complete', ''),
            "qc_house": data.get('qc_house', ''),
            "qc": data.get('qc', ''),
            "unparsed_parts": data.get('unparsed_parts', ''),
            "metro": data.get('metro', ''),
        }

        # Добавляем административное деление
        structured["divisions"] = {
            "administrative": {
                "area": data.get('area_with_type', ''),
                "city": {
                    "fias_id": data.get('city_fias_id', ''),
                    "kladr_id": data.get('city_kladr_id', ''),
                    "type": data.get('city_type', ''),
                    "type_full": data.get('city_type_full', ''),
                    "name": data.get('city', ''),
                    "name_with_type": data.get('city_with_type', '')
                },
                "city_district": data.get('city_district_with_type', ''),
                "settlement": data.get('settlement_with_type', ''),
                "planning_structure": data.get('planning_structure', '')
            }
        }

        return structured

    def _update_request_with_fias_data(self, request_obj, fias_address, structured_address):
        """
        Обновляет данные заявки с информацией ФИАС

        Args:
            request_obj (ServiceRequest): Объект заявки
            fias_address (FiasAddress): Объект адреса ФИАС
            structured_address (dict): Структурированные данные ФИАС
        """
        # Обновляем поля заявки
        request_obj.fias_address = fias_address
        request_obj.service_address_fias_data = structured_address
        request_obj.service_address_fias = fias_address.fias_id
        request_obj.service_address = fias_address.get_short_address()

        # Сохраняем изменения
        request_obj.save()