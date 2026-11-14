from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import FavoriteRecipe, Recipe, ShoppingCart
from users.models import User


class FavoriteRecipeAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            username='admin',
            email='test@mail.ru',
            password='FHSJKSIOFDL1',
            first_name='Test',
            last_name='Test',
        )
        cls.user = User.objects.create_user(
            username='user',
            email='user@mail.ru',
            password='FHSJKSIOFDL2',
            first_name='Other',
            last_name='User',
        )
        cls.recipe = Recipe.objects.create(
            name='название',
            text='описание приготовления',
            image='recipes/images/test.jpg',
            cooking_time=90,
            author=cls.author,
        )
        cls.url = reverse('recipe-favorite', args=[cls.recipe.id])

    def test_user_can_add_favorite(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertCountEqual(
            FavoriteRecipe.objects.values_list('user_id', 'recipe_id'),
            [(self.user.id, self.recipe.id)],
        )
        self.assertEqual(
            response.data,
            {
                'id': self.recipe.id,
                'name': self.recipe.name,
                'image': f'http://testserver{self.recipe.image.url}',
                'cooking_time': self.recipe.cooking_time,
            },
        )

    def test_user_cannot_add_duplicate_favorite(self):
        favorite = FavoriteRecipe.objects.create(
            user=self.user,
            recipe=self.recipe,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('errors', response.data)
        self.assertEqual(
            list(FavoriteRecipe.objects.values_list('id', flat=True)),
            [favorite.id],
        )

    def test_user_can_remove_favorite(self):
        other_recipe = Recipe.objects.create(
            name='другой рецепт',
            text='описание другого рецепта',
            image='recipes/images/other.jpg',
            cooking_time=30,
            author=self.author,
        )
        FavoriteRecipe.objects.create(
            user=self.user,
            recipe=self.recipe,
        )
        other_user_favorite = FavoriteRecipe.objects.create(
            user=self.author,
            recipe=self.recipe,
        )
        other_recipe_favorite = FavoriteRecipe.objects.create(
            user=self.user,
            recipe=other_recipe,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertEqual(response.content, b'')
        self.assertCountEqual(
            FavoriteRecipe.objects.values_list('id', flat=True),
            [other_user_favorite.id, other_recipe_favorite.id],
        )
        self.assertCountEqual(
            Recipe.objects.values_list('id', flat=True),
            [self.recipe.id, other_recipe.id],
        )

    def test_user_cannot_remove_missing_favorite(self):
        other_user_favorite = FavoriteRecipe.objects.create(
            user=self.author,
            recipe=self.recipe,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('errors', response.data)
        self.assertEqual(
            list(FavoriteRecipe.objects.values_list('id', flat=True)),
            [other_user_favorite.id],
        )
        self.assertTrue(Recipe.objects.filter(id=self.recipe.id).exists())

    def test_guest_cannot_change_favorites(self):
        favorite = FavoriteRecipe.objects.create(
            user=self.user,
            recipe=self.recipe,
        )

        for method in ('post', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.client, method)(self.url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_401_UNAUTHORIZED,
                )
                self.assertEqual(
                    list(FavoriteRecipe.objects.values_list('id', flat=True)),
                    [favorite.id],
                )

    def test_missing_recipe(self):
        favorite = FavoriteRecipe.objects.create(
            user=self.user,
            recipe=self.recipe,
        )
        self.client.force_authenticate(user=self.user)
        url = reverse('recipe-favorite', args=[self.recipe.id + 1])

        for method in ('post', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_404_NOT_FOUND,
                )
                self.assertEqual(
                    list(FavoriteRecipe.objects.values_list('id', flat=True)),
                    [favorite.id],
                )


class ShoppingCartAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            username='admin',
            email='test@mail.ru',
            password='FHSJKSIOFDL1',
            first_name='Test',
            last_name='Test',
        )
        cls.user = User.objects.create_user(
            username='user',
            email='user@mail.ru',
            password='FHSJKSIOFDL2',
            first_name='Other',
            last_name='User',
        )
        cls.recipe = Recipe.objects.create(
            name='название',
            text='описание приготовления',
            image='recipes/images/test.jpg',
            cooking_time=90,
            author=cls.author,
        )
        cls.url = reverse('recipe-shopping-cart', args=[cls.recipe.id])

    def test_user_can_add_to_shopping_cart(self):
        favorite = FavoriteRecipe.objects.create(
            user=self.user,
            recipe=self.recipe,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertCountEqual(
            ShoppingCart.objects.values_list('user_id', 'recipe_id'),
            [(self.user.id, self.recipe.id)],
        )
        self.assertEqual(
            response.data,
            {
                'id': self.recipe.id,
                'name': self.recipe.name,
                'image': f'http://testserver{self.recipe.image.url}',
                'cooking_time': self.recipe.cooking_time,
            },
        )
        self.assertEqual(
            list(FavoriteRecipe.objects.values_list('id', flat=True)),
            [favorite.id],
        )

    def test_user_cannot_add_duplicate_recipe(self):
        cart_entry = ShoppingCart.objects.create(
            user=self.user,
            recipe=self.recipe,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('errors', response.data)
        self.assertEqual(
            list(ShoppingCart.objects.values_list('id', flat=True)),
            [cart_entry.id],
        )

    def test_user_can_remove_from_shopping_cart(self):
        other_recipe = Recipe.objects.create(
            name='другой рецепт',
            text='описание другого рецепта',
            image='recipes/images/other.jpg',
            cooking_time=30,
            author=self.author,
        )
        ShoppingCart.objects.create(
            user=self.user,
            recipe=self.recipe,
        )
        other_user_entry = ShoppingCart.objects.create(
            user=self.author,
            recipe=self.recipe,
        )
        other_recipe_entry = ShoppingCart.objects.create(
            user=self.user,
            recipe=other_recipe,
        )
        favorite = FavoriteRecipe.objects.create(
            user=self.user,
            recipe=self.recipe,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertEqual(response.content, b'')
        self.assertCountEqual(
            ShoppingCart.objects.values_list('id', flat=True),
            [other_user_entry.id, other_recipe_entry.id],
        )
        self.assertCountEqual(
            Recipe.objects.values_list('id', flat=True),
            [self.recipe.id, other_recipe.id],
        )
        self.assertEqual(
            list(FavoriteRecipe.objects.values_list('id', flat=True)),
            [favorite.id],
        )

    def test_user_cannot_remove_missing_cart_entry(self):
        other_user_entry = ShoppingCart.objects.create(
            user=self.author,
            recipe=self.recipe,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('errors', response.data)
        self.assertEqual(
            list(ShoppingCart.objects.values_list('id', flat=True)),
            [other_user_entry.id],
        )
        self.assertTrue(Recipe.objects.filter(id=self.recipe.id).exists())

    def test_guest_cannot_change_shopping_cart(self):
        cart_entry = ShoppingCart.objects.create(
            user=self.user,
            recipe=self.recipe,
        )

        for method in ('post', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.client, method)(self.url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_401_UNAUTHORIZED,
                )
                self.assertEqual(
                    list(ShoppingCart.objects.values_list('id', flat=True)),
                    [cart_entry.id],
                )

    def test_missing_recipe(self):
        cart_entry = ShoppingCart.objects.create(
            user=self.user,
            recipe=self.recipe,
        )
        self.client.force_authenticate(user=self.user)
        url = reverse('recipe-shopping-cart', args=[self.recipe.id + 1])

        for method in ('post', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_404_NOT_FOUND,
                )
                self.assertEqual(
                    list(ShoppingCart.objects.values_list('id', flat=True)),
                    [cart_entry.id],
                )
