from django.contrib import admin
from django.db.models import Count


class RecipeCountMixin:
    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            recipes_total=Count('recipes', distinct=True),
        )

    @admin.display(description='Количество рецептов', ordering='recipes_total')
    def recipes_count(self, obj):
        return obj.recipes_total
