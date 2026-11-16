from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from .constants import (
    INGREDIENT_NAME_MAX_LENGTH,
    MEASUREMENT_UNIT_MAX_LENGTH,
    MIN_COOKING_TIME,
    MIN_INGREDIENT_AMOUNT,
    RECIPE_NAME_MAX_LENGTH,
    TAG_NAME_MAX_LENGTH,
    TAG_SLUG_MAX_LENGTH,
)


class Tag(models.Model):
    name = models.CharField(
        'название', max_length=TAG_NAME_MAX_LENGTH, unique=True,
    )
    slug = models.SlugField(
        'слаг', max_length=TAG_SLUG_MAX_LENGTH, unique=True,
    )

    class Meta:
        verbose_name = 'тег'
        verbose_name_plural = 'Теги'
        ordering = ('name',)

    def __str__(self):
        return self.name


class Ingredient(models.Model):
    name = models.CharField('название', max_length=INGREDIENT_NAME_MAX_LENGTH)
    measurement_unit = models.CharField(
        'единица измерения', max_length=MEASUREMENT_UNIT_MAX_LENGTH,
    )

    class Meta:
        verbose_name = 'ингредиент'
        verbose_name_plural = 'Ингредиенты'
        ordering = ('name',)
        constraints = [
            models.UniqueConstraint(
                fields=('name', 'measurement_unit'),
                name='unique_ingredient_name_unit',
            ),
        ]

    def __str__(self):
        return f'{self.name} ({self.measurement_unit})'


class Recipe(models.Model):
    name = models.CharField('название', max_length=RECIPE_NAME_MAX_LENGTH)
    text = models.TextField('описание приготовления')
    image = models.ImageField('изображение', upload_to='recipes/images/')
    cooking_time = models.PositiveIntegerField(
        'время приготовления',
        validators=[MinValueValidator(MIN_COOKING_TIME)],
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='recipes',
        verbose_name='автор',
    )
    tags = models.ManyToManyField(
        Tag,
        related_name='recipes',
        verbose_name='теги',
    )
    ingredients = models.ManyToManyField(
        Ingredient,
        through='RecipeIngredient',
        related_name='recipes',
        verbose_name='ингредиенты',
    )
    pub_date = models.DateTimeField(
        'дата публикации',
        auto_now_add=True,
    )

    class Meta:
        verbose_name = 'рецепт'
        verbose_name_plural = 'Рецепты'
        ordering = ('-pub_date', '-id')
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cooking_time__gte=MIN_COOKING_TIME),
                name='recipe_cooking_time_gte_1',
            ),
        ]

    def __str__(self):
        return f'{self.name} ({self.cooking_time} мин.)'


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name='ingredient_entries',
        verbose_name='рецепт',
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name='recipe_entries',
        verbose_name='ингредиент',
    )
    amount = models.PositiveSmallIntegerField(
        'количество',
        validators=[MinValueValidator(MIN_INGREDIENT_AMOUNT)],
    )

    class Meta:
        verbose_name = 'ингредиент рецепта'
        verbose_name_plural = 'Ингредиенты рецептов'
        constraints = [
            models.UniqueConstraint(
                fields=('recipe', 'ingredient'),
                name='unique_recipe_ingredient',
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gte=MIN_INGREDIENT_AMOUNT),
                name='recipe_ingredient_amount_gte_1',
            ),
        ]

    def __str__(self):
        return (
            f'{self.recipe_id}: {self.ingredient.name} ({self.amount}'
            f'{self.ingredient.measurement_unit})'
        )


class UserRecipe(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='пользователь',
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        verbose_name='рецепт',
    )

    class Meta:
        abstract = True

    def __str__(self):
        return f'{self.user.username} -> {self.recipe.name}'


class FavoriteRecipe(UserRecipe):
    class Meta:
        default_related_name = 'favorites'
        verbose_name = 'избранный рецепт'
        verbose_name_plural = 'Избранные рецепты'
        constraints = [
            models.UniqueConstraint(
                fields=('user', 'recipe'),
                name='unique_favorite_recipe',
            ),
        ]


class ShoppingCart(UserRecipe):
    class Meta:
        default_related_name = 'shopping_cart'
        verbose_name = 'рецепт в корзине'
        verbose_name_plural = 'Рецепты в корзине'
        constraints = [
            models.UniqueConstraint(
                fields=('user', 'recipe'),
                name='unique_user_shopping_cart_recipe',
            ),
        ]
