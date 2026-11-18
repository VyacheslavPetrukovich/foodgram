from django_filters import rest_framework as filters

from recipes.models import Ingredient, Recipe, Tag

from .constants import PERSONAL_RECIPE_FILTER_CHOICES


class IngredientFilter(filters.FilterSet):
    name = filters.CharFilter(lookup_expr='istartswith')

    class Meta:
        model = Ingredient
        fields = ('name',)


class RecipeFilter(filters.FilterSet):
    tags = filters.ModelMultipleChoiceFilter(
        field_name='tags__slug',
        to_field_name='slug',
        queryset=Tag.objects.all(),
    )
    is_favorited = filters.TypedChoiceFilter(
        field_name='favorites__user',
        choices=PERSONAL_RECIPE_FILTER_CHOICES,
        coerce=int,
        method='filter_user_recipes',
    )
    is_in_shopping_cart = filters.TypedChoiceFilter(
        field_name='shopping_cart__user',
        choices=PERSONAL_RECIPE_FILTER_CHOICES,
        coerce=int,
        method='filter_user_recipes',
    )

    class Meta:
        model = Recipe
        fields = ('tags', 'author', 'is_favorited', 'is_in_shopping_cart')

    def filter_user_recipes(self, queryset, name, value):
        if not value:
            return queryset
        if not self.request or not self.request.user.is_authenticated:
            return queryset.none()
        return queryset.filter(**{name: self.request.user})
