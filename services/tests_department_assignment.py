"""
Модульные тесты для системы назначения отделов
"""
import json
from django.test import TestCase
from django.urls import reverse
from personnel.models import Department
from services.models import ServiceRequest, Client, BenefitType
from services.department_service import DepartmentAssignmentService
from personnel.exceptions import (
    NoDepartmentFoundException,
    StreetNotServicedException,
    MultipleDepartmentsFoundException,
    InvalidAddressFormatException
)


class DepartmentAssignmentServiceTest(TestCase):
    """Тесты для сервиса назначения отделов"""

    def setUp(self):
        """Настройка тестовых данных"""
        # Очищаем существующие отделы для чистоты тестов
        Department.objects.filter(name__startswith="ТЕСТ_").delete()

        # Создаем тестовые отделы с зонами обслуживания
        self.dept1 = Department.objects.create(
            name="ТЕСТ_Отдел Москва Центр",
            service_areas='{"cities": {"Москва": ["ул. Тверская", "ул. Арбат", "ул. Ленина"], "Санкт-Петербург": ["Невский пр."]}}'
        )

        self.dept2 = Department.objects.create(
            name="ТЕСТ_Отдел Москва Север",
            service_areas='{"cities": {"Москва": ["ул. Пушкина", "ул. Лермонтова"], "Казань": ["ул. Баумана"]}}'
        )

        self.dept3 = Department.objects.create(
            name="ТЕСТ_Отдел Рязань",
            service_areas='{"cities": {"Рязань": ["ул. Тимуровцев", "ул. Почтовая", "ул. Ленина"]}}'
        )

        self.dept4 = Department.objects.create(
            name="ТЕСТ_Отдел без зон",
            service_areas='{}'
        )

        # Создаем дополнительные сущности для тестов заявок
        self.benefit_type = BenefitType.objects.create(
            name="Тестовая льгота",
            description="Льгота для тестирования"
        )

        self.client = Client.objects.create(
            fio="Тестовый Клиент",
            phone="+79991234567",
            has_benefit=True,
            benefit_type=self.benefit_type
        )

    def test_parse_address_valid_formats(self):
        """Тест парсинга корректных форматов адресов"""
        service = DepartmentAssignmentService()

        # Тест различных форматов
        test_cases = [
            ("Москва, ул. Тверская", ("москва", "ул. тверская")),
            ("ул. Ленина, Москва", ("москва", "ул. ленина")),
            ("Санкт-Петербург, Невский пр.", ("санкт-петербург", "невский пр.")),
            ("Казань ул. Баумана", ("казань", "ул. баумана")),
            # Тест адресов с почтовыми индексами
            ("390037, Рязанская обл, г Рязань, ул Тимуровцев, д 5", ("рязань", "ул тимуровцев")),
            ("125212, Москва, ул. Адмирала Макарова, д 6", ("москва", "ул адмирала макарова")),
            ("190000, г Санкт-Петербург, Невский пр., д 1", ("санкт-петербург", "невский пр")),
        ]

        for address, expected in test_cases:
            with self.subTest(address=address):
                city, street = service.parse_address(address)
                self.assertEqual(city.lower(), expected[0])
                self.assertEqual(street.lower(), expected[1])

    def test_parse_address_invalid_formats(self):
        """Тест парсинга некорректных форматов адресов"""
        service = DepartmentAssignmentService()

        invalid_addresses = [
            "",
            "   ",
            "короткий",
            "несуществующийформат",
        ]

        for address in invalid_addresses:
            with self.subTest(address=address):
                with self.assertRaises(InvalidAddressFormatException):
                    service.parse_address(address)

    def test_find_department_exact_match(self):
        """Тест поиска отдела по точному совпадению адреса"""
        service = DepartmentAssignmentService()

        # Тест точного совпадения
        department = service.find_department_for_address("Москва, ул. Тверская")
        self.assertEqual(department, self.dept1)

    def test_find_department_partial_match(self):
        """Тест поиска отдела по частичному совпадению"""
        service = DepartmentAssignmentService()

        # Тест частичного совпадения (улица начинается с указанной)
        department = service.find_department_for_address("Москва, ул. Тверская 15")
        self.assertEqual(department, self.dept1)

    def test_find_department_city_not_found(self):
        """Тест ошибки при ненайденном городе"""
        service = DepartmentAssignmentService()

        with self.assertRaises(NoDepartmentFoundException):
            service.find_department_for_address("Несуществующий, ул. Тестовая")

    def test_find_department_street_not_serviced(self):
        """Тест ошибки при необслуживаемой улице"""
        service = DepartmentAssignmentService()

        with self.assertRaises(StreetNotServicedException):
            service.find_department_for_address("Москва, ул. Несуществующая")

    def test_multiple_departments_same_street(self):
        """Тест обработки нескольких отделов для одной улицы"""
        service = DepartmentAssignmentService()

        # Обе улицы "ул. Ленина" есть в dept1, но нет в dept2
        # Тест должен пройти успешно с выбором первого отдела
        department = service.find_department_for_address("Москва, ул. Ленина")
        self.assertIn(department, [self.dept1, self.dept2])

    def test_normalize_street_name(self):
        """Тест нормализации названий улиц"""
        service = DepartmentAssignmentService()

        test_cases = [
            ("ул. Тверская", "тверская"),
            ("улица Ленина", "ленина"),
            ("пр. Мира", "мира"),
            ("Тверская ул.", "тверская ул."),
        ]

        for input_street, expected in test_cases:
            with self.subTest(street=input_street):
                result = service._normalize_street_name(input_street)
                self.assertEqual(result, expected)

    def test_get_department_statistics(self):
        """Тест получения статистики по отделам"""
        service = DepartmentAssignmentService()

        stats = service.get_department_statistics()

        self.assertEqual(stats['total_departments'], 4)
        self.assertEqual(stats['departments_with_areas'], 3)  # dept1, dept2 и dept3
        self.assertEqual(stats['total_cities'], 4)  # Москва, Санкт-Петербург, Казань, Рязань
        self.assertEqual(stats['total_streets'], 10)  # Сумма всех улиц


