let dateCounter = 0;

function addSpecificDate(date = '', available = true, timeRanges = [], reason = '') {
    const datesList = document.getElementById('dates-list');
    const noDatesMessage = document.getElementById('no-dates-message');

    // Скрываем сообщение "Нет дат"
    if (noDatesMessage) {
        noDatesMessage.style.display = 'none';
    }

    const dateItem = document.createElement('div');
    dateItem.className = 'date-item';
    dateItem.dataset.id = dateCounter++;

    dateItem.innerHTML = `
        <div class="date-inputs">
            <input type="date" class="date-field" placeholder="Дата" value="${date}" onchange="updateSpecificDatesText()">

            <select class="availability-select" onchange="toggleTimeSlots(this); updateSpecificDatesText()">
                <option value="available" ${available ? 'selected' : ''}>Доступна</option>
                <option value="unavailable" ${!available ? 'selected' : ''}>Недоступна</option>
            </select>

            <input type="text" class="reason-field" placeholder="Причина (необязательно)" value="${reason}" oninput="updateSpecificDatesText()">

            <button type="button" class="remove-date-btn" onclick="removeSpecificDate(this)">
                <i class="fas fa-trash"></i> Удалить
            </button>
        </div>

        <div class="time-slots-container" style="display: ${available ? 'block' : 'none'};">
            <div class="time-slots-list">
                ${timeRanges.length > 0 ?
                    timeRanges.map(range => `
                        <div class="time-slot-item">
                            <input type="time" value="${range.start}" onchange="updateSpecificDatesText()">
                            -
                            <input type="time" value="${range.end}" onchange="updateSpecificDatesText()">
                            <button type="button" class="remove-time-slot-btn" onclick="removeTimeSlot(this)">
                                <i class="fas fa-minus"></i>
                            </button>
                        </div>
                    `).join('') :
                    `<div class="time-slot-item">
                        <input type="time" onchange="updateSpecificDatesText()">
                        -
                        <input type="time" onchange="updateSpecificDatesText()">
                        <button type="button" class="remove-time-slot-btn" onclick="removeTimeSlot(this)">
                            <i class="fas fa-minus"></i>
                        </button>
                    </div>`
                }
            </div>
            <button type="button" class="add-time-slot-btn" onclick="addTimeSlot(this)">
                <i class="fas fa-plus"></i> Добавить диапазон
            </button>
        </div>
    `;

    datesList.appendChild(dateItem);
    updateSpecificDatesText();
}

function removeSpecificDate(button) {
    const dateItem = button.closest('.date-item');
    dateItem.remove();

    // Показываем сообщение если нет дат
    const datesList = document.getElementById('dates-list');
    if (datesList.children.length === 1 && datesList.querySelector('.no-dates-message')) {
        datesList.querySelector('.no-dates-message').style.display = 'block';
    }

    updateSpecificDatesText();
}

function toggleTimeSlots(select) {
    const timeSlotsContainer = select.closest('.date-item').querySelector('.time-slots-container');
    const isAvailable = select.value === 'available';
    timeSlotsContainer.style.display = isAvailable ? 'block' : 'none';
    updateSpecificDatesText();
}

function addTimeSlot(button) {
    const timeSlotsList = button.previousElementSibling;
    const timeSlotItem = document.createElement('div');
    timeSlotItem.className = 'time-slot-item';
    timeSlotItem.innerHTML = `
        <input type="time" onchange="updateSpecificDatesText()">
        -
        <input type="time" onchange="updateSpecificDatesText()">
        <button type="button" class="remove-time-slot-btn" onclick="removeTimeSlot(this)">
            <i class="fas fa-minus"></i>
        </button>
    `;
    timeSlotsList.appendChild(timeSlotItem);
    updateSpecificDatesText();
}

function removeTimeSlot(button) {
    button.closest('.time-slot-item').remove();
    updateSpecificDatesText();
}

