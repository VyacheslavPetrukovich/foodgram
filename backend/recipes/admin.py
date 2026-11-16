from django.contrib import admin
from django.db.models import Count

from .constants import MIN_INGREDIENTS_COUNT
from .models import (
    FavoriteRecipe, Ingredient, Recipe,
    RecipeIngredient, ShoppingCart, Tag,
)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'recipes_count')
    search_fields = ('name', 'slug')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            recipes_total=Count('recipes', distinct=True),
        )

    @admin.display(description='Количество рецептов', ordering='recipes_total')
    def recipes_count(self, obj):
        return obj.recipes_total


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ('name', 'measurement_unit', 'recipes_count')
    search_fields = ('name',)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            recipes_total=Count('recipes', distinct=True),
        )

    @admin.display(description='Количество рецептов', ordering='recipes_total')
    def recipes_count(self, obj):
        return obj.recipes_total


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 0
    min_num = MIN_INGREDIENTS_COUNT
    autocomplete_fields = ('ingredient',)

    def get_formset(self, request, obj=None, **kwargs):
        kwargs['validate_min'] = True
        return super().get_formset(request, obj, **kwargs)


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ('name', 'author', 'cooking_time', 'pub_date')
    search_fields = ('name', 'author__username', 'author__email', 'tags__name')
    list_filter = ('author', 'tags')
    inlines = (RecipeIngredientInline,)
    readonly_fields = ('favorites_count',)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            favorites_total=Count('favorites', distinct=True),
        )

    @admin.display(description='Добавлений в избранное')
    def favorites_count(self, obj):
        if obj is not None:
            return obj.favorites_total
        return 0


@admin.register(FavoriteRecipe, ShoppingCart)
class UserRecipeAdmin(admin.ModelAdmin):
    list_display = ('user', 'recipe')
    search_fields = ('user__username', 'user__email', 'recipe__name')
    list_select_related = ('user', 'recipe')
