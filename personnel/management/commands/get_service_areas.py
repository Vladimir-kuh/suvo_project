import json
from django.core.management.base import BaseCommand
from personnel.models import Department

class Command(BaseCommand):
    help = 'Получает и выводит зоны обслуживания для указанного отдела'

    def add_arguments(self, parser):
        parser.add_argument('department_name', type=str, help='Полное название отдела')

    def handle(self, *args, **options):
        department_name = options['department_name']
        
        try:
            department = Department.objects.get(name=department_name)
            service_areas = department.service_areas
            
            # Красиво выводим JSON
            self.stdout.write(self.style.SUCCESS(f"Зоны обслуживания для отдела '{department_name}':"))
            self.stdout.write(json.dumps(service_areas, ensure_ascii=False, indent=4))

        except Department.DoesNotExist:
            self.stderr.write(self.style.ERROR(f"Отдел с названием '{department_name}' не найден."))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Произошла ошибка: {e}"))