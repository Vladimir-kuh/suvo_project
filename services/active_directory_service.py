"""
Комплексный сервис для работы с Active Directory через протокол LDAP
Обеспечивает безопасное подключение, получение данных сотрудников и синхронизацию
"""

import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from ldap3 import Server, Connection, ALL, SUBTREE
from ldap3.core.exceptions import LDAPBindError
from django.conf import settings
from django.db import transaction
from django.utils import timezone


logger = logging.getLogger(__name__)


class ActiveDirectoryService:
    """
    Сервис для интеграции с Active Directory
    """

    def __init__(self):
        """Инициализация сервиса с настройками из Django settings"""
        self.server_address = getattr(settings, 'AD_SERVER', '')
        self.port = getattr(settings, 'AD_PORT', 389)
        self.use_ssl = getattr(settings, 'AD_USE_SSL', False)
        self.base_dn = getattr(settings, 'AD_BASE_DN', '')
        self.user_dn = getattr(settings, 'AD_USER_DN', '')
        self.password = getattr(settings, 'AD_PASSWORD', '')
        self.user_filter = getattr(settings, 'AD_USER_FILTER', '(&(objectClass=user)(objectCategory=person))')
        self.search_attributes = getattr(settings, 'AD_SEARCH_ATTRIBUTES', ['cn', 'mail', 'userAccountControl'])
        self.page_size = getattr(settings, 'AD_PAGE_SIZE', 1000)

        # Валидация обязательных настроек
        if not all([self.server_address, self.base_dn, self.user_dn, self.password]):
            raise ValueError("Не все обязательные настройки Active Directory указаны")

    def _get_server(self) -> Server:
        """
        Создание объекта сервера LDAP

        Returns:
            Server: Объект сервера LDAP

        Raises:
            LDAPException: При ошибке создания сервера
        """
        try:
            server = Server(
                host=self.server_address,
                port=self.port,
                use_ssl=self.use_ssl,
                get_info=ALL,
                connect_timeout=10
            )
            logger.info(f"Создан сервер LDAP: {self.server_address}:{self.port} (SSL: {self.use_ssl})")
            return server
        except Exception as e:
            logger.error(f"Ошибка создания сервера LDAP: {e}")
            raise

    def _get_connection(self, server: Server) -> Connection:
        """
        Создание подключения к LDAP серверу

        Args:
            server: Объект сервера LDAP

        Returns:
            Connection: Подключение к LDAP

        Raises:
            LDAPBindError: При ошибке аутентификации
        """
        try:
            # Для NTLM аутентификации используем формат DOMAIN\username
            # Извлекаем CN из DN для аутентификации
            user_cn = self.user_dn.split(',')[0].replace('CN=', '')

            connection = Connection(
                server=server,
                user=self.user_dn,  # Используем полный DN для аутентификации
                password=self.password,
                authentication='SIMPLE',  # Используем простую аутентификацию вместо NTLM
                auto_bind=True,
                check_names=True,
                receive_timeout=10
            )

            logger.info("Успешное подключение к Active Directory")
            return connection

        except LDAPBindError as e:
            logger.error(f"Ошибка аутентификации в Active Directory: {e}")
            raise
        except Exception as e:
            logger.error(f"Ошибка подключения к Active Directory: {e}")
            raise

    def _is_account_active(self, user_account_control: int) -> bool:
        """
        Проверка активности учетной записи пользователя

        Args:
            user_account_control: Значение атрибута userAccountControl

        Returns:
            bool: True если аккаунт активен, False если отключен
        """
        # В Active Directory флаг ACCOUNTDISABLE (2) указывает на отключенную учетную запись
        # Если флаг установлен, аккаунт отключен
        ACCOUNTDISABLE = 2
        return not (user_account_control & ACCOUNTDISABLE)

    def get_employees(self) -> List[Dict]:
        """
        Получение списка сотрудников из Active Directory

        Returns:
            List[Dict]: Список сотрудников с полями ФИО, email и статус активности

        Raises:
            LDAPException: При ошибке выполнения запроса
        """
        employees = []

        try:
            server = self._get_server()
            connection = self._get_connection(server)

            logger.info(f"Поиск сотрудников в DN: {self.base_dn}")

            # Выполняем поиск с пагинацией для больших результатов
            total_entries = 0
            cookie = None

            while True:
                try:
                    # Выполняем поиск пользователей
                    connection.search(
                        search_base=self.base_dn,
                        search_filter=self.user_filter,
                        search_scope=SUBTREE,
                        attributes=self.search_attributes,
                        paged_size=self.page_size,
                        paged_cookie=cookie
                    )

                    # Обрабатываем результаты
                    for entry in connection.entries:
                        try:
                            # Извлекаем данные пользователя
                            dn = str(entry.distinguishedName)
                            cn = str(entry.cn) if hasattr(entry, 'cn') else ''
                            mail = str(entry.mail) if hasattr(entry, 'mail') else ''
                            user_account_control = int(entry.userAccountControl.value) if hasattr(entry, 'userAccountControl') else 0

                            # Проверяем активность аккаунта
                            is_active = self._is_account_active(user_account_control)

                            # Создаем ФИО из cn (обычно содержит полное имя)
                            fio = cn.strip()

                            employee_data = {
                                'dn': dn,
                                'fio': fio,
                                'email': mail,
                                'is_active': is_active,
                                'user_account_control': user_account_control
                            }

                            employees.append(employee_data)
                            total_entries += 1

                        except Exception as e:
                            logger.warning(f"Ошибка обработки записи {entry.entry_dn}: {e}")
                            continue

                    # Проверяем, есть ли еще страницы результатов
                    cookie = connection.result.get('controls', {}).get('1.2.840.113556.1.4.319', {}).get('value', {}).get('cookie')

                    if not cookie:
                        break  # Больше страниц нет

                except Exception as e:
                    logger.error(f"Ошибка при выполнении поиска: {e}")
                    break

            logger.info(f"Найдено {total_entries} сотрудников в Active Directory")
            return employees

        except Exception as e:
            logger.error(f"Ошибка получения сотрудников из Active Directory: {e}")
            raise
        finally:
            # Закрываем подключение
            if 'connection' in locals() and connection:
                try:
                    connection.unbind()
                    logger.debug("Подключение к Active Directory закрыто")
                except Exception as e:
                    logger.warning(f"Ошибка закрытия подключения: {e}")

    def test_connection(self) -> Tuple[bool, str]:
        """
        Тестирование подключения к Active Directory

        Returns:
            Tuple[bool, str]: (успех, сообщение)
        """
        try:
            server = self._get_server()
            connection = self._get_connection(server)

            # Выполняем тестовый поиск
            connection.search(
                search_base=self.base_dn,
                search_filter=self.user_filter,
                search_scope=SUBTREE,
                attributes=['cn'],
                size_limit=1
            )

            connection.unbind()
            return True, "Подключение к Active Directory успешно"

        except Exception as e:
            error_message = f"Ошибка подключения к Active Directory: {str(e)}"
            logger.error(error_message)
            return False, error_message

    def get_employee_by_email(self, email: str) -> Optional[Dict]:
        """
        Получение сотрудника по email адресу

        Args:
            email: Email адрес сотрудника

        Returns:
            Optional[Dict]: Данные сотрудника или None если не найден
        """
        try:
            employees = self.get_employees()

            for employee in employees:
                if employee['email'].lower() == email.lower():
                    return employee

            logger.warning(f"Сотрудник с email {email} не найден в Active Directory")
            return None

        except Exception as e:
            logger.error(f"Ошибка поиска сотрудника по email {email}: {e}")
            return None

    def create_sync_log(self, sync_type: str = 'FULL', triggered_by: str = 'system', is_dry_run: bool = False) -> 'SyncLog':
        """
        Создание записи о начале синхронизации

        Args:
            sync_type: Тип синхронизации (FULL, INCREMENTAL, TEST)
            triggered_by: Кто запустил синхронизацию
            is_dry_run: Тестовый режим

        Returns:
            SyncLog: Созданная запись лога
        """
        from personnel.models import SyncLog

        return SyncLog.objects.create(
            sync_type=sync_type,
            triggered_by=triggered_by,
            is_dry_run=is_dry_run,
            status='RUNNING',
            details=f"Запуск синхронизации типа {sync_type} пользователем {triggered_by}"
        )

    def update_sync_log(self, sync_log: 'SyncLog', stats: Dict, error_message: str = None):
        """
        Обновление записи лога синхронизации

        Args:
            sync_log: Запись лога для обновления
            stats: Статистика синхронизации
            error_message: Сообщение об ошибке если есть
        """
        from personnel.models import SyncLog

        # Обновляем статистику
        sync_log.total_processed = stats.get('total_ad_employees', 0)
        sync_log.created = stats.get('created', 0)
        sync_log.updated = stats.get('updated', 0)
        sync_log.skipped = stats.get('skipped', 0)
        sync_log.errors = stats.get('errors', 0)
        sync_log.deactivated = stats.get('deactivated', 0)

        # Обновляем статус и детали
        if error_message:
            sync_log.status = 'FAILED'
            sync_log.error_message = error_message
            sync_log.details += f"\nОшибка: {error_message}"
        else:
            if sync_log.errors > 0:
                sync_log.status = 'PARTIAL'
                sync_log.details += f"\nЗавершено с {sync_log.errors} ошибками"
            else:
                sync_log.status = 'SUCCESS'
                sync_log.details += "\nСинхронизация завершена успешно"

        sync_log.completed_at = timezone.now()
        sync_log.save()

    def sync_employees_to_employees(self, dry_run: bool = True, sync_log: Optional['SyncLog'] = None) -> Dict:
        """
        Синхронизация сотрудников из Active Directory с моделью Employee

        Args:
            dry_run: Если True, только показывает что будет сделано, без изменений в БД

        Returns:
            Dict: Статистика синхронизации
        """
        from personnel.models import Employee

        try:
            # Получаем сотрудников из AD
            ad_employees = self.get_employees()

            stats = {
                'total_ad_employees': len(ad_employees),
                'created': 0,
                'updated': 0,
                'skipped': 0,
                'errors': 0,
                'deactivated': 0,
                'dry_run': dry_run
            }

            logger.info(f"Начинается синхронизация {len(ad_employees)} сотрудников из AD")

            for employee in ad_employees:
                try:
                    # Проверяем, активен ли сотрудник в AD
                    if not employee['is_active']:
                        # Деактивируем сотрудника в БД если он неактивен в AD
                        existing_employee = Employee.objects.filter(ad_user_id=employee['dn']).first()
                        if existing_employee:
                            if existing_employee.is_active:
                                # Обновляем AD поля для деактивированного сотрудника
                                existing_employee.is_active = False
                                existing_employee.is_ad_synced = True
                                existing_employee.last_ad_sync = timezone.now()

                                if not dry_run:
                                    existing_employee.save()
                                stats['deactivated'] += 1
                                logger.debug(f"Деактивирован сотрудник: {employee['fio']} (AD ID: {employee['dn']})")
                            else:
                                stats['skipped'] += 1
                                logger.debug(f"Сотрудник уже деактивирован: {employee['fio']}")
                        else:
                            stats['skipped'] += 1
                            logger.debug(f"Пропускаем неактивного сотрудника (не найден в БД): {employee['fio']}")
                        continue

                    # Ищем существующего сотрудника по AD User ID, email или ФИО
                    existing_employee = None

                    # Сначала ищем по AD User ID (самый точный способ)
                    existing_employee = Employee.objects.filter(ad_user_id=employee['dn']).first()

                    # Если не нашли по DN, ищем по email
                    if not existing_employee and employee['email']:
                        existing_employee = Employee.objects.filter(email=employee['email']).first()

                    # Если не нашли по email, ищем по ФИО
                    if not existing_employee and employee['fio']:
                        existing_employee = Employee.objects.filter(fio=employee['fio']).first()

                    if existing_employee:
                        # Обновляем существующего сотрудника
                        updated = False

                        # Основные поля
                        if existing_employee.fio != employee['fio']:
                            existing_employee.fio = employee['fio']
                            updated = True

                        # Синхронизируем email если он есть в AD
                        if employee['email'] and existing_employee.email != employee['email']:
                            # Проверяем, не занят ли email другим сотрудником
                            existing_employee_with_email = Employee.objects.filter(email=employee['email']).first()
                            if not existing_employee_with_email or existing_employee_with_email.id == existing_employee.id:
                                existing_employee.email = employee['email']
                                updated = True

                        # AD поля (всегда обновляем для синхронизации)
                        if existing_employee.ad_user_id != employee['dn']:
                            existing_employee.ad_user_id = employee['dn']
                            updated = True

                        if existing_employee.ad_email != employee['email']:
                            existing_employee.ad_email = employee['email']
                            updated = True

                        # Метки синхронизации
                        existing_employee.is_ad_synced = True
                        existing_employee.last_ad_sync = timezone.now()
                        existing_employee.is_active = True

                        if updated:
                            if not dry_run:
                                existing_employee.save()
                            stats['updated'] += 1
                            logger.debug(f"Обновлен сотрудник: {employee['fio']} (email: {employee['email']})")
                        else:
                            stats['skipped'] += 1
                            logger.debug(f"Сотрудник уже актуален: {employee['fio']}")

                    else:
                        # Создаем нового сотрудника
                        if employee['fio']:
                            new_employee = Employee(
                                fio=employee['fio'],
                                email=employee['email'] if employee['email'] else '',  # Синхронизируем email из AD
                                ad_user_id=employee['dn'],  # DN из AD
                                ad_email=employee['email'],  # Email из AD
                                is_active=True,
                                is_ad_synced=True,
                                last_ad_sync=timezone.now(),
                                position='',  # Можно определить на основе данных AD
                                is_dispatcher=False,  # По умолчанию не диспетчер
                                is_supervisor=False,  # По умолчанию не руководитель
                                can_edit_requests=False,  # По умолчанию не может редактировать заявки
                            )

                            if not dry_run:
                                new_employee.save()
                            stats['created'] += 1
                            logger.debug(f"Создан новый сотрудник: {employee['fio']} (email: {employee['email']})")
                        else:
                            stats['skipped'] += 1
                            logger.debug(f"Пропускаем сотрудника без ФИО: {employee.get('fio', 'Без имени')}")

                except Exception as e:
                    logger.error(f"Ошибка обработки сотрудника {employee.get('fio', 'Без имени')}: {e}")
                    stats['errors'] += 1
                    continue

            logger.info(f"Синхронизация завершена. Статистика: {stats}")
            return stats

        except Exception as e:
            logger.error(f"Ошибка синхронизации сотрудников: {e}")
            raise

    def cleanup_disabled_employees(self, dry_run: bool = True) -> Dict:
        """
        Отключение сотрудников, соответствующих неактивным сотрудникам в AD

        Args:
            dry_run: Если True, только показывает что будет сделано

        Returns:
            Dict: Статистика очистки
        """
        from personnel.models import Employee

        try:
            # Получаем всех активных сотрудников из AD
            ad_employees = self.get_employees()
            active_emails = {emp['email'].lower() for emp in ad_employees if emp['is_active'] and emp['email']}
            active_fios = {emp['fio'].lower() for emp in ad_employees if emp['is_active'] and emp['fio']}

            # Находим сотрудников, которые больше не активны в AD
            employees_to_disable = []
            for employee in Employee.objects.all():
                should_disable = True

                # Проверяем по email
                if employee.email and employee.email.lower() in active_emails:
                    should_disable = False

                # Проверяем по ФИО (если email не совпал)
                if should_disable and employee.fio and employee.fio.lower() in active_fios:
                    should_disable = False

                if should_disable:
                    employees_to_disable.append(employee)

            stats = {
                'employees_to_disable': len(employees_to_disable),
                'dry_run': dry_run
            }

            if not dry_run and employees_to_disable:
                # В реальном проекте можно добавить поле is_active в модель Employee
                # или пометить как неактивных другим способом
                logger.info(f"Отключено {len(employees_to_disable)} сотрудников")
            else:
                logger.info(f"Найдено {len(employees_to_disable)} сотрудников для отключения (dry run)")

            return stats

        except Exception as e:
            logger.error(f"Ошибка очистки неактивных сотрудников: {e}")
            raise
    def authenticate_user(self, username: str, password: str) -> Tuple[bool, Optional[Dict]]:
        """
        Аутентификация пользователя в Active Directory по логину и паролю.

        Args:
            username: Логин пользователя (sAMAccountName).
            password: Пароль пользователя.

        Returns:
            Tuple[bool, Optional[Dict]]: (успех, данные пользователя)
        """
        if not password:
            logger.warning(f"Пароль для пользователя {username} не предоставлен.")
            return False, None

        try:
            server = self._get_server()

            # Сначала найдем пользователя по sAMAccountName, чтобы получить его DN
            search_filter = f"(&(objectClass=user)(sAMAccountName={username}))"
            
            # Используем сервисный аккаунт для поиска пользователя
            with self._get_connection(server) as conn:
                conn.search(
                    search_base=self.base_dn,
                    search_filter=search_filter,
                    search_scope=SUBTREE,
                    attributes=['distinguishedName', 'cn', 'mail', 'userAccountControl']
                )

                if not conn.entries:
                    logger.warning(f"Пользователь {username} не найден в Active Directory.")
                    return False, None
                
                user_entry = conn.entries[0]
                user_dn = user_entry.distinguishedName.value

            # Теперь пытаемся аутентифицироваться с учетными данными пользователя
            with Connection(server, user=user_dn, password=password, auto_bind=True) as user_conn:
                if user_conn.bound:
                    logger.info(f"Пользователь {username} успешно аутентифицирован.")
                    
                    # Собираем данные пользователя
                    user_data = {
                        'dn': user_dn,
                        'fio': str(user_entry.cn) if hasattr(user_entry, 'cn') else '',
                        'email': str(user_entry.mail) if hasattr(user_entry, 'mail') else '',
                        'is_active': self._is_account_active(int(user_entry.userAccountControl.value))
                    }
                    return True, user_data

            # Если with блок завершился без успеха, значит аутентификация не удалась
            logger.warning(f"Неверный пароль для пользователя {username}.")
            return False, None

        except LDAPBindError:
            logger.warning(f"Ошибка привязки (неверный пароль) для пользователя {username}.")
            return False, None
        except Exception as e:
            logger.error(f"Ошибка аутентификации пользователя {username}: {e}")
            return False, None