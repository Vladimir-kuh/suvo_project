"""
Unit-тесты для сервиса ActiveDirectoryService
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
from django.test import TestCase
from django.conf import settings
from services.active_directory_service import ActiveDirectoryService
from personnel.models import Employee, SyncLog


class ActiveDirectoryServiceTestCase(TestCase):
    """Тесты для ActiveDirectoryService"""

    def setUp(self):
        """Настройка тестовых данных"""
        # Мокаем настройки AD
        self.mock_settings = {
            'AD_SERVER': 'test-ad.example.com',
            'AD_PORT': 389,
            'AD_USE_SSL': False,
            'AD_BASE_DN': 'DC=example,DC=com',
            'AD_USER_DN': 'CN=test-user,DC=example,DC=com',
            'AD_PASSWORD': 'test-password',
            'AD_USER_FILTER': '(&(objectClass=user)(objectCategory=person))',
            'AD_SEARCH_ATTRIBUTES': ['cn', 'mail', 'userAccountControl'],
            'AD_PAGE_SIZE': 1000
        }

        # Создаем мок данных сотрудника из AD
        self.mock_ad_employees = [
            {
                'dn': 'CN=Иванов Иван Иванович,OU=Users,DC=example,DC=com',
                'fio': 'Иванов Иван Иванович',
                'email': 'ivanov@example.com',
                'is_active': True,
                'user_account_control': 512  # Активный пользователь
            },
            {
                'dn': 'CN=Петров Петр Петрович,OU=Users,DC=example,DC=com',
                'fio': 'Петров Петр Петрович',
                'email': 'petrov@example.com',
                'is_active': False,
                'user_account_control': 514  # Деактивированный пользователь
            }
        ]

    @patch('services.active_directory_service.settings')
    def test_service_initialization_success(self, mock_settings):
        """Тест успешной инициализации сервиса"""
        # Настраиваем мок для settings
        for key, value in self.mock_settings.items():
            setattr(mock_settings, key, value)

        # Создаем сервис
        service = ActiveDirectoryService()

        # Проверяем, что настройки корректно загружены
        self.assertEqual(service.server_address, 'test-ad.example.com')
        self.assertEqual(service.base_dn, 'DC=example,DC=com')
        self.assertEqual(service.user_dn, 'CN=test-user,DC=example,DC=com')

    @patch('services.active_directory_service.settings')
    def test_service_initialization_missing_settings(self, mock_settings):
        """Тест инициализации сервиса с отсутствующими настройками"""
        # Настраиваем неполные настройки
        setattr(mock_settings, 'AD_SERVER', '')

        # Должен возникнуть ValueError
        with self.assertRaises(ValueError) as context:
            ActiveDirectoryService()

        self.assertIn("Не все обязательные настройки Active Directory указаны", str(context.exception))

    @patch('services.active_directory_service.Server')
    @patch('services.active_directory_service.Connection')
    @patch('services.active_directory_service.settings')
    def test_get_employees_success(self, mock_settings, mock_connection_class, mock_server_class):
        """Тест успешного получения сотрудников из AD"""
        # Настраиваем моки
        for key, value in self.mock_settings.items():
            setattr(mock_settings, key, value)

        # Мокаем сервер и подключение
        mock_server = Mock()
        mock_server_class.return_value = mock_server

        mock_connection = Mock()
        mock_connection_class.return_value = mock_connection

        # Мокаем результаты поиска
        mock_entry1 = Mock()
        mock_entry1.distinguishedName = 'CN=Иванов Иван Иванович,OU=Users,DC=example,DC=com'
        mock_entry1.cn = 'Иванов Иван Иванович'
        mock_entry1.mail = 'ivanov@example.com'
        mock_entry1.userAccountControl.value = 512

        mock_entry2 = Mock()
        mock_entry2.distinguishedName = 'CN=Петров Петр Петрович,OU=Users,DC=example,DC=com'
        mock_entry2.cn = 'Петров Петр Петрович'
        mock_entry2.mail = 'petrov@example.com'
        mock_entry2.userAccountControl.value = 514

        mock_connection.entries = [mock_entry1, mock_entry2]
        mock_connection.result = {
            'controls': {
                '1.2.840.113556.1.4.319': {
                    'value': {'cookie': None}
                }
            }
        }

        # Создаем сервис и выполняем тест
        service = ActiveDirectoryService()
        employees = service.get_employees()

        # Проверяем результаты
        self.assertEqual(len(employees), 2)
        self.assertEqual(employees[0]['fio'], 'Иванов Иван Иванович')
        self.assertEqual(employees[0]['email'], 'ivanov@example.com')
        self.assertTrue(employees[0]['is_active'])
        self.assertEqual(employees[1]['fio'], 'Петров Петр Петрович')
        self.assertFalse(employees[1]['is_active'])

    @patch('services.active_directory_service.settings')
    def test_is_account_active(self, mock_settings):
        """Тест проверки активности учетной записи"""
        for key, value in self.mock_settings.items():
            setattr(mock_settings, key, value)

        service = ActiveDirectoryService()

        # Тест активного пользователя (флаг ACCOUNTDISABLE не установлен)
        self.assertTrue(service._is_account_active(512))

        # Тест деактивированного пользователя (флаг ACCOUNTDISABLE установлен)
        self.assertFalse(service._is_account_active(514))

    @patch('services.active_directory_service.Server')
    @patch('services.active_directory_service.Connection')
    @patch('services.active_directory_service.settings')
    def test_test_connection_success(self, mock_settings, mock_connection_class, mock_server_class):
        """Тест успешного тестирования подключения"""
        for key, value in self.mock_settings.items():
            setattr(mock_settings, key, value)

        # Мокаем сервер и подключение
        mock_server = Mock()
        mock_server_class.return_value = mock_server

        mock_connection = Mock()
        mock_connection_class.return_value = mock_connection

        # Мокаем успешный поиск
        mock_entry = Mock()
        mock_entry.cn = 'Test User'
        mock_connection.entries = [mock_entry]
        mock_connection.result = {'controls': {}}

        service = ActiveDirectoryService()
        success, message = service.test_connection()

        self.assertTrue(success)
        self.assertIn("Подключение к Active Directory успешно", message)

    @patch('services.active_directory_service.Server')
    @patch('services.active_directory_service.Connection')
    @patch('services.active_directory_service.settings')
    def test_test_connection_failure(self, mock_settings, mock_connection_class, mock_server_class):
        """Тест неудачного тестирования подключения"""
        for key, value in self.mock_settings.items():
            setattr(mock_settings, key, value)

        # Мокаем ошибку подключения
        mock_server_class.side_effect = Exception("Connection failed")

        service = ActiveDirectoryService()
        success, message = service.test_connection()

        self.assertFalse(success)
        self.assertIn("Ошибка подключения", message)

    @patch('services.active_directory_service.settings')
    def test_create_sync_log(self, mock_settings):
        """Тест создания лога синхронизации"""
        for key, value in self.mock_settings.items():
            setattr(mock_settings, key, value)

        service = ActiveDirectoryService()

        # Создаем лог синхронизации
        sync_log = service.create_sync_log(
            sync_type='FULL',
            triggered_by='test_user',
            is_dry_run=True
        )

        # Проверяем, что лог создан корректно
        self.assertEqual(sync_log.sync_type, 'FULL')
        self.assertEqual(sync_log.triggered_by, 'test_user')
        self.assertTrue(sync_log.is_dry_run)
        self.assertEqual(sync_log.status, 'RUNNING')

    @patch('services.active_directory_service.settings')
    def test_update_sync_log_success(self, mock_settings):
        """Тест обновления лога успешной синхронизации"""
        for key, value in self.mock_settings.items():
            setattr(mock_settings, key, value)

        service = ActiveDirectoryService()

        # Создаем тестовый лог
        sync_log = SyncLog.objects.create(
            sync_type='FULL',
            triggered_by='test_user',
            status='RUNNING'
        )

        # Тестовая статистика
        stats = {
            'total_ad_employees': 100,
            'created': 10,
            'updated': 20,
            'skipped': 70,
            'errors': 0,
            'deactivated': 0
        }

        # Обновляем лог
        service.update_sync_log(sync_log, stats)

        # Проверяем обновления
        sync_log.refresh_from_db()
        self.assertEqual(sync_log.total_processed, 100)
        self.assertEqual(sync_log.created, 10)
        self.assertEqual(sync_log.updated, 20)
        self.assertEqual(sync_log.status, 'SUCCESS')

    @patch('services.active_directory_service.settings')
    def test_update_sync_log_with_errors(self, mock_settings):
        """Тест обновления лога синхронизации с ошибками"""
        for key, value in self.mock_settings.items():
            setattr(mock_settings, key, value)

        service = ActiveDirectoryService()

        # Создаем тестовый лог
        sync_log = SyncLog.objects.create(
            sync_type='FULL',
            triggered_by='test_user',
            status='RUNNING'
        )

        # Тестовая статистика с ошибками
        stats = {
            'total_ad_employees': 100,
            'created': 10,
            'updated': 15,
            'skipped': 70,
            'errors': 5,
            'deactivated': 0
        }

        # Обновляем лог
        service.update_sync_log(sync_log, stats)

        # Проверяем обновления
        sync_log.refresh_from_db()
        self.assertEqual(sync_log.errors, 5)
        self.assertEqual(sync_log.status, 'PARTIAL')


class MockLDAPEntry:
    """Мок объект для имитации LDAP записи"""

    def __init__(self, dn, cn, mail, user_account_control):
        self.distinguishedName = dn
        self.cn = cn
        self.mail = mail
        self.userAccountControl = Mock()
        self.userAccountControl.value = user_account_control


if __name__ == '__main__':
    unittest.main()
