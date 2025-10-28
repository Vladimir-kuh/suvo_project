# services/urls.py

from django.urls import path
from . import views, auth_views
from .api_views import AvailableDatesAPIView, ServiceRequestCreateAPIView, DepartmentByAddressAPIView, BenefitTypeListAPIView

urlpatterns = [
    # Журнал Заявок (Главный экран диспетчера)
    path('', views.request_list, name='request_list'),

    # Форма создания новой заявки
    path('new/', views.request_create, name='request_create'),

    # Детализация заявки
    path('<int:pk>/', views.request_detail, name='request_detail'),

    # Редактирование заявки
    path('<int:pk>/edit/', views.request_edit, name='request_edit'),

    # API автодополнения адресов через Dadata
    path('api/address-autocomplete/', views.address_autocomplete, name='address_autocomplete'),

    # API обработки адреса для заявки
    path('api/process-address/', views.process_address_for_request, name='process_address'),

    # API синхронизации с Active Directory
    path('api/sync-ad/', views.api_sync_ad, name='api_sync_ad'),

    # Страница для выбора свободных временных слотов
    path('booking/', views.booking_view, name='booking_view'),

    # API для получения доступных дат
    path('api/available-dates/', AvailableDatesAPIView.as_view(), name='api_available_dates'),
    # API для создания новой заявки на бронирование
    path('api/create-request/', ServiceRequestCreateAPIView.as_view(), name='api_create_request'),
    # API для определения подразделения по адресу
    path('api/department-by-address/', DepartmentByAddressAPIView.as_view(), name='api_department_by_address'),
    # API для получения списка типов льгот
    path('api/benefit-types/', BenefitTypeListAPIView.as_view(), name='api_benefit_types'),
    # Маршруты для аутентификации
    path('login/', auth_views.login_view, name='login'),
    path('logout/', auth_views.logout_view, name='logout'),
]