class ServiceRequestIntegrationTest(TestCase):
    """Интеграционные тесты для заявок с автоматическим назначением отделов"""

    def setUp(self):
        """Настройка тестовых данных"""
        # Очищаем существующие тестовые отделы
        Department.objects.filter(name__startswith="ТЕСТ_").delete()

        # Создаем тестовые отделы
        self.dept_moscow = Department.objects.create(
            name="ТЕСТ_Московский отдел",
            service_areas='{"cities": {"Москва": ["ул. Тверская", "ул. Арбат"]}}'
        )

        self.benefit_type = BenefitType.objects.create(
            name="Тест льгота",
            description="Для тестов"
        )

        self.client = Client.objects.create(
            fio="Интеграционный Клиент",
            phone="+79991112233",
            has_benefit=False
        )

    def test_service_request_auto_assignment(self):
        """Тест автоматического назначения отдела при создании заявки"""
        # Создаем заявку с адресом
        request = ServiceRequest.objects.create(
            client=self.client,
            service_name="Тестовая услуга",
            service_quantity=1,
            service_address="Москва, ул. Тверская 10"
        )

        # Проверяем, что отдел назначен автоматически
        request.refresh_from_db()
        self.assertIsNotNone(request.responsible_dept)
        self.assertEqual(request.responsible_dept, self.dept_moscow)

    def test_service_request_no_address(self):
        """Тест создания заявки без адреса"""
        request = ServiceRequest.objects.create(
            client=self.client,
            service_name="Услуга без адреса",
            service_quantity=1,
            service_address=""
        )

        # Отдел не должен быть назначен
        self.assertIsNone(request.responsible_dept)

    def test_service_request_invalid_address(self):
        """Тест создания заявки с некорректным адресом"""
        request = ServiceRequest.objects.create(
            client=self.client,
            service_name="Услуга с плохим адресом",
            service_quantity=1,
            service_address="невалидный адрес"
        )

        # Отдел не должен быть назначен из-за ошибки парсинга
        self.assertIsNone(request.responsible_dept)

    def test_service_request_address_change(self):
        """Тест изменения адреса в существующей заявке"""
        # Создаем заявку
        request = ServiceRequest.objects.create(
            client=self.client,
            service_name="Услуга для изменения",
            service_quantity=1,
            service_address="Москва, ул. Тверская"
        )

        # Проверяем начальное назначение
        self.assertEqual(request.responsible_dept, self.dept_moscow)

        # Изменяем адрес на другой, который обслуживает тот же отдел
        request.service_address = "Москва, ул. Арбат 5"
        request.save()

        # Проверяем, что отдел остался прежним
        request.refresh_from_db()
        self.assertEqual(request.responsible_dept, self.dept_moscow)