function updateSpecificDatesText() {
    const datesList = document.getElementById('dates-list');
    const dateItems = datesList.querySelectorAll('.date-item');
    const specificDatesTextarea = document.getElementById('id_specific_dates_text');

    if (!specificDatesTextarea) return;

    const lines = [];

    dateItems.forEach(item => {
        const dateInput = item.querySelector('.date-field');
        const availabilitySelect = item.querySelector('.availability-select');
        const reasonInput = item.querySelector('.reason-field');

        if (!dateInput || !dateInput.value) return;

        const date = dateInput.value;
        const isAvailable = availabilitySelect.value === 'available';
        const reason = reasonInput.value.trim();

        let timePart = '';

        if (isAvailable) {
            const timeSlots = item.querySelectorAll('.time-slot-item');
            const ranges = [];

            timeSlots.forEach(slot => {
                const inputs = slot.querySelectorAll('input[type="time"]');
                if (inputs.length >= 2 && inputs[0].value && inputs[1].value) {
                    ranges.push(`${inputs[0].value}-${inputs[1].value}`);
                }
            });

            if (ranges.length > 0) {
                timePart = ranges.join(', ');
            }
        } else {
            timePart = '(нерабочий день)';
        }

        if (reason) {
            timePart += ` (${reason})`;
        }

        lines.push(`${date}: ${timePart}`);
    });

    specificDatesTextarea.value = lines.join('\n');
}

function addWeekdaySchedule(weekday = '', slots = []) {
    const weekdaysList = document.getElementById('weekdays-list');
    const noWeekdaysMessage = document.getElementById('no-weekdays-message');

    // Скрываем сообщение "Нет дней"
    if (noWeekdaysMessage) {
        noWeekdaysMessage.style.display = 'none';
    }

    const weekdayItem = document.createElement('div');
    weekdayItem.className = 'weekday-item';
    weekdayItem.dataset.id = Date.now();

    const weekdayOptions = [
        {value: 'monday', label: 'Понедельник'},
        {value: 'tuesday', label: 'Вторник'},
        {value: 'wednesday', label: 'Среда'},
        {value: 'thursday', label: 'Четверг'},
        {value: 'friday', label: 'Пятница'},
        {value: 'saturday', label: 'Суббота'},
        {value: 'sunday', label: 'Воскресенье'}
    ];

    const optionsHtml = weekdayOptions.map(opt =>
        `<option value="${opt.value}" ${opt.value === weekday ? 'selected' : ''}>${opt.label}</option>`
    ).join('');

    weekdayItem.innerHTML = `
        <div class="weekday-inputs">
            <select class="weekday-select" onchange="updateDailyScheduleText()">
                ${optionsHtml}
            </select>

            <div class="weekday-slots-container">
                <div class="weekday-slots-list">
                    ${slots.length > 0 ?
                        slots.map(slot => `
                            <div class="slot-item">
                                <input type="time" value="${slot.start}" onchange="updateDailyScheduleText()">
                                -
                                <input type="time" value="${slot.end}" onchange="updateDailyScheduleText()">
                                <button type="button" class="remove-slot-btn" onclick="removeSlot(this)">
                                    <i class="fas fa-minus"></i>
                                </button>
                            </div>
                        `).join('') :
                        `<div class="slot-item">
                            <input type="time" onchange="updateDailyScheduleText()">
                            -
                            <input type="time" onchange="updateDailyScheduleText()">
                            <button type="button" class="remove-slot-btn" onclick="removeSlot(this)">
                                <i class="fas fa-minus"></i>
                            </button>
                        </div>`
                    }
                </div>
                <button type="button" class="add-slot-btn" onclick="addSlot(this)">
                    <i class="fas fa-plus"></i> Добавить слот
                </button>
            </div>

            <button type="button" class="remove-weekday-btn" onclick="removeWeekdaySchedule(this)">
                <i class="fas fa-trash"></i> Удалить день
            </button>
        </div>
    `;

    weekdaysList.appendChild(weekdayItem);
    updateDailyScheduleText();
}

function removeWeekdaySchedule(button) {
    const weekdayItem = button.closest('.weekday-item');
    weekdayItem.remove();

    // Показываем сообщение если нет дней
    const weekdaysList = document.getElementById('weekdays-list');
    if (weekdaysList.children.length === 1 && weekdaysList.querySelector('.no-weekdays-message')) {
        weekdaysList.querySelector('.no-weekdays-message').style.display = 'block';
    }

    updateDailyScheduleText();
}

