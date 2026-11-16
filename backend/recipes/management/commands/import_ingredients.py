import json

from django.conf import settings
from django.core.management.base import BaseCommand

from recipes.models import Ingredient


class Command(BaseCommand):
    help = 'Импорт ингредиентов из JSON'

    def handle(self, *args, **options):
        file_path = settings.BASE_DIR.parent / 'data' / 'ingredients.json'
        ingredients = json.loads(file_path.read_text(encoding='utf-8'))
        ingredient_objects = [
            Ingredient(**ingredient_data)
            for ingredient_data in ingredients
        ]
        Ingredient.objects.bulk_create(
            ingredient_objects,
            ignore_conflicts=True,
        )
        self.stdout.write(f'Обработано {len(ingredients)} ингредиентов')
