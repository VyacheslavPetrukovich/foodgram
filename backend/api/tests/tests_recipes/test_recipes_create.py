from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import Ingredient, Recipe, Tag
from users.models import User


@override_settings(STORAGES={
    'default': {
        'BACKEND': 'django.core.files.storage.InMemoryStorage',
    },
})
class RecipeCreateAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            username='admin',
            email='test@mail.ru',
            password='FHSJKSIOFDL1',
            first_name='Test',
            last_name='Test',
        )
        cls.tag1 = Tag.objects.create(
            name='Обед',
            slug='lunch',
        )
        cls.tag2 = Tag.objects.create(
            name='Ужин',
            slug='dinner',
        )
        cls.ingredient1 = Ingredient.objects.create(
            name='Соль',
            measurement_unit='г',
        )
        cls.ingredient2 = Ingredient.objects.create(
            name='Перец',
            measurement_unit='г',
        )
        cls.url = reverse('recipe-list')

    def setUp(self):
        self.recipe_data = {
            'name': 'название',
            'text': 'описание приготовления',
            'cooking_time': 90,
            'tags': [self.tag1.id, self.tag2.id],
            'ingredients': [
                {'id': self.ingredient1.id, 'amount': 5},
                {'id': self.ingredient2.id, 'amount': 10},
            ],
            'image': (
                'data:image/png;base64,'
                'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1Pe'
                'AAAADElEQVR4nGP4//8/AAX+Av4N70a4AAAAAElFTkSuQmCC'
            ),
        }

    def test_user_can_create_recipe(self):
        self.client.force_authenticate(user=self.author)
        count_before = Recipe.objects.count()
        response = self.client.post(
            self.url,
            data=self.recipe_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(Recipe.objects.count(), count_before + 1)

        recipe = Recipe.objects.get(id=response.data['id'])

        self.assertEqual(recipe.name, self.recipe_data['name'])
        self.assertEqual(recipe.text, self.recipe_data['text'])
        self.assertEqual(recipe.cooking_time, self.recipe_data['cooking_time'])
        self.assertEqual(recipe.author_id, self.author.id)

        self.assertCountEqual(
            recipe.tags.values_list('id', flat=True),
            self.recipe_data['tags'],
        )
        expected_ingredients = [
            (item['id'], item['amount'])
            for item in self.recipe_data['ingredients']
        ]
        self.assertCountEqual(
            recipe.ingredient_entries.values_list('ingredient_id', 'amount'),
            expected_ingredients,
        )

        self.assertTrue(recipe.image.name.endswith('.png'))
        self.assertTrue(recipe.image.storage.exists(recipe.image.name))

    def test_guest_cannot_create_recipe(self):
        count_before = Recipe.objects.count()
        response = self.client.post(
            self.url,
            data=self.recipe_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(Recipe.objects.count(), count_before)

    def test_empty_collections_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        count_before = Recipe.objects.count()

        for field in ('ingredients', 'tags'):
            with self.subTest(field=field):
                data = self.recipe_data.copy()
                data[field] = []

                response = self.client.post(
                    self.url,
                    data=data,
                    format='json',
                )
                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self.assertEqual(Recipe.objects.count(), count_before)

    def test_duplicate_items_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        count_before = Recipe.objects.count()

        cases = {
            'tags': [self.tag1.id, self.tag1.id],
            'ingredients': [
                {'id': self.ingredient1.id, 'amount': 5},
                {'id': self.ingredient1.id, 'amount': 10},
            ],
        }

        for field, value in cases.items():
            with self.subTest(field=field):
                data = self.recipe_data.copy()
                data[field] = value

                response = self.client.post(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self.assertEqual(Recipe.objects.count(), count_before)

    def test_nonexistent_items_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        count_before = Recipe.objects.count()

        missing_tag_id = max(self.tag1.id, self.tag2.id) + 1
        missing_ingredient_id = max(
            self.ingredient1.id,
            self.ingredient2.id,
        ) + 1

        cases = {
            'tags': [missing_tag_id],
            'ingredients': [
                {'id': missing_ingredient_id, 'amount': 5},
            ],
        }

        for field, value in cases.items():
            with self.subTest(field=field):
                data = self.recipe_data.copy()
                data[field] = value

                response = self.client.post(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self.assertEqual(Recipe.objects.count(), count_before)

    def test_nonpositive_values_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        count_before = Recipe.objects.count()

        cases = [
            ('cooking_time', 0),
            ('cooking_time', -1),
            (
                'ingredients',
                [{'id': self.ingredient1.id, 'amount': 0}],
            ),
            (
                'ingredients',
                [{'id': self.ingredient1.id, 'amount': -1}],
            ),
        ]

        for field, value in cases:
            with self.subTest(field=field, value=value):
                data = self.recipe_data.copy()
                data[field] = value

                response = self.client.post(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self.assertEqual(Recipe.objects.count(), count_before)

    def test_invalid_images_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        count_before = Recipe.objects.count()

        cases = [
            '',
            None,
            'data:image/png,broken',
            'data:image/png;base64,@@@',
            'data:image/png;base64,aGVsbG8=',
        ]

        for value in cases:
            with self.subTest(value=value):
                data = self.recipe_data.copy()
                data['image'] = value

                response = self.client.post(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn('image', response.data)
                self.assertEqual(Recipe.objects.count(), count_before)