function addSlot(button) {
    const slotsList = button.previousElementSibling;
    const slotItem = document.createElement('div');
    slotItem.className = 'slot-item';
    slotItem.innerHTML = `
        <input type="time" onchange="updateDailyScheduleText()">
        -
        <input type="time" onchange="updateDailyScheduleText()">
        <button type="button" class="remove-slot-btn" onclick="removeSlot(this)">
            <i class="fas fa-minus"></i>
        </button>
    `;
    slotsList.appendChild(slotItem);
    updateDailyScheduleText();
}

function removeSlot(button) {
    button.closest('.slot-item').remove();
    updateDailyScheduleText();
}

function updateDailyScheduleText() {
    const weekdaysList = document.getElementById('weekdays-list');
    const weekdayItems = weekdaysList.querySelectorAll('.weekday-item');
    const dailyScheduleTextarea = document.getElementById('id_daily_schedule_text');

    if (!dailyScheduleTextarea) return;

    const lines = [];

    weekdayItems.forEach(item => {
        const weekdaySelect = item.querySelector('.weekday-select');
        const slotItems = item.querySelectorAll('.slot-item');

        if (!weekdaySelect || !weekdaySelect.value) return;

        const weekday = weekdaySelect.value;
        const slots = [];

        slotItems.forEach(slot => {
            const inputs = slot.querySelectorAll('input[type="time"]');
            if (inputs.length >= 2 && inputs[0].value && inputs[1].value) {
                slots.push(`${inputs[0].value}-${inputs[1].value}`);
            }
        });

        const slotsStr = slots.length > 0 ? slots.join(', ') : '';
        lines.push(`${weekday}: ${slotsStr}`);
    });

    dailyScheduleTextarea.value = lines.join('\n');
}

// Загружаем существующие даты при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    const specificDatesTextarea = document.getElementById('id_specific_dates_text');
    if (specificDatesTextarea && specificDatesTextarea.value.trim()) {
        const lines = specificDatesTextarea.value.trim().split('\n');

        lines.forEach(line => {
            if (line.trim()) {
                const colonIndex = line.indexOf(':');
                if (colonIndex !== -1) {
                    const date = line.substring(0, colonIndex).trim();
                    let rest = line.substring(colonIndex + 1).trim();

                    let available = true;
                    let timeRanges = [];
                    let reason = '';

                    // Проверяем на нерабочий день
                    if (rest.includes('(нерабочий день)')) {
                        available = false;
                        rest = rest.replace('(нерабочий день)', '').trim();
                    }

                    // Извлекаем причину
                    const reasonMatch = rest.match(/\(([^)]+)\)$/);
                    if (reasonMatch) {
                        reason = reasonMatch[1];
                        rest = rest.replace(/\s*\([^)]+\)$/, '').trim();
                    }

                    // Парсим диапазоны времени
                    if (available && rest) {
                        const ranges = rest.split(',');
                        timeRanges = ranges.map(range => {
                            const times = range.trim().split('-');
                            if (times.length === 2) {
                                return {
                                    start: times[0].trim(),
                                    end: times[1].trim()
                                };
                            }
                            return null;
                        }).filter(range => range !== null);
                    }

                    addSpecificDate(date, available, timeRanges, reason);
                }
            }
        });
    }

    // Загружаем существующее расписание по дням
    const dailyScheduleTextarea = document.getElementById('id_daily_schedule_text');
    if (dailyScheduleTextarea && dailyScheduleTextarea.value.trim()) {
        const lines = dailyScheduleTextarea.value.trim().split('\n');

        lines.forEach(line => {
            if (line.trim()) {
                const colonIndex = line.indexOf(':');
                if (colonIndex !== -1) {
                    const weekday = line.substring(0, colonIndex).trim();
                    const slotsPart = line.substring(colonIndex + 1).trim();

                    let slots = [];
                    if (slotsPart) {
                        const slotStrings = slotsPart.split(',');
                        slots = slotStrings.map(slotStr => {
                            const times = slotStr.trim().split('-');
                            if (times.length === 2) {
                                return {
                                    start: times[0].trim(),
                                    end: times[1].trim()
                                };
                            }
                            return null;
                        }).filter(slot => slot !== null);
                    }

                    addWeekdaySchedule(weekday, slots);
                }
            }
        });
    }
});