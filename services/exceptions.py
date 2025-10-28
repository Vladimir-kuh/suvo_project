# services/exceptions.py

class FiasProcessingError(Exception):
    """Исключение при обработке адреса через ФИАС"""
    def __init__(self, message, error_type=None, details=None):
        super().__init__(message)
        self.error_type = error_type
        self.details = details or {}


class AddressValidationError(Exception):
    """Исключение при валидации адреса"""
    def __init__(self, message, field=None, suggestions=None):
        super().__init__(message)
        self.field = field
        self.suggestions = suggestions or []


class DadataApiError(Exception):
    """Исключение при работе с API DaData"""
    def __init__(self, message, status_code=None, response_data=None):
        super().__init__(message)
        self.status_code = status_code
        self.response_data = response_data or {}