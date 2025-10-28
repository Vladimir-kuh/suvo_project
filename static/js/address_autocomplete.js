// static/js/address_autocomplete.js

class AddressAutocomplete {
    constructor(inputElement) {
        this.input = inputElement;
        this.autocompleteUrl = inputElement.dataset.autocompleteUrl;
        this.debounceTimer = null;
        this.currentQuery = '';
        this.selectedIndex = -1;
        this.suggestions = [];

        this.init();
    }

    init() {
        // Создаем контейнер для выпадающего списка
        this.createDropdown();

        // Добавляем обработчики событий
        this.input.addEventListener('input', (e) => this.onInput(e));
        this.input.addEventListener('keydown', (e) => this.onKeydown(e));
        this.input.addEventListener('focus', () => this.onFocus());
        this.input.addEventListener('blur', () => this.onBlur());

        // Закрываем выпадающий список при клике вне элемента
        document.addEventListener('click', (e) => {
            if (!this.input.contains(e.target) && !this.dropdown.contains(e.target)) {
                this.hideDropdown();
            }
        });
    }

    createDropdown() {
        this.dropdown = document.createElement('div');
        this.dropdown.className = 'address-autocomplete-dropdown';
        this.dropdown.style.cssText = `
            position: absolute;
            top: 100%;
            left: 0;
            right: 0;
            background: white;
            border: 1px solid #ccc;
            border-radius: 4px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            max-height: 200px;
            overflow-y: auto;
            z-index: 1000;
            display: none;
        `;

        this.input.parentNode.style.position = 'relative';
        this.input.parentNode.appendChild(this.dropdown);
    }

    onInput(e) {
        const query = e.target.value.trim();

        // Очищаем предыдущий таймер
        if (this.debounceTimer) {
            clearTimeout(this.debounceTimer);
        }

        // Если запрос слишком короткий, скрываем выпадающий список
        if (query.length < 3) {
            this.hideDropdown();
            return;
        }

        // Устанавливаем новый таймер для задержки запроса
        this.debounceTimer = setTimeout(() => {
            this.fetchSuggestions(query);
        }, 300);
    }

    async fetchSuggestions(query) {
        if (query === this.currentQuery) return;

        this.currentQuery = query;

        try {
            const response = await fetch(`${this.autocompleteUrl}?q=${encodeURIComponent(query)}&count=10`);
            const data = await response.json();
            console.log('Dadata suggestions response:', data); // NEW LOG

            if (data.suggestions && data.suggestions.length > 0) {
                this.suggestions = data.suggestions;
                this.showSuggestions(data.suggestions);
            } else {
                this.hideDropdown();
            }
        } catch (error) {
            console.error('Ошибка при получении предложений адресов:', error);
            this.hideDropdown();
        }
    }

    showSuggestions(suggestions) {
        this.dropdown.innerHTML = '';

        suggestions.forEach((suggestion, index) => {
            const item = document.createElement('div');
            item.className = 'autocomplete-item';
            item.style.cssText = `
                padding: 8px 12px;
                cursor: pointer;
                border-bottom: 1px solid #eee;
            `;
            item.textContent = suggestion.display_text;

            item.addEventListener('click', () => {
                console.log('Autocomplete item clicked. Calling selectSuggestion...'); // NEW LOG
                this.selectSuggestion(suggestion);
            });

            item.addEventListener('mouseenter', () => {
                this.selectedIndex = index;
                this.highlightSelection();
            });

            this.dropdown.appendChild(item);
        });

        this.dropdown.style.display = 'block';
        this.selectedIndex = -1;
    }

    hideDropdown() {
        this.dropdown.style.display = 'none';
        this.selectedIndex = -1;
    }

    highlightSelection() {
        const items = this.dropdown.querySelectorAll('.autocomplete-item');
        items.forEach((item, index) => {
            if (index === this.selectedIndex) {
                item.style.backgroundColor = '#f0f0f0';
            } else {
                item.style.backgroundColor = 'transparent';
            }
        });
    }

    selectSuggestion(suggestion) {
        console.log('selectSuggestion called with suggestion:', suggestion); // NEW LOG
        this.input.value = suggestion.display_text;

        // Сохраняем ФИАС код адреса в скрытое поле формы
        const fiasId = suggestion.fias_id || '';
        console.log('Extracted fiasId from suggestion:', fiasId);
        // Изменяем способ поиска скрытого поля: напрямую по ID, так как оно не находится внутри <form>
        const hiddenFiasField = document.getElementById('fias-address-id');
        if (hiddenFiasField) {
            hiddenFiasField.value = fiasId;
            console.log('address_autocomplete setting hiddenFiasField.value to:', fiasId);
            // Вручную вызываем событие 'change', чтобы обновить состояние bookingApp
            const event = new Event('change');
            hiddenFiasField.dispatchEvent(event);
            console.log('address_autocomplete dispatched change event for fias-address-id');
        } else {
            console.warn('Hidden FIAS field not found with id fias-address-id'); // Обновляем предупреждение
        }

        this.hideDropdown();
        this.input.focus();
    }

    onKeydown(e) {
        if (this.dropdown.style.display === 'none') return;

        switch (e.key) {
            case 'ArrowDown':
                e.preventDefault();
                this.selectedIndex = Math.min(this.selectedIndex + 1, this.suggestions.length - 1);
                this.highlightSelection();
                break;

            case 'ArrowUp':
                e.preventDefault();
                this.selectedIndex = Math.max(this.selectedIndex - 1, -1);
                this.highlightSelection();
                break;

            case 'Enter':
                e.preventDefault();
                if (this.selectedIndex >= 0 && this.selectedIndex < this.suggestions.length) {
                    this.selectSuggestion(this.suggestions[this.selectedIndex]);
                }
                break;

            case 'Escape':
                this.hideDropdown();
                break;
        }
    }

    onFocus() {
        if (this.input.value.trim().length >= 3 && this.suggestions.length > 0) {
            this.showSuggestions(this.suggestions);
        }
    }

    onBlur() {
        // Задержка скрытия, чтобы дать время на клик по элементу списка
        setTimeout(() => {
            this.hideDropdown();
        }, 150);
    }
}

// Инициализация автодополнения для всех полей с классом address-autocomplete
document.addEventListener('DOMContentLoaded', function() {
    const addressInputs = document.querySelectorAll('.address-autocomplete');

    addressInputs.forEach(input => {
        new AddressAutocomplete(input);
    });
});