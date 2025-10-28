# Система Управления Выездным Обслуживанием (СУВО)

Комплексное Django-приложение для управления заявками на выездное обслуживание с интеграцией Active Directory.

## 🚀 Быстрый старт

### Установка зависимостей
```bash
pip install ldap3 django-cron
```

### Настройка Active Directory
Добавьте настройки в `suvo_project/settings.py`:
```python
AD_SERVER = 'your-domain-controller.company.com'
AD_BASE_DN = 'DC=company,DC=com'
AD_USER_DN = 'CN=service-account,OU=Service Accounts,DC=company,DC=com'
AD_PASSWORD = 'your-password'
```

### Запуск синхронизации
```bash
# Тестирование подключения
python manage.py sync_ad --test-connection

# Полная синхронизация
python manage.py sync_ad

# Тестовый режим
python manage.py sync_ad --dry-run
```

### API синхронизации
```bash
curl -X POST http://127.0.0.1:8000/api/sync-ad/ \
  -d "sync_type=FULL&user=api_user"
```

### Импорт отделов
Для импорта или обновления списка отделов из текстового файла используется команда `import_offices`.

1.  **Подготовьте файл:**
    Убедитесь, что файл `suvo_project/offices.txt` существует и содержит данные в правильном формате. Каждая строка должна соответствовать шаблону:
    ```
    {ID = 35,  name = Отдел по Железнодорожному р-ну (...)}
    ```

2.  **Запустите команду:**
    ```bash
    python manage.py import_offices
    ```
    Команда добавит новые отделы и обновит названия существующих, если они изменились в файле.

## ⚡️ API Эндпоинты

### API получения доступных слотов

**Эндпоинт:** `GET /api/available-dates/`

**Описание:** Возвращает доступные временные слоты для указанного подразделения в заданном диапазоне дат.

**Параметры запроса (Query Parameters):**

*   `department_id` (обязательный, integer): ID подразделения.
*   `start_date` (обязательный, string): Начальная дата в формате `YYYY-MM-DD`.
*   `end_date` (обязательный, string): Конечная дата в формате `YYYY-MM-DD`.
*   `duration` (опциональный, integer): Длительность одной услуги в минутах. По умолчанию 60.

**Пример запроса:**

```bash
curl "http://127.0.0.1:8000/api/available-dates/?department_id=46&start_date=2025-10-21&end_date=2025-10-21"
```

**Пример успешного ответа (HTTP 200 OK):**

```json
{
    "2025-10-21": [
        {"start_time": "10:00", "end_time": "10:30"},
        {"start_time": "10:30", "end_time": "11:00"}
    ]
}
```

**Пример ответа с ошибкой (HTTP 400 Bad Request):**

```json
{"error":"Параметры department_id, start_date и end_date обязательны."}
```

### API создания заявки на бронирование

**Эндпоинт:** `POST /api/create-request/`

**Описание:** Создает новую заявку на бронирование с привязкой к клиенту и выбранному временному слоту. Перед созданием заявки выполняется валидация доступности слота с помощью `BookingService`.

**Формат запроса (JSON Body):**

```json
{
    "client": {
        "fio": "string",            // Обязательное поле: ФИО заявителя
        "phone": "string",          // Обязательное поле: Контактный телефон
        "has_benefit": "boolean",   // Опционально: Наличие льготы на выезд (по умолчанию false)
        "benefit_type": "integer"   // Опционально: ID типа льготы, если has_benefit=true
    },
    "service_name": "string",       // Обязательное поле: Наименование услуги
    "department_id": "integer",     // Обязательное поле: ID подразделения
    "service_address": "string",    // Обязательное поле: Адрес выездного обслуживания (строка)
    "fias_address": "integer",      // Опционально: ID структурированного адреса ФИАС
    "need_car": "boolean",          // Опционально: Потребность в автомобиле (по умолчанию false)
    "is_paid_departure": "boolean", // Опционально: Платный выезд (по умолчанию false, может быть унаследовано от клиента)
    "booking_date": "string",       // Обязательное поле: Дата бронирования в формате YYYY-MM-DD
    "booking_time": "string"        // Обязательное поле: Время бронирования в формате HH:MM
}
```

**Пример успешного запроса:**

