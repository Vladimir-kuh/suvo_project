# services/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from .models import ServiceRequest
from .forms import ServiceRequestForm
from .exceptions import FiasProcessingError, DadataApiError
import logging
from datetime import date, timedelta, datetime, time
from django.db import models
from django.views.decorators.http import require_GET
from .models import AvailabilityGroup, AvailabilityException, DateBooking
from personnel.models import Department

logger = logging.getLogger(__name__)

# --- 1. Журнал Заявок (request_list) ---
def request_list(request):
    """Отображает список всех заявок с возможностью фильтрации по статусу."""
    status_filter = request.GET.get('status', '')
    
    requests_query = ServiceRequest.objects.all()
    
    if status_filter and status_filter != 'ALL':
        requests_query = requests_query.filter(status=status_filter)
        
    requests = requests_query.order_by('-date_created')
    
    # Статусы для кнопок фильтра
    status_choices = [{'value': 'ALL', 'display': 'Все'}] + [{'value': choice[0], 'display': choice[1]} for choice in ServiceRequest.STATUS_CHOICES]
    
    context = {
        'requests': requests,
        'title': 'Журнал Заявок (СУВО)',
        'status_choices': status_choices,
        'active_status': status_filter or 'ALL'
    }
    return render(request, 'services/request_list.html', context)


# --- 2. Создание Заявки (request_create) ---
def request_create(request):
    """
    Обрабатывает форму создания новой заявки.
    """
    if request.method == 'POST':
        form = ServiceRequestForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('request_list')
    else:
        form = ServiceRequestForm()

    context = {
        'title': 'Создание Новой Заявки',
        'form': form,
    }
    return render(request, 'services/request_form.html', context)


# --- 3. Детали Заявки (request_detail) ---
def request_detail(request, pk):
    """
    Заглушка для отображения деталей заявки.
    """
    request_obj = get_object_or_404(ServiceRequest, pk=pk)
    context = {
        'title': f'Детали Заявки №{request_obj.id}',
        'request_obj': request_obj
    }
    return render(request, 'services/request_detail.html', context)


# --- 4. Редактирование Заявки (request_edit) ---
def request_edit(request, pk):
    """
    Обрабатывает редактирование существующей заявки.
    """
    request_obj = get_object_or_404(ServiceRequest, pk=pk)
    if request.method == 'POST':
        form = ServiceRequestForm(request.POST, instance=request_obj)
        if form.is_valid():
            form.save()
            return redirect('request_list')
    else:
        form = ServiceRequestForm(instance=request_obj)

    context = {
        'title': f'Редактирование Заявки №{request_obj.id}',
        'form': form,
        'request_obj': request_obj,
        'is_edit': True
    }
    return render(request, 'services/request_form.html', context)


# --- 5. API автодополнения адресов через Dadata ---
from .fias_service import FiasService

@require_GET
def address_autocomplete(request):
    """
    API endpoint для автодополнения адресов через Dadata с полной информацией ФИАС
    """
    query = request.GET.get('q', '').strip()
    count = int(request.GET.get('count', 10))
    if len(query) < 3:
        return JsonResponse({'suggestions': [], 'error': 'Запрос должен содержать минимум 3 символа'})
    fias_service = FiasService()
    suggestions = fias_service.suggest_address(query, count)
    formatted_suggestions = [
        {
            'value': s.get('value', ''),
            'unrestricted_value': s.get('unrestricted_value', ''),
            'display_text': s.get('display_text', ''),
            'fias_id': s.get('fias_id', ''),
            'fias_level': s.get('fias_level', ''),
            'kladr_id': s.get('kladr_id', ''),
            'postal_code': s.get('postal_code', ''),
            'latitude': s.get('latitude', ''),
            'longitude': s.get('longitude', ''),
            'region': s.get('address_components', {}).get('region', ''),
            'city': s.get('address_components', {}).get('city', ''),
            'street': s.get('address_components', {}).get('street', ''),
            'house': s.get('address_components', {}).get('house', ''),
            'building': s.get('address_components', {}).get('building', ''),
            'apartment': s.get('address_components', {}).get('apartment', ''),
            'fias_data': s.get('full_data', {}),
            'qc': s.get('full_data', {}).get('qc', 0),
            'qc_complete': s.get('full_data', {}).get('qc_complete', 0),
        } for s in suggestions
    ]
    return JsonResponse({'suggestions': formatted_suggestions, 'query': query})


