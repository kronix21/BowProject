from django.core.management.base import BaseCommand
from app.models import Category


CATEGORIES = [
    ('Новый год', 'novyy-god', 'Праздничные зимние банты и наборы к Новому году'),
    ('8 Марта', '8-marta', 'Нарядные банты к Международному женскому дню'),
    ('1 Сентября', '1-sentyabrya', 'Школьные белые банты ко Дню знаний'),
    ('Осенний', 'osennyy', 'Тёплая осенняя палитра для повседневных образов'),
    ('Зимний', 'zimniy', 'Зимние расцветки и материалы для холодного сезона'),
    ('Весенний', 'vesenniy', 'Светлые весенние оттенки и лёгкие ткани'),
    ('Летний', 'letniy', 'Яркие летние банты для прогулок и отдыха'),
    ('Детский сад', 'detskiy-sad', 'Аккуратные банты для детского сада и утренников'),
    ('Школа', 'shkola', 'Школьные банты под форму и торжественные линейки'),
]


class Command(BaseCommand):
    help = 'Создаёт/исправляет 9 базовых категорий для детских бантов'

    def handle(self, *args, **options):
        created = 0
        updated = 0

        for name, slug, description in CATEGORIES:
            # Ищем существующую категорию по названию (на случай старых кривых слагов)
            obj = Category.objects.filter(name=name).first()

            if obj is None:
                obj = Category.objects.filter(slug=slug).first()

            if obj:
                obj.name = name
                obj.slug = slug
                obj.description = description
                obj.save()
                updated += 1
            else:
                Category.objects.create(name=name, slug=slug, description=description)
                created += 1

        # На всякий случай удаляем пустые/битые категории, которых нет в списке
        valid_slugs = [s for _, s, _ in CATEGORIES]
        Category.objects.filter(slug='').exclude(slug__in=valid_slugs).delete()

        self.stdout.write(self.style.SUCCESS(
            f'Готово. Создано: {created}, обновлено: {updated}. '
            f'Всего категорий в БД: {Category.objects.count()}'
        ))
        for c in Category.objects.all().order_by('name'):
            self.stdout.write(f'  - {c.name} ({c.slug})')