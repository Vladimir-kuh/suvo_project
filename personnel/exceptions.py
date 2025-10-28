"""
Кастомные исключения для системы назначения отделов
"""


class DepartmentAssignmentError(Exception):
    """Базовое исключение для ошибок назначения отделов"""
    pass


class NoDepartmentFoundException(DepartmentAssignmentError):
    """Исключение при отсутствии отделов, обслуживающих указанный город"""

    def __init__(self, city, message=None):
        self.city = city
        if message is None:
            message = f"Ни один департамент не обслуживает указанный город: {city}"
        super().__init__(message)


class StreetNotServicedException(DepartmentAssignmentError):
    """Исключение при отсутствии обслуживания указанной улицы в городе"""

    def __init__(self, city, street, message=None):
        self.city = city
        self.street = street
        if message is None:
            message = f"Улица '{street}' в городе '{city}' не обслуживается ни одним департаментом"
        super().__init__(message)


class MultipleDepartmentsFoundException(DepartmentAssignmentError):
    """Исключение при нахождении нескольких отделов для одного адреса"""

    def __init__(self, city, street, departments, message=None):
        self.city = city
        self.street = street
        self.departments = departments
        if message is None:
            dept_names = [dept.name for dept in departments]
            message = f"Найдено несколько департаментов для адреса '{street}', город '{city}': {', '.join(dept_names)}"
        super().__init__(message)


class InvalidAddressFormatException(DepartmentAssignmentError):
    """Исключение при некорректном формате адреса"""

    def __init__(self, address, message=None):
        self.address = address
        if message is None:
            message = f"Некорректный формат адреса: {address}. Ожидается формат 'город, улица'"
        super().__init__(message)