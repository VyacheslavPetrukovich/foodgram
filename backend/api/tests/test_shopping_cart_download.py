from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import (
    Ingredient,
    Recipe,
    RecipeIngredient,
    ShoppingCart,
)
from users.models import User


class ShoppingCartDownloadAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='user',
            email='user@mail.ru',
        )
        cls.other_user = User.objects.create_user(
            username='other-user',
            email='other@mail.ru',
        )
        flour = Ingredient.objects.create(name='мука', measurement_unit='г')
        milk = Ingredient.objects.create(name='молоко', measurement_unit='мл')
        recipe1 = Recipe.objects.create(
            name='первый рецепт',
            text='описание приготовления',
            image='recipes/images/test1.jpg',
            cooking_time=10,
            author=cls.other_user,
        )
        recipe2 = Recipe.objects.create(
            name='второй рецепт',
            text='описание приготовления',
            image='recipes/images/test2.jpg',
            cooking_time=20,
            author=cls.other_user,
        )
        other_recipe = Recipe.objects.create(
            name='рецепт из чужой корзины',
            text='описание приготовления',
            image='recipes/images/other.jpg',
            cooking_time=30,
            author=cls.other_user,
        )
        for recipe, amount, user in (
            (recipe1, 200, cls.user),
            (recipe2, 300, cls.user),
            (other_recipe, 900, cls.other_user),
        ):
            RecipeIngredient.objects.create(
                recipe=recipe,
                ingredient=flour,
                amount=amount,
            )
            ShoppingCart.objects.create(user=user, recipe=recipe)
        RecipeIngredient.objects.create(
            recipe=recipe1,
            ingredient=milk,
            amount=100,
        )
        ShoppingCart.objects.create(user=cls.other_user, recipe=recipe1)
        cls.url = reverse('recipe-download-shopping-cart')

    def test_user_can_download_shopping_cart(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        self.assertEqual(
            response['Content-Disposition'],
            'attachment; filename="shopping_cart.txt"',
        )
        lines = response.content.decode('utf-8').splitlines()
        self.assertEqual(lines[:2], ['Список покупок:', ''])
        self.assertCountEqual(lines[2:], ['мука — 500 г', 'молоко — 100 мл'])

    def test_user_can_download_empty_shopping_cart(self):
        ShoppingCart.objects.filter(user=self.user).delete()
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.content.decode('utf-8'),
            'Список покупок:\n',
        )

    def test_guest_cannot_download_shopping_cart(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
