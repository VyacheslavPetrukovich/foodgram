from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import (
    FavoriteRecipe,
    Ingredient,
    Recipe,
    RecipeIngredient,
    ShoppingCart,
    Tag,
)
from users.models import User


class RecipeDeleteAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            username='admin',
            email='test@mail.ru',
            password='FHSJKSIOFDL1',
            first_name='Test',
            last_name='Test',
        )
        cls.other_user = User.objects.create_user(
            username='other',
            email='other@mail.ru',
            password='FHSJKSIOFDL2',
            first_name='Other',
            last_name='User',
        )
        cls.tag = Tag.objects.create(
            name='Обед',
            slug='lunch',
        )
        cls.ingredient = Ingredient.objects.create(
            name='Соль',
            measurement_unit='г',
        )
        cls.recipe = Recipe.objects.create(
            name='название',
            text='описание приготовления',
            image='recipes/images/test.jpg',
            cooking_time=90,
            author=cls.author,
        )
        cls.other_recipe = Recipe.objects.create(
            name='другой рецепт',
            text='описание другого рецепта',
            image='recipes/images/other.jpg',
            cooking_time=30,
            author=cls.other_user,
        )
        for recipe, amount in (
            (cls.recipe, 5),
            (cls.other_recipe, 10),
        ):
            recipe.tags.add(cls.tag)
            recipe.ingredients.add(
                cls.ingredient,
                through_defaults={'amount': amount},
            )

        FavoriteRecipe.objects.create(
            user=cls.other_user,
            recipe=cls.recipe,
        )
        FavoriteRecipe.objects.create(
            user=cls.author,
            recipe=cls.other_recipe,
        )
        ShoppingCart.objects.create(
            user=cls.other_user,
            recipe=cls.recipe,
        )
        ShoppingCart.objects.create(
            user=cls.author,
            recipe=cls.other_recipe,
        )
        cls.url = reverse('recipe-detail', args=[cls.recipe.id])

    def _assert_recipes_unchanged(self):
        self.assertCountEqual(
            Recipe.objects.values_list('id', flat=True),
            [self.recipe.id, self.other_recipe.id],
        )
        self.assertCountEqual(
            RecipeIngredient.objects.values_list(
                'recipe_id', 'ingredient_id', 'amount',
            ),
            [
                (self.recipe.id, self.ingredient.id, 5),
                (self.other_recipe.id, self.ingredient.id, 10),
            ],
        )
        expected_links = [
            (self.other_user.id, self.recipe.id),
            (self.author.id, self.other_recipe.id),
        ]
        self.assertCountEqual(
            FavoriteRecipe.objects.values_list('user_id', 'recipe_id'),
            expected_links,
        )
        self.assertCountEqual(
            ShoppingCart.objects.values_list('user_id', 'recipe_id'),
            expected_links,
        )
        for recipe in (self.recipe, self.other_recipe):
            self.assertCountEqual(
                recipe.tags.values_list('id', flat=True),
                [self.tag.id],
            )
        self.assertCountEqual(
            Tag.objects.values_list('id', flat=True),
            [self.tag.id],
        )
        self.assertCountEqual(
            Ingredient.objects.values_list('id', flat=True),
            [self.ingredient.id],
        )

    def test_author_can_delete_recipe(self):
        self.client.force_authenticate(user=self.author)
        recipe_id = self.recipe.id
        count_before = Recipe.objects.count()
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b'')
        self.assertEqual(Recipe.objects.count(), count_before - 1)
        self.assertFalse(Recipe.objects.filter(id=recipe_id).exists())
        self.assertFalse(
            RecipeIngredient.objects.filter(recipe_id=recipe_id).exists(),
        )
        self.assertFalse(
            FavoriteRecipe.objects.filter(recipe_id=recipe_id).exists(),
        )
        self.assertFalse(
            ShoppingCart.objects.filter(recipe_id=recipe_id).exists(),
        )

        self.assertTrue(
            Recipe.objects.filter(id=self.other_recipe.id).exists(),
        )
        self.assertCountEqual(
            self.other_recipe.tags.values_list('id', flat=True),
            [self.tag.id],
        )
        self.assertCountEqual(
            RecipeIngredient.objects.values_list(
                'recipe_id', 'ingredient_id', 'amount',
            ),
            [(self.other_recipe.id, self.ingredient.id, 10)],
        )
        expected_links = [(self.author.id, self.other_recipe.id)]
        self.assertCountEqual(
            FavoriteRecipe.objects.values_list('user_id', 'recipe_id'),
            expected_links,
        )
        self.assertCountEqual(
            ShoppingCart.objects.values_list('user_id', 'recipe_id'),
            expected_links,
        )
        self.assertCountEqual(
            Tag.objects.values_list('id', flat=True),
            [self.tag.id],
        )
        self.assertCountEqual(
            Ingredient.objects.values_list('id', flat=True),
            [self.ingredient.id],
        )
        self.assertCountEqual(
            User.objects.values_list('id', flat=True),
            [self.author.id, self.other_user.id],
        )

    def test_guest_cannot_delete_recipe(self):
        response = self.client.delete(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self._assert_recipes_unchanged()

    def test_other_user_cannot_delete_recipe(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self._assert_recipes_unchanged()

    def test_missing_recipe(self):
        self.client.force_authenticate(user=self.author)
        missing_id = max(self.recipe.id, self.other_recipe.id) + 1
        url = reverse('recipe-detail', args=[missing_id])
        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self._assert_recipes_unchanged()
