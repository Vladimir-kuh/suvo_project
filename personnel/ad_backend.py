from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.models import User
from services.active_directory_service import ActiveDirectoryService
from personnel.models import Employee

class ADBackend(BaseBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        ad_service = ActiveDirectoryService()
        success, user_data = ad_service.authenticate_user(username, password)

        if success and user_data['is_active']:
            try:
                # Пытаемся найти сотрудника по ad_user_id (DN)
                employee = Employee.objects.get(ad_user_id=user_data['dn'])
                user = employee.user
                # Если у сотрудника еще нет связи с User, создаем ее
                if not user:
                    user = self.get_or_create_user_for_employee(employee, user_data)
                    employee.user = user
                    employee.save()

            except Employee.DoesNotExist:
                # Если сотрудник не найден по DN, ищем по email
                try:
                    employee = Employee.objects.get(email__iexact=user_data['email'])
                    # Обновляем DN для найденного по email сотрудника
                    employee.ad_user_id = user_data['dn']
                    employee.save()
                    user = employee.user
                    if not user:
                        user = self.get_or_create_user_for_employee(employee, user_data)
                        employee.user = user
                        employee.save()
                except Employee.DoesNotExist:
                    # Если сотрудник не найден, аутентификация не проходит
                    return None
            
            # Обновляем данные пользователя Django, если они изменились
            self.update_user_details(user, user_data)
            return user
        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None

    def get_or_create_user_for_employee(self, employee, user_data):
        """
        Получает или создает объект User для сотрудника.
        """
        try:
            # Пытаемся найти пользователя по username
            user = User.objects.get(username__iexact=employee.user.username if employee.user else user_data['email'].split('@')[0])
        except User.DoesNotExist:
            # Создаем нового пользователя
            user = User.objects.create_user(
                username=user_data['email'].split('@')[0],
                email=user_data['email'],
            )
        
        # Устанавливаем права доступа в зависимости от роли сотрудника
        user.is_staff = True  # Все сотрудники могут входить в админку
        if employee.is_supervisor:
            user.is_superuser = True # Руководители - суперадмины
        
        user.save()
        return user

    def update_user_details(self, user, user_data):
        """
        Обновляет данные пользователя Django из данных AD.
        """
        updated = False
        if user.email != user_data['email']:
            user.email = user_data['email']
            updated = True
        
        fio_parts = user_data['fio'].split()
        first_name = fio_parts[1] if len(fio_parts) > 1 else ''
        last_name = fio_parts[0] if len(fio_parts) > 0 else ''

        if user.first_name != first_name:
            user.first_name = first_name
            updated = True
        
        if user.last_name != last_name:
            user.last_name = last_name
            updated = True

        if updated:
            user.save()