```bash
curl -X POST -H "Content-Type: application/json" -H "X-CSRFToken: <ваш_csrf_токен>" -d "{
    \"client\": {
        \"fio\": \"Иванов Иван Иванович\",
        \"phone\": \"79123456789\",
        \"has_benefit\": false
    },
    \"service_name\": \"Консультация по документам\",
    \"department_id\": 48,
    \"service_address\": \"г. Москва, ул. Ленина, д. 1\",
    \"need_car\": false,
    \"is_paid_departure\": false,
    \"booking_date\": \"2025-10-21\",
    \"booking_time\": \"11:00\"
}" http://127.0.0.1:8000/api/create-request/
```
*(Замените `48` на актуальный `department_id` и `2025-10-21`, `11:00` на доступные дату и время.)*

**Пример успешного ответа (HTTP 201 Created):**

```json
{
    "id": 10, // ID созданной заявки
    "service_name": "Консультация по документам",
    "service_address": "г. Москва, ул. Ленина, д. 1",
    "fias_address": null, // Если не был передан fias_address
    "need_car": false,
    "is_paid_departure": false,
    "client": {
        "fio": "Иванов Иван Иванович",
        "phone": "79123456789",
        "has_benefit": false,
        "benefit_type": null
    }
}
```

**Пример ответа с ошибкой валидации (HTTP 400 Bad Request):**

```json
{
    "non_field_errors": [
        "Выбранный слот недоступен или уже занят."
    ]
}
```
или
```json
{
    "client": {
        "phone": [
            "Клиент с таким Контактным телефоном уже существует."
        ]
    }
}
```

**Требования:**

*   **CSRF Token:** Для POST-запросов необходимо передавать CSRF-токен в заголовке `X-CSRFToken`. На веб-странице этот токен можно получить из cookie `csrftoken`.
*   **Доступность слота:** Выбранные `booking_date` и `booking_time` должны соответствовать доступному слоту, определенному `BookingService` для указанного `department_id`.

**Пример ответа с ошибкой валидации (HTTP 400 Bad Request):**

```json
{
   "non_field_errors": [
       "Выбранный слот недоступен или уже занят."
   ]
}
```
или
```json
{
   "client": {
       "phone": [
           "Клиент с таким Контактным телефоном уже существует."
       ]
   }
}
```

**Требования:**

*   **CSRF Token:** Для POST-запросов необходимо передавать CSRF-токен в заголовке `X-CSRFToken`. На веб-странице этот токен можно получить из cookie `csrftoken`.
*   **Доступность слота:** Выбранные `booking_date` и `booking_time` должны соответствовать доступному слоту, определенному `BookingService` для указанного `department_id`.

### API определения подразделения по адресу

**Эндпоинт:** `POST /api/department-by-address/`

**Описание:** Определяет подходящее подразделение МФЦ по заданному адресу, используя внутренний метод `distribute_requests`. Возвращает идентификатор и наименование найденного подразделения.

**Формат запроса (JSON Body):**

```json
{
   "address_string": "string",       // Опционально: Полный адрес в виде строки
   "fias_data": {                    // Опционально: Структурированные данные ФИАС
       "city": "string",             // Город
       "street": "string",           // Улица
       "area": "string",             // Район
       "settlement": "string"        // Поселение
   }
}
```
*   Необходимо указать либо `address_string`, либо `fias_data`. Если указаны оба, `fias_data` имеет приоритет.

**Пример запроса:**

```bash
curl -X POST -H "Content-Type: application/json" -d "{
   \"address_string\": \"г. Рязань, ул. Ленина, д. 1\"
}" http://127.0.0.1:8000/api/department-by-address/
```
или
```bash
curl -X POST -H "Content-Type: application/json" -d "{
   \"fias_data\": {
       \"city\": \"Рязань\",
       \"street\": \"Ленина\"
   }
}" http://127.0.0.1:8000/api/department-by-address/
```

**Пример успешного ответа (HTTP 200 OK):**

```json
{
   "department_id": 48,
   "department_name": "Отдел 1"
}
```

**Пример ответа с ошибкой (HTTP 400 Bad Request):**

```json
{
   "error": "Не удалось определить подходящее подразделение для данного адреса."
}
```

## 📚 Подробная документация
 
 См. [README_AD_SYNC.md](README_AD_SYNC.md) для полной документации по интеграции с Active Directory.