# --- 6. API обработки адреса для заявки ---
@require_GET
def process_address_for_request(request):
    """
    API endpoint для обработки адреса заявки через ФИАС
    """
    address = request.GET.get('address', '').strip()
    if not address:
        return JsonResponse({'success': False, 'error': 'Адрес обязателен для обработки', 'error_type': 'empty_address'}, status=400)
    try:
        fias_service = FiasService()
        result = fias_service.process_address_for_request(address)
        return JsonResponse(result)
    except FiasProcessingError as e:
        return JsonResponse({'success': False, 'error': str(e), 'error_type': e.error_type, 'details': e.details}, status=400)
    except DadataApiError as e:
        return JsonResponse({'success': False, 'error': str(e), 'error_type': 'api_error', 'status_code': e.status_code}, status=502)
    except Exception as e:
        logger.error(f"Неожиданная ошибка в API обработки адреса: {e}")
        return JsonResponse({'success': False, 'error': 'Внутренняя ошибка сервера', 'error_type': 'internal_error'}, status=500)


# --- Booking Service ---
class BookingService:
    """
    Сервис для расчета доступных слотов бронирования с учетом всех правил.
    """
    def __init__(self, department):
        self.department = department
        self.availability_group = department.availability_groups.filter(is_active=True).first()
        if not self.availability_group:
            # Не выбрасываем ошибку, а просто логируем. get_available_slots вернет пустой словарь.
            logger.warning(f"Отдел '{department.name}' не привязан ни к одной активной группе доступности.")

    def get_available_slots(self, start_date, end_date):
        """
        Возвращает словарь с датами и доступными для них слотами.
        """
        if not self.availability_group:
            return {} # Возвращаем пустой словарь, если нет группы доступности
            
        all_slots = {}
        logger.debug(f"--- Starting slot calculation for department {self.department.id} from {start_date} to {end_date} ---")
        
        booking_open_days = self.availability_group.booking_open_days
        today = date.today()
        latest_booking_date = today + timedelta(days=booking_open_days)
        
        current_date = max(start_date, today)
        effective_end_date = min(end_date, latest_booking_date)

        logger.debug(f"Booking window: {today} to {latest_booking_date} (booking_open_days: {booking_open_days})")
        logger.debug(f"Effective calculation range: {current_date} to {effective_end_date}")

        if current_date > effective_end_date:
            logger.debug(f"Effective calculation range is invalid ({current_date} > {effective_end_date}). Returning empty slots.")
            return {}

        booked_slots = self._get_booked_slots(current_date, effective_end_date)
        logger.debug(f"Found booked slots: {booked_slots}")

        all_exceptions = self._get_date_exceptions(current_date, effective_end_date)
        logger.debug(f"Found exceptions in range: {all_exceptions}")

        while current_date <= effective_end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            logger.debug(f"Processing date: {date_str}")
            
            availability_info = self._is_date_available(current_date, all_exceptions.get(current_date, []))
            if not availability_info['available']:
                logger.debug(f"Date {date_str} is NOT available. Reason: {availability_info.get('reason')}")
                current_date += timedelta(days=1)
                continue
            logger.debug(f"Date {date_str} is available.")

            time_intervals = self._get_time_intervals_for_date(current_date)
            if not time_intervals:
                logger.debug(f"No time intervals found for {date_str}.")
                current_date += timedelta(days=1)
                continue
            logger.debug(f"Time intervals for {date_str}: {time_intervals}")

            day_slots = self._generate_slots_from_intervals(time_intervals)
            logger.debug(f"Generated {len(day_slots)} raw slots for {date_str}: {day_slots}")

            date_booked_slots = booked_slots.get(current_date, set())
            available_slots = [slot for slot in day_slots if slot['start_time'] not in date_booked_slots]
            logger.debug(f"Slots after filtering booked ({len(date_booked_slots)} booked): {len(available_slots)} slots remain.")

            time_block_exceptions = [ex for ex in all_exceptions.get(current_date, []) if ex.exception_type == 'TIME_BLOCK' and ex.start_time and ex.end_time]
            if time_block_exceptions:
                available_slots = self._filter_slots_by_time_exceptions(available_slots, time_block_exceptions)
                logger.debug(f"Slots after filtering TIME_BLOCK exceptions: {len(available_slots)} slots remain.")

            if len(date_booked_slots) >= self.availability_group.max_requests_per_day:
                logger.debug(f"Daily limit reached for {date_str}. Removing all slots.")
                available_slots = []

            if available_slots:
                logger.debug(f"Final available slots for {date_str}: {available_slots}")
                all_slots[date_str] = available_slots
            else:
                logger.debug(f"No available slots for {date_str} after all checks.")

            current_date += timedelta(days=1)
            
        logger.debug(f"--- Calculation finished. Total dates with slots: {len(all_slots)} ---")
        return all_slots

    def _is_date_available(self, date_obj, date_exceptions):
        """Проверяет, доступен ли день, с учетом иерархии правил."""
        date_str = date_obj.strftime('%Y-%m-%d')
        logger.debug(f"[_is_date_available] Checking date {date_str} for availability.")

        # 1. Проверка specific_dates
        for spec_date in self.availability_group.specific_dates:
            logger.debug(f"[_is_date_available] Checking specific_date: {spec_date}")
            spec_start_str = spec_date.get('start_date', spec_date.get('date'))
            spec_end_str = spec_date.get('end_date', spec_start_str)
            if not spec_start_str: continue
            spec_start = datetime.strptime(spec_start_str, '%Y-%m-%d').date()
            spec_end = datetime.strptime(spec_end_str, '%Y-%m-%d').date()
            if spec_start <= date_obj <= spec_end:
                if spec_date.get('available') is False:
                    logger.debug(f"[_is_date_available] Date {date_str} blocked by specific_date: {spec_date.get('reason', 'Закрыто по правилу')}")
                    return {'available': False, 'reason': spec_date.get('reason', 'Закрыто по правилу')}
                logger.debug(f"[_is_date_available] Date {date_str} made available by specific_date.")
                return {'available': True}

        # 2. Проверка глобальных исключений
        for ex in date_exceptions:
            logger.debug(f"[_is_date_available] Checking global exception: {ex.title} (type: {ex.exception_type})")
            if ex.exception_type != 'TIME_BLOCK':
                logger.debug(f"[_is_date_available] Date {date_str} blocked by global exception: {ex.title}")
                return {'available': False, 'reason': ex.title}

        # 3. Проверка по дню недели
        weekday_name = date_obj.strftime('%A').lower()
        logger.debug(f"[_is_date_available] Checking weekly_schedule for {weekday_name}")
        if not self.availability_group.weekly_schedule.get(weekday_name, False):
            logger.debug(f"[_is_date_available] Date {date_str} blocked by weekly_schedule.")
            return {'available': False, 'reason': f'Нерабочий день недели ({weekday_name})'}

        return {'available': True}

    def _get_time_intervals_for_date(self, date_obj):
        """Получает рабочие интервалы для даты с учетом специфических дат."""
        date_str = date_obj.strftime('%Y-%m-%d')
        logger.debug(f"[_get_time_intervals_for_date] Getting time intervals for {date_str}.")
        
        # 1. Проверяем, есть ли для этой даты особое расписание в specific_dates
        for spec_date in self.availability_group.specific_dates:
            logger.debug(f"[_get_time_intervals_for_date] Checking specific_date: {spec_date}")
            spec_start_str = spec_date.get('start_date', spec_date.get('date'))
            spec_end_str = spec_date.get('end_date', spec_start_str)
            if not spec_start_str: continue
            spec_start = datetime.strptime(spec_start_str, '%Y-%m-%d').date()
            spec_end = datetime.strptime(spec_end_str, '%Y-%m-%d').date()
            if spec_start <= date_obj <= spec_end:
                if 'time_ranges' in spec_date:
                    logger.debug(f"[_get_time_intervals_for_date] Found specific time_ranges for {date_str} in specific_dates: {spec_date['time_ranges']}")
                    return spec_date['time_ranges']
                logger.debug(f"[_get_time_intervals_for_date] No specific slots found in specific_dates for {date_str}.")
                break

        # 2. Если в specific_dates не найдено кастомных слотов, используем стандартную логику
        weekday_name = date_obj.strftime('%A').lower()
        logger.debug(f"[_get_time_intervals_for_date] Checking daily_schedule for {weekday_name}.")
        if self.availability_group.daily_schedule and weekday_name in self.availability_group.daily_schedule:
            logger.debug(f"[_get_time_intervals_for_date] Found daily_schedule for {weekday_name}: {self.availability_group.daily_schedule[weekday_name]}")
            return self.availability_group.daily_schedule[weekday_name]
        
        return self.availability_group.time_slots

    def _generate_slots_from_intervals(self, intervals):
        """Генерирует слоты из списка временных интервалов."""
        slots = []
        duration = timedelta(minutes=self.availability_group.service_duration_minutes)
        if duration.total_seconds() == 0:
            return []

        for interval in intervals:
            try:
                start_time = datetime.strptime(interval['start'], '%H:%M').time()
                end_time = datetime.strptime(interval['end'], '%H:%M').time()
                
                current_time = datetime.combine(date.today(), start_time)
                end_datetime = datetime.combine(date.today(), end_time)

                while current_time + duration <= end_datetime:
                    slot_end_time = (current_time + duration).time()
                    slots.append({
                        'start_time': current_time.strftime('%H:%M'),
                        'end_time': slot_end_time.strftime('%H:%M'),
                    })
                    current_time += duration
            except (ValueError, KeyError):
                continue
        return slots

    def _get_booked_slots(self, start_date, end_date):
        """Получает все забронированные слоты в диапазоне дат."""
        filters = models.Q(booking_date__range=(start_date, end_date), status__in=['PENDING', 'CONFIRMED'])
        
        if self.availability_group.group_type == 'SHARED':
            filters &= models.Q(service_request__department__in=self.availability_group.departments.all())
        else:
            filters &= models.Q(service_request__department=self.department)
            
        bookings = DateBooking.objects.filter(filters).values('booking_date', 'booking_time')
        
        booked_slots = {}
        for booking in bookings:
            date_obj = booking['booking_date']
            time_str = booking['booking_time'].strftime('%H:%M')
            if date_obj not in booked_slots:
                booked_slots[date_obj] = set()
            booked_slots[date_obj].add(time_str)
            
        return booked_slots

    def _get_date_exceptions(self, start_date, end_date):
        """Получает все исключения, попадающие в диапазон дат."""
        exceptions_query = AvailabilityException.objects.filter(
            is_active=True,
            start_date__lte=end_date,
            end_date__gte=start_date
        ).filter(
            models.Q(departments=self.department) |
            models.Q(availability_groups=self.availability_group) |
            models.Q(availability_groups__isnull=True, departments__isnull=True)
        ).distinct()

        exceptions_by_date = {}
        for ex in exceptions_query:
            current_date = ex.start_date
            while current_date <= ex.end_date:
                if start_date <= current_date <= end_date:
                    if current_date not in exceptions_by_date:
                        exceptions_by_date[current_date] = []
                    exceptions_by_date[current_date].append(ex)
                current_date += timedelta(days=1)
        return exceptions_by_date

    def _filter_slots_by_time_exceptions(self, slots, exceptions):
        """Фильтрует слоты, которые пересекаются с TIME_BLOCK исключениями."""
        if not exceptions:
            return slots

        filtered_slots = []
        for slot in slots:
            is_blocked = False
            slot_start = datetime.strptime(slot['start_time'], '%H:%M').time()
            slot_end = datetime.strptime(slot['end_time'], '%H:%M').time()
            print(f"DEBUG: Processing slot: {slot_start}-{slot_end}")
            
            for ex in exceptions:
                print(f"DEBUG:   Checking exception: {ex.start_time}-{ex.end_time} (Type: {type(ex.start_time)})")
                condition1 = slot_start < ex.end_time
                condition2 = ex.start_time < slot_end
                print(f"DEBUG:   Condition 1 ({slot_start} < {ex.end_time}): {condition1}")
                print(f"DEBUG:   Condition 2 ({ex.start_time} < {slot_end}): {condition2}")
                if condition1 and condition2:
                    is_blocked = True
                    print(f"DEBUG:   Slot {slot_start}-{slot_end} IS BLOCKED by exception {ex.start_time}-{ex.end_time}")
                    break
            
            if not is_blocked:
                filtered_slots.append(slot)
                print(f"DEBUG: Slot {slot_start}-{slot_end} IS NOT BLOCKED.")
            else:
                print(f"DEBUG: Slot {slot_start}-{slot_end} IS BLOCKED and removed.")
                
        return filtered_slots

