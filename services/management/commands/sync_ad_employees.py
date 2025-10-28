"""
Команда управления для синхронизации сотрудников из Active Directory с моделью Employee
"""

import logging
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from services.active_directory_service import ActiveDirectoryService


logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """
    Команда для синхронизации сотрудников из Active Directory
    """
    help = 'Синхронизировать сотрудников из Active Directory с базой данных'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Выполнить синхронизацию в тестовом режиме (без изменений в БД)',
        )
        parser.add_argument(
            '--test-connection',
            action='store_true',
            help='Протестировать подключение к Active Directory',
        )
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Отключить сотрудников, соответствующих неактивным сотрудникам в AD',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Принудительно синхронизировать всех сотрудников, даже если они уже существуют',
        )

    def handle(self, *args, **options):
        """Основная логика команды"""
        try:
            # Создаем сервис AD
            ad_service = ActiveDirectoryService()

            # Тестируем подключение, если запрошено
            if options['test_connection']:
                self.stdout.write("Тестирование подключения к Active Directory...")
                success, message = ad_service.test_connection()

                if success:
                    self.stdout.write(
                        self.style.SUCCESS(f"✓ {message}")
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR(f"✗ {message}")
                    )
                    return

                self.stdout.write("Тест подключения завершен.")
                return

            # Выполняем синхронизацию
            if not options['cleanup']:
                self.stdout.write("Начинается синхронизация сотрудников из Active Directory...")

                dry_run = options['dry_run']

                if dry_run:
                    self.stdout.write(
                        self.style.WARNING("РЕЖИМ ТЕСТИРОВАНИЯ: Изменения не будут сохранены в базу данных")
                    )

                # Синхронизируем сотрудников
                stats = ad_service.sync_employees_to_employees(dry_run=dry_run)

                # Выводим статистику
                self.stdout.write("\n" + "="*50)
                self.stdout.write("СТАТИСТИКА СИНХРОНИЗАЦИИ")
                self.stdout.write("="*50)

                if stats['dry_run']:
                    self.stdout.write("РЕЖИМ ТЕСТИРОВАНИЯ")

                self.stdout.write(f"Всего сотрудников в AD: {stats['total_ad_employees']}")
                self.stdout.write(f"Создано сотрудников: {stats['created']}")
                self.stdout.write(f"Обновлено сотрудников: {stats['updated']}")
                self.stdout.write(f"Пропущено: {stats['skipped']}")
                self.stdout.write(f"Ошибок: {stats['errors']}")

                if stats['created'] > 0 or stats['updated'] > 0:
                    if not dry_run:
                        self.stdout.write(
                            self.style.SUCCESS(f"✓ Синхронизация завершена успешно")
                        )
                    else:
                        self.stdout.write(
                            self.style.SUCCESS("✓ Тестовая синхронизация завершена успешно")
                        )
                else:
                    self.stdout.write(
                        self.style.WARNING("⚠ Нет данных для синхронизации")
                    )

            # Выполняем очистку неактивных сотрудников
            if options['cleanup']:
                self.stdout.write("Начинается очистка неактивных сотрудников...")

                dry_run = options['dry_run']

                if dry_run:
                    self.stdout.write(
                        self.style.WARNING("РЕЖИМ ТЕСТИРОВАНИЯ: Изменения не будут сохранены в базу данных")
                    )

                cleanup_stats = ad_service.cleanup_disabled_employees(dry_run=dry_run)

                self.stdout.write("\n" + "="*50)
                self.stdout.write("СТАТИСТИКА ОЧИСТКИ")
                self.stdout.write("="*50)

                if cleanup_stats['dry_run']:
                    self.stdout.write("РЕЖИМ ТЕСТИРОВАНИЯ")

                self.stdout.write(f"Сотрудников для отключения: {cleanup_stats['employees_to_disable']}")

                # Показываем детали по email
                if cleanup_stats['employees_to_disable'] > 0:
                    self.stdout.write("\nДетали отключения:")
                    for emp in employees_to_disable[:5]:  # Показываем первые 5
                        email_info = f" (email: {emp.email})" if emp.email else " (без email)"
                        self.stdout.write(f"  - {emp.fio}{email_info}")
                    if cleanup_stats['employees_to_disable'] > 5:
                        self.stdout.write(f"  ... и еще {cleanup_stats['employees_to_disable'] - 5} сотрудников")

                if cleanup_stats['employees_to_disable'] > 0:
                    if not dry_run:
                        self.stdout.write(
                            self.style.SUCCESS("✓ Очистка завершена успешно")
                        )
                    else:
                        self.stdout.write(
                            self.style.SUCCESS("✓ Тестовая очистка завершена успешно")
                        )
                else:
                    self.stdout.write(
                        self.style.SUCCESS("✓ Нет сотрудников для отключения")
                    )

        except ValueError as e:
            raise CommandError(f"Ошибка конфигурации: {e}")
        except Exception as e:
            logger.error(f"Ошибка выполнения команды синхронизации: {e}")
            raise CommandError(f"Ошибка выполнения синхронизации: {e}")

    def create_parser(self, prog_name, subcommand, **kwargs):
        """Создание парсера с дополнительной информацией"""
        parser = super().create_parser(prog_name, subcommand, **kwargs)

        # Добавляем примеры использования
        parser.epilog = """
Примеры использования:

  # Тестирование подключения к AD
  python manage.py sync_ad_employees --test-connection

  # Синхронизация в тестовом режиме
  python manage.py sync_ad_employees --dry-run

  # Полная синхронизация с сохранением изменений
  python manage.py sync_ad_employees

  # Очистка неактивных сотрудников в тестовом режиме
  python manage.py sync_ad_employees --cleanup --dry-run

  # Полная очистка неактивных сотрудников
  python manage.py sync_ad_employees --cleanup
        """

        return parser