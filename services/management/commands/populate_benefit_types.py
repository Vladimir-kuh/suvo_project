from django.core.management.base import BaseCommand
from services.models import BenefitType

class Command(BaseCommand):
    help = 'Заполнить справочник типов льгот начальными данными'

    def handle(self, *args, **options):
        benefit_types = [
            'Инвалидность I группы',
            'Инвалидность II группы',
            'Инвалидность III группы',
            'Ветеран труда',
            'Ветеран Великой Отечественной войны',
            'Многодетная семья',
            'Пенсионер',
            'Без льготы'
        ]

        for benefit_name in benefit_types:
            BenefitType.objects.get_or_create(
                name=benefit_name,
                defaults={'description': f'Льгота: {benefit_name}'}
            )

        self.stdout.write(
            self.style.SUCCESS(f'Успешно создано {len(benefit_types)} типов льгот')
        )