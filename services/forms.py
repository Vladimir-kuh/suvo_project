"""
Формы для админки системы доступности дат
"""
from django import forms
from django.contrib import admin
from .models import AvailabilityGroup, AvailabilityException, ServiceRequest, Client, BenefitType
from personnel.models import Department


class AvailabilityGroupForm(forms.ModelForm):
    """
    Форма для создания/редактирования групп доступности.
    Реализует логику выбора подразделений и типа группы.
    """

    # Выбор подразделений
    selected_departments = forms.ModelMultipleChoiceField(
        queryset=Department.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        label="Выберите подразделения",
        help_text="Выберите одно или несколько подразделений для группировки"
    )

    # Выбор типа группы
    group_type_choice = forms.ChoiceField(
        choices=[
            ('SHARED', 'Общие слоты - бронирование в одном отделе блокирует время во всех отделах группы'),
            ('INDIVIDUAL', 'Индивидуальные слоты - каждый отдел имеет свои настройки и бронирования')
        ],
        widget=forms.RadioSelect,
        initial='INDIVIDUAL',
        label="Тип использования слотов",
        help_text="Определяет, как будут использоваться временные слоты в группе"
    )

    class Meta:
        model = AvailabilityGroup
        fields = ['name', 'description', 'is_active', 'group_type_choice', 'selected_departments']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Если редактируем существующую группу, предзаполняем выбранные отделы
        if self.instance and self.instance.pk:
            self.fields['selected_departments'].initial = self.instance.departments.all()
            self.fields['group_type_choice'].initial = self.instance.group_type

    def clean_selected_departments(self):
        """Валидация выбранных подразделений"""
        departments = self.cleaned_data.get('selected_departments')
        if not departments:
            raise forms.ValidationError("Необходимо выбрать хотя бы одно подразделение (ТО)")
        return departments

    def save(self, commit=True):
        instance = super().save(commit=False)

        # Устанавливаем тип группы
        instance.group_type = self.cleaned_data['group_type_choice']

        if commit:
            instance.save()
            # Сохраняем выбранные подразделения
            instance.departments.set(self.cleaned_data['selected_departments'])

            # Для индивидуальных групп создаем индивидуальные настройки
            if instance.group_type == 'INDIVIDUAL':
                self._create_individual_settings(instance)

        return instance

    def _create_individual_settings(self, group):
        """Создает индивидуальные настройки для каждого отдела в группе"""
        # NOTE: AvailabilitySettings модель была удалена
        # Эта функциональность будет реализована позже при необходимости
        pass


class AvailabilityGroupAdminForm(AvailabilityGroupForm):
    """
    Специальная форма для админки групп доступности
    """

    # Дополнительные поля для расписания
    booking_open_days = forms.IntegerField(
        min_value=1,
        max_value=365,
        initial=7,
        label="Дни открытия бронирования",
        help_text="За сколько дней открывается бронирование"
    )

    max_requests_per_day = forms.IntegerField(
        min_value=1,
        max_value=100,
        initial=10,
        label="Максимум заявок в день",
        help_text="Максимальное количество заявок на один день"
    )

    service_duration_minutes = forms.IntegerField(
        min_value=15,
        max_value=480,
        initial=60,
        label="Время обслуживания (мин)",
        help_text="Длительность одного обслуживания в минутах"
    )

    # Поле для специфических дат с диапазонами времени
    specific_dates_text = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 8}),
        required=False,
        label="Специфические даты",
        help_text="""Укажите даты с диапазонами времени:
2025-01-01: 09:00-10:00, 14:00-15:00 (Новый год)
2025-01-02: (нерабочий день)
2025-05-09: 10:00-11:00 (День Победы)""",
        initial=""
    )

    # Поле для индивидуального расписания по дням
    daily_schedule_text = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 10}),
        required=False,
        label="Индивидуальное расписание по дням",
        help_text="""Укажите слоты для каждого дня отдельно:
monday: 09:00-10:00, 10:00-11:00
tuesday: 11:00-12:00, 12:00-13:00
wednesday: 09:00-10:00
thursday: 12:00-13:00, 13:00-14:00
friday: 09:00-10:00, 14:00-15:00
saturday: (выходной)
sunday: (выходной)""",
        initial="""
monday: 
tuesday: 
wednesday: 
thursday: 
friday: 
"""
    )
    
    class Meta:
        model = AvailabilityGroup
        fields = ['name', 'description', 'is_active', 'group_type_choice', 'selected_departments',
                  'booking_open_days', 'max_requests_per_day', 'service_duration_minutes', 'daily_schedule_text', 'specific_dates_text']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Предзаполняем поля из существующей группы
        if self.instance and self.instance.pk:
            self.fields['booking_open_days'].initial = self.instance.booking_open_days
            self.fields['max_requests_per_day'].initial = self.instance.max_requests_per_day
            self.fields['service_duration_minutes'].initial = self.instance.service_duration_minutes

            # Конвертируем индивидуальное расписание в текстовый формат
            if self.instance.daily_schedule:
                daily_text = []
                weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
                for weekday in weekdays:
                    if weekday in self.instance.daily_schedule:
                        slots = self.instance.daily_schedule[weekday]
                        if slots:
                            slot_strings = [f"{slot.get('start', '')}-{slot.get('end', '')}" for slot in slots]
                            daily_text.append(f"{weekday}: {', '.join(slot_strings)}")
                        else:
                            daily_text.append(f"{weekday}:")
                    else:
                        daily_text.append(f"{weekday}:")
                self.fields['daily_schedule_text'].initial = "\n".join(daily_text)

            # Конвертируем специфические даты в текстовый формат
            if self.instance.specific_dates:
                dates_text = []
                for date_info in self.instance.specific_dates:
                    date_str = date_info.get('date', '')
                    available = date_info.get('available', True)
                    time_ranges = date_info.get('time_ranges', [])
                    reason = date_info.get('reason', '')

                    if available and time_ranges:
                        range_strings = [f"{r.get('start', '')}-{r.get('end', '')}" for r in time_ranges]
                        time_part = ', '.join(range_strings)
                    elif not available:
                        time_part = '(нерабочий день)'
                    else:
                        time_part = ''

                    if reason:
                        time_part += f" ({reason})"

                    dates_text.append(f"{date_str}: {time_part}")

                self.fields['specific_dates_text'].initial = "\n".join(dates_text)

    def clean_specific_dates_text(self):
        """Валидация и парсинг специфических дат с диапазонами времени"""
        dates_text = self.cleaned_data['specific_dates_text'].strip()
        if not dates_text:
            return []

        specific_dates = []
        lines = dates_text.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Разделяем дату и остальную часть
            if ':' not in line:
                raise forms.ValidationError(f"Строка должна содержать двоеточие: {line}")

            date_part, rest_part = line.split(':', 1)
            date_part = date_part.strip()
            rest_part = rest_part.strip()

            # Валидация формата даты
            try:
                from datetime import datetime
                datetime.strptime(date_part, '%Y-%m-%d')
            except ValueError:
                raise forms.ValidationError(f"Неверный формат даты: {date_part}. Используйте формат YYYY-MM-DD")

            # Парсим диапазоны времени и комментарий
            time_ranges = []
            comment = ""

            # Ищем комментарий в скобках
            if '(' in rest_part and ')' in rest_part:
                time_part, comment_part = rest_part.rsplit('(', 1)
                time_part = time_part.strip()
                comment = comment_part.rstrip(')').strip()
                rest_part = time_part
            else:
                rest_part = rest_part

            # Парсим диапазоны времени
            if rest_part and rest_part != '(нерабочий день)':
                range_strings = [r.strip() for r in rest_part.split(',')]
                for range_str in range_strings:
                    if range_str:
                        if '-' in range_str:
                            start, end = range_str.split('-', 1)
                            start = start.strip()
                            end = end.strip()

                            # Валидация формата времени
                            try:
                                if len(start) == 5 and len(end) == 5 and start[2] == ':' and end[2] == ':':
                                    time_ranges.append({'start': start, 'end': end})
                                else:
                                    raise forms.ValidationError(f"Неверный формат диапазона: {range_str}. Используйте формат HH:MM-HH:MM")
                            except:
                                raise forms.ValidationError(f"Неверный формат диапазона: {range_str}")
                        else:
                            raise forms.ValidationError(f"Диапазон должен содержать дефис: {range_str}")

            # Определяем доступность
            available = len(time_ranges) > 0

            specific_dates.append({
                'date': date_part,
                'available': available,
                'time_ranges': time_ranges,
                'reason': comment
            })

        return specific_dates

    def clean_daily_schedule_text(self):
        """Валидация и парсинг индивидуального расписания по дням"""
        schedule_text = self.cleaned_data['daily_schedule_text'].strip()
        if not schedule_text:
            return {}

        daily_schedule = {}
        lines = schedule_text.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if ':' not in line:
                raise forms.ValidationError(f"Строка должна содержать двоеточие: {line}")

            weekday, slots_part = line.split(':', 1)
            weekday = weekday.strip().lower()
            slots_part = slots_part.strip()

            # Проверяем корректность дня недели
            valid_weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
            if weekday not in valid_weekdays:
                raise forms.ValidationError(f"Неверный день недели: {weekday}")

            # Парсим слоты для этого дня
            slots = []
            if slots_part:  # Если есть слоты
                slot_strings = [s.strip() for s in slots_part.split(',')]
                for slot_str in slot_strings:
                    if slot_str:  # Пропускаем пустые
                        if '-' in slot_str:
                            start, end = slot_str.split('-', 1)
                            start = start.strip()
                            end = end.strip()

                            # Валидация формата времени
                            try:
                                if len(start) == 5 and len(end) == 5 and start[2] == ':' and end[2] == ':':
                                    slots.append({'start': start, 'end': end})
                                else:
                                    raise forms.ValidationError(f"Неверный формат слота: {slot_str}. Используйте формат HH:MM-HH:MM")
                            except:
                                raise forms.ValidationError(f"Неверный формат слота: {slot_str}")
                        else:
                            raise forms.ValidationError(f"Слот должен содержать дефис: {slot_str}")

            daily_schedule[weekday] = slots

        return daily_schedule

    def save(self, commit=True):
        instance = super().save(commit=False)

        # Устанавливаем тип группы
        instance.group_type = self.cleaned_data['group_type_choice']

        # Сохраняем дополнительные поля
        instance.booking_open_days = self.cleaned_data['booking_open_days']
        instance.max_requests_per_day = self.cleaned_data['max_requests_per_day']
        instance.service_duration_minutes = self.cleaned_data['service_duration_minutes']
        daily_schedule = self.cleaned_data['daily_schedule_text']
        instance.daily_schedule = daily_schedule

        # Автоматически обновляем weekly_schedule на основе daily_schedule
        weekly_schedule = {}
        for day, slots in daily_schedule.items():
            weekly_schedule[day] = bool(slots)  # True, если есть слоты, иначе False
        instance.weekly_schedule = weekly_schedule

        # Сохраняем специфические даты
        instance.specific_dates = self.cleaned_data['specific_dates_text']

        if commit:
            instance.save()
            # Сохраняем выбранные подразделения
            instance.departments.set(self.cleaned_data['selected_departments'])

            # Для индивидуальных групп создаем индивидуальные настройки
            if instance.group_type == 'INDIVIDUAL':
                self._create_individual_settings(instance)

        return instance