def booking_view(request):
    departments = Department.objects.all()
    context = {
        'departments': departments,
        'title': 'Выбор времени для записи'
    }
    return render(request, 'services/booking.html', context)




# --- 7. API Синхронизации с Active Directory ---
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from .active_directory_service import ActiveDirectoryService

@require_POST
@csrf_exempt
def api_sync_ad(request):
    """
    API endpoint для синхронизации сотрудников с Active Directory
    """
    try:
        sync_type = request.POST.get('sync_type', 'FULL')
        dry_run = request.POST.get('dry_run', 'false').lower() == 'true'
        user = request.POST.get('user', 'api_user')

        if sync_type not in ['FULL', 'INCREMENTAL', 'TEST']:
            return JsonResponse({'success': False, 'error': 'Неверный тип синхронизации. Допустимые значения: FULL, INCREMENTAL, TEST'}, status=400)

        ad_service = ActiveDirectoryService()
        sync_log = ad_service.create_sync_log(sync_type=sync_type, triggered_by=user, is_dry_run=dry_run)
        stats = ad_service.sync_employees_to_employees(dry_run=dry_run, sync_log=sync_log)
        sync_log.refresh_from_db()
        duration = sync_log.duration()

        response_data = {
            'success': True,
            'message': 'Синхронизация завершена успешно',
            'sync_id': sync_log.id,
            'statistics': {
                'total_processed': stats['total_ad_employees'],
                'created': stats['created'],
                'updated': stats['updated'],
                'deactivated': stats.get('deactivated', 0),
                'skipped': stats['skipped'],
                'errors': stats['errors'],
                'duration_seconds': duration,
                'dry_run': dry_run
            },
            'details': {
                'sync_type': sync_log.sync_type,
                'status': sync_log.status,
                'started_at': sync_log.started_at.isoformat() if sync_log.started_at else None,
                'completed_at': sync_log.completed_at.isoformat() if sync_log.completed_at else None,
                'triggered_by': sync_log.triggered_by
            }
        }
        if sync_log.error_message:
            response_data['error_details'] = sync_log.error_message
        if sync_log.details:
            response_data['sync_details'] = sync_log.details
        return JsonResponse(response_data)
    except ValueError as e:
        return JsonResponse({'success': False, 'error': f'Ошибка конфигурации: {str(e)}'}, status=400)
    except Exception as e:
        logger.error(f"Ошибка API синхронизации AD: {e}")
        return JsonResponse({'success': False, 'error': f'Внутренняя ошибка сервера: {str(e)}'}, status=500)