from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import (
    FavoriteRecipe,
    Ingredient,
    Recipe,
    ShoppingCart,
    Tag,
)
from users.models import User


class RecipeReadAPITests(APITestCase):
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
        cls.recipe.tags.add(cls.tag)
        cls.recipe.ingredients.add(
            cls.ingredient,
            through_defaults={'amount': 5},
        )

    def test_guest_can_list_recipes(self):
        url = reverse('recipe-list')
        count_before = Recipe.objects.count()
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(response.data['count'], count_before)

        results_ids = [item['id'] for item in response.data['results']]
        self.assertEqual(results_ids, [self.recipe.id])

    def test_guest_detail(self):
        url = reverse('recipe-detail', args=[self.recipe.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.recipe.id)
        self.assertEqual(response.data['author']['id'], self.author.id)
        self.assertEqual(response.data['name'], self.recipe.name)
        self.assertEqual(response.data['text'], self.recipe.text)
        self.assertTrue(
            response.data['image'].endswith(self.recipe.image.name),
        )
        self.assertEqual(
            response.data['cooking_time'],
            self.recipe.cooking_time,
        )

        expected_tags = [
            {
                'id': self.tag.id,
                'name': self.tag.name,
                'slug': self.tag.slug,
            },
        ]
        self.assertEqual(response.data['tags'], expected_tags)

        expected_ingredients = [
            {
                'id': self.ingredient.id,
                'name': self.ingredient.name,
                'measurement_unit': self.ingredient.measurement_unit,
                'amount': 5,
            },
        ]
        self.assertEqual(
            response.data['ingredients'],
            expected_ingredients,
        )

        self.assertFalse(response.data['is_favorited'])
        self.assertFalse(response.data['is_in_shopping_cart'])

    def test_missing_recipe(self):
        url = reverse('recipe-detail', args=[self.recipe.id + 1])
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_auth_detail_flags(self):
        self.client.force_authenticate(user=self.author)
        FavoriteRecipe.objects.create(
            user=self.author,
            recipe=self.recipe,
        )
        ShoppingCart.objects.create(
            user=self.author,
            recipe=self.recipe,
        )
        url = reverse('recipe-detail', args=[self.recipe.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_favorited'])
        self.assertTrue(response.data['is_in_shopping_cart'])

    def test_recipe_pagination(self):
        second_recipe = Recipe.objects.create(
            name='второй рецепт',
            text='описание второго рецепта',
            image='recipes/images/second.jpg',
            cooking_time=30,
            author=self.author,
        )
        url = reverse('recipe-list')
        response = self.client.get(url, {'limit': 1})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertIsNone(response.data['previous'])
        self.assertIsNotNone(response.data['next'])

        results_ids = [item['id'] for item in response.data['results']]
        self.assertEqual(results_ids, [second_recipe.id])

        response = self.client.get(response.data['next'])

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertIsNotNone(response.data['previous'])
        self.assertIsNone(response.data['next'])

        results_ids = [item['id'] for item in response.data['results']]
        self.assertEqual(results_ids, [self.recipe.id])

    def test_filter_by_tag(self):
        second_tag = Tag.objects.create(
            name='Завтрак',
            slug='breakfast',
        )
        self.recipe.tags.add(second_tag)
        second_recipe = Recipe.objects.create(
            name='второй рецепт',
            text='описание второго рецепта',
            image='recipes/images/second.jpg',
            cooking_time=30,
            author=self.author,
        )
        second_recipe.tags.add(second_tag)
        url = reverse('recipe-list')
        cases = [
            (self.tag.slug, [self.recipe.id]),
            (
                [self.tag.slug, second_tag.slug],
                [self.recipe.id, second_recipe.id],
            ),
        ]

        for tags, expected_ids in cases:
            with self.subTest(tags=tags):
                response = self.client.get(url, {'tags': tags})

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(
                    response.data['count'],
                    len(expected_ids),
                )
                results_ids = [
                    item['id'] for item in response.data['results']
                ]
                self.assertCountEqual(results_ids, expected_ids)

    def test_filter_by_author(self):
        Recipe.objects.create(
            name='Рецепт другого автора',
            text='Описание рецепта другого автора',
            image='recipes/images/other.jpg',
            cooking_time=45,
            author=self.other_user,
        )
        url = reverse('recipe-list')
        response = self.client.get(
            url,
            {'author': self.author.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

        results_ids = [item['id'] for item in response.data['results']]
        self.assertEqual(results_ids, [self.recipe.id])

    def test_guest_personal_filters(self):
        url = reverse('recipe-list')

        for field in ('is_favorited', 'is_in_shopping_cart'):
            with self.subTest(field=field):
                response = self.client.get(url, {field: 1})

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data['count'], 0)
                self.assertEqual(response.data['results'], [])

    def test_user_cart_filter(self):
        other_recipe = Recipe.objects.create(
            name='второй рецепт',
            text='описание второго рецепта',
            image='recipes/images/second.jpg',
            cooking_time=30,
            author=self.author,
        )
        ShoppingCart.objects.create(
            user=self.author,
            recipe=self.recipe,
        )
        ShoppingCart.objects.create(
            user=self.other_user,
            recipe=other_recipe,
        )
        self.client.force_authenticate(user=self.author)
        url = reverse('recipe-list')
        response = self.client.get(url, {'is_in_shopping_cart': 1})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

        results_ids = [item['id'] for item in response.data['results']]
        self.assertEqual(results_ids, [self.recipe.id])

    def test_invalid_filters_are_rejected(self):
        url = reverse('recipe-list')
        cases = {
            'author': 'invalid',
            'is_favorited': 2,
            'is_in_shopping_cart': 2,
        }

        for field, value in cases.items():
            with self.subTest(field=field):
                response = self.client.get(url, {field: value})

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)

    def test_user_favorite_filter(self):
        other_recipe = Recipe.objects.create(
            name='второй рецепт',
            text='описание второго рецепта',
            image='recipes/images/second.jpg',
            cooking_time=30,
            author=self.author,
        )
        FavoriteRecipe.objects.create(
            user=self.author,
            recipe=self.recipe,
        )
        FavoriteRecipe.objects.create(
            user=self.other_user,
            recipe=other_recipe,
        )
        self.client.force_authenticate(user=self.author)
        url = reverse('recipe-list')
        response = self.client.get(url, {'is_favorited': 1})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

        results_ids = [item['id'] for item in response.data['results']]
        self.assertEqual(results_ids, [self.recipe.id])