class AvailabilityExceptionForm(forms.ModelForm):
    """
    Форма для исключений доступности с расширенными возможностями
    """

    class Meta:
        model = AvailabilityException
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Делаем поля времени обязательными только для блокировки времени
        if self.instance and self.instance.pk:
            if self.instance.exception_type == 'TIME_BLOCK':
                self.fields['start_time'].required = True
                self.fields['end_time'].required = True


class ServiceRequestForm(forms.ModelForm):
    """
    Форма для создания и редактирования заявок
    """

    class Meta:
        model = ServiceRequest
        fields = [
            'applicant_name', 'applicant_phone', 'service_name', 'department',
            'status', 'assigned_employee', 'assigned_driver', 'service_address', 'start_time', 'end_time',
            'is_paid_visit', 'benefit_type', 'need_car', 'comments',
            'payment_date', 'payment_details', 'fias_address'
        ]
        widgets = {
            'service_address': forms.TextInput(attrs={
                'class': 'address-autocomplete',
                'data-autocomplete-url': '/api/address-autocomplete/'
            }),
            'start_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'fias_address': forms.HiddenInput(),
            'status': forms.Select(attrs={'class': 'select-with-search'}),
            'department': forms.Select(attrs={'class': 'select-with-search'}),
            'assigned_employee': forms.Select(attrs={'class': 'select-with-search'}),
            'assigned_driver': forms.Select(attrs={'class': 'select-with-search'}),
            'benefit_type': forms.Select(attrs={'class': 'select-with-search'}),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fias_address'].required = False


class ServiceRequestAdminForm(forms.ModelForm):
    """
    Форма для админки заявок с кастомными виджетами
    """
    class Meta:
        model = ServiceRequest
        fields = '__all__'
        widgets = {
            'status': forms.Select(attrs={'class': 'select2-admin'}),
            'benefit_type': forms.Select(attrs={'class': 'select2-admin'}),
        }


class ClientForm(forms.ModelForm):
    """
    Форма для создания и редактирования клиентов
    """
    is_paid_departure = forms.BooleanField(
        required=False,
        label="Платный выезд",
        widget=forms.CheckboxInput(attrs={'class': 'paid-departure-checkbox'})
    )
    has_benefit = forms.BooleanField(
        required=False,
        label="Наличие льготы",
        widget=forms.CheckboxInput(attrs={'class': 'benefit-checkbox'})
    )
    benefit_type = forms.ModelChoiceField(
        queryset=BenefitType.objects.all(),
        required=False,
        label="Тип льготы",
        widget=forms.Select(attrs={'class': 'benefit-type-select'})
    )

    class Meta:
        model = Client
        fields = ['fio', 'phone', 'has_benefit', 'benefit_type']
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'phone-input'}),
        }