class DepartmentModelTest(TestCase):
    """Тесты для модели Department"""

    def test_department_service_areas_methods(self):
        """Тест методов работы с зонами обслуживания"""
        # Создаем отдел с зонами
        dept = Department.objects.create(
            name="Тестовый отдел",
            service_areas='{"cities": {"Москва": ["ул. Тверская", "ул. Арбат"], "СПб": ["Невский пр."]}}'
        )

        # Тест получения городов
        cities = dept.get_cities()
        self.assertEqual(set(cities), {"Москва", "СПб"})

        # Тест получения улиц для города
        moscow_streets = dept.get_streets_for_city("Москва")
        self.assertEqual(moscow_streets, ["ул. Тверская", "ул. Арбат"])

        spb_streets = dept.get_streets_for_city("СПб")
        self.assertEqual(spb_streets, ["Невский пр."])

        # Тест добавления города
        dept.add_city("Казань", ["ул. Баумана"])
        cities = dept.get_cities()
        self.assertIn("Казань", cities)

        # Тест добавления улицы к городу
        dept.add_street_to_city("Москва", "ул. Пушкина")
        moscow_streets = dept.get_streets_for_city("Москва")
        self.assertIn("ул. Пушкина", moscow_streets)

        # Тест удаления города
        dept.remove_city("СПб")
        cities = dept.get_cities()
        self.assertNotIn("СПб", cities)


class ExceptionHandlingTest(TestCase):
    """Тесты обработки исключений"""

    def test_no_department_found_exception(self):
        """Тест исключения при ненайденном городе"""
        with self.assertRaises(NoDepartmentFoundException) as context:
            raise NoDepartmentFoundException("Несуществующий город")

        self.assertIn("Несуществующий город", str(context.exception))

    def test_street_not_serviced_exception(self):
        """Тест исключения при необслуживаемой улице"""
        with self.assertRaises(StreetNotServicedException) as context:
            raise StreetNotServicedException("Москва", "Несуществующая улица")

        self.assertIn("Несуществующая улица", str(context.exception))
        self.assertIn("Москва", str(context.exception))

    def test_multiple_departments_found_exception(self):
        """Тест исключения при нескольких отделах"""
        dept1 = Department.objects.create(name="Отдел 1")
        dept2 = Department.objects.create(name="Отдел 2")

        with self.assertRaises(MultipleDepartmentsFoundException) as context:
            raise MultipleDepartmentsFoundException("Москва", "ул. Тестовая", [dept1, dept2])

        self.assertIn("Отдел 1", str(context.exception))
        self.assertIn("Отдел 2", str(context.exception))

    def test_invalid_address_format_exception(self):
        """Тест исключения при некорректном адресе"""
        with self.assertRaises(InvalidAddressFormatException) as context:
            raise InvalidAddressFormatException("плохой адрес")

        self.assertIn("плохой адрес", str(context.exception))