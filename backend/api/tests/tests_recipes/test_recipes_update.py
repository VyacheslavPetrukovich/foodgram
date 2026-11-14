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
class RecipeUpdateAPITests(APITestCase):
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
        cls.recipe = Recipe.objects.create(
            name='название',
            text='описание приготовления',
            image='recipes/images/test.jpg',
            cooking_time=90,
            author=cls.author,
        )
        cls.recipe.tags.add(cls.tag1)
        cls.recipe.ingredients.add(
            cls.ingredient1,
            through_defaults={'amount': 5},
        )
        cls.recipe.ingredients.add(
            cls.ingredient2,
            through_defaults={'amount': 10},
        )
        cls.url = reverse('recipe-detail', args=[cls.recipe.id])

    def setUp(self):
        self.recipe_data = {
            'name': 'новое название',
            'text': 'новое описание приготовления',
            'cooking_time': 30,
            'tags': [self.tag2.id],
            'ingredients': [
                {'id': self.ingredient2.id, 'amount': 15},
            ],
        }
        self.original_recipe = Recipe.objects.get(id=self.recipe.id)
        self.count_before = Recipe.objects.count()

    def _assert_recipe_unchanged(self):
        self.recipe.refresh_from_db()

        self.assertEqual(Recipe.objects.count(), self.count_before)
        self.assertEqual(self.recipe.name, self.original_recipe.name)
        self.assertEqual(self.recipe.text, self.original_recipe.text)
        self.assertEqual(
            self.recipe.cooking_time,
            self.original_recipe.cooking_time,
        )
        self.assertEqual(self.recipe.author_id, self.author.id)
        self.assertEqual(
            self.recipe.image.name,
            self.original_recipe.image.name,
        )
        self.assertCountEqual(
            self.recipe.tags.values_list('id', flat=True),
            [self.tag1.id],
        )
        self.assertCountEqual(
            self.recipe.ingredient_entries.values_list(
                'ingredient_id', 'amount',
            ),
            [
                (self.ingredient1.id, 5),
                (self.ingredient2.id, 10),
            ],
        )

    def test_author_can_update_recipe(self):
        self.client.force_authenticate(user=self.author)
        response = self.client.patch(
            self.url,
            data=self.recipe_data,
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Recipe.objects.count(), self.count_before)
        self.recipe.refresh_from_db()

        self.assertEqual(self.recipe.name, self.recipe_data['name'])
        self.assertEqual(self.recipe.text, self.recipe_data['text'])
        self.assertEqual(
            self.recipe.cooking_time,
            self.recipe_data['cooking_time'],
        )
        self.assertEqual(self.recipe.author_id, self.author.id)
        self.assertEqual(
            self.recipe.image.name,
            self.original_recipe.image.name,
        )
        self.assertCountEqual(
            self.recipe.tags.values_list('id', flat=True),
            self.recipe_data['tags'],
        )
        self.assertCountEqual(
            self.recipe.ingredient_entries.values_list(
                'ingredient_id', 'amount',
            ),
            [(self.ingredient2.id, 15)],
        )

        self.assertEqual(response.data['id'], self.recipe.id)
        self.assertEqual(response.data['author']['id'], self.author.id)
        self.assertEqual(response.data['name'], self.recipe_data['name'])
        self.assertEqual(response.data['text'], self.recipe_data['text'])
        self.assertEqual(
            response.data['cooking_time'],
            self.recipe_data['cooking_time'],
        )
        self.assertTrue(
            response.data['image'].endswith(self.recipe.image.name),
        )

        expected_tags = [
            {
                'id': self.tag2.id,
                'name': self.tag2.name,
                'slug': self.tag2.slug,
            },
        ]
        self.assertEqual(response.data['tags'], expected_tags)

        expected_ingredients = [
            {
                'id': self.ingredient2.id,
                'name': self.ingredient2.name,
                'measurement_unit': self.ingredient2.measurement_unit,
                'amount': 15,
            },
        ]
        self.assertEqual(
            response.data['ingredients'],
            expected_ingredients,
        )

    def test_author_can_replace_image(self):
        self.client.force_authenticate(user=self.author)
        data = self.recipe_data.copy()
        data['image'] = (
            'data:image/png;base64,'
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1Pe'
            'AAAADElEQVR4nGP4//8/AAX+Av4N70a4AAAAAElFTkSuQmCC'
        )
        response = self.client.patch(
            self.url,
            data=data,
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.recipe.refresh_from_db()

        self.assertNotEqual(
            self.recipe.image.name,
            self.original_recipe.image.name,
        )
        self.assertTrue(self.recipe.image.name.endswith('.png'))
        self.assertTrue(
            self.recipe.image.storage.exists(self.recipe.image.name),
        )
        self.assertTrue(
            response.data['image'].endswith(self.recipe.image.name),
        )

    def test_author_cannot_change_id_or_author(self):
        self.client.force_authenticate(user=self.author)
        data = self.recipe_data.copy()
        data['id'] = self.recipe.id + 1
        data['author'] = self.other_user.id
        response = self.client.patch(
            self.url,
            data=data,
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.recipe.refresh_from_db()

        self.assertEqual(self.recipe.id, self.original_recipe.id)
        self.assertEqual(self.recipe.author_id, self.author.id)
        self.assertEqual(response.data['id'], self.original_recipe.id)
        self.assertEqual(response.data['author']['id'], self.author.id)
        self.assertEqual(Recipe.objects.count(), self.count_before)

    def test_guest_cannot_update_recipe(self):
        response = self.client.patch(
            self.url,
            data=self.recipe_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self._assert_recipe_unchanged()

    def test_other_user_cannot_update_recipe(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.patch(
            self.url,
            data=self.recipe_data,
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self._assert_recipe_unchanged()

    def test_missing_recipe(self):
        self.client.force_authenticate(user=self.author)
        url = reverse('recipe-detail', args=[self.recipe.id + 1])
        response = self.client.patch(
            url,
            data=self.recipe_data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self._assert_recipe_unchanged()

    def test_required_fields_cannot_be_omitted(self):
        self.client.force_authenticate(user=self.author)

        for field in self.recipe_data:
            with self.subTest(field=field):
                data = self.recipe_data.copy()
                del data[field]
                response = self.client.patch(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self._assert_recipe_unchanged()

    def test_empty_fields_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        cases = {
            'ingredients': [],
            'tags': [],
            'name': '',
            'text': '',
        }

        for field, value in cases.items():
            with self.subTest(field=field):
                data = self.recipe_data.copy()
                data[field] = value
                response = self.client.patch(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self._assert_recipe_unchanged()

    def test_duplicate_items_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        cases = {
            'tags': [self.tag2.id, self.tag2.id],
            'ingredients': [
                {'id': self.ingredient2.id, 'amount': 15},
                {'id': self.ingredient2.id, 'amount': 20},
            ],
        }

        for field, value in cases.items():
            with self.subTest(field=field):
                data = self.recipe_data.copy()
                data[field] = value
                response = self.client.patch(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self._assert_recipe_unchanged()

    def test_nonexistent_items_are_rejected(self):
        self.client.force_authenticate(user=self.author)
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
                response = self.client.patch(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self._assert_recipe_unchanged()

    def test_incomplete_ingredients_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        cases = [
            ({'amount': 5}, ('id',)),
            ({'id': self.ingredient2.id}, ('amount',)),
            ({}, ('id', 'amount')),
        ]

        for ingredient, missing_fields in cases:
            with self.subTest(missing_fields=missing_fields):
                data = self.recipe_data.copy()
                data['ingredients'] = [ingredient]
                response = self.client.patch(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn('ingredients', response.data)
                for field in missing_fields:
                    self.assertIn(field, response.data['ingredients'][0])
                self._assert_recipe_unchanged()

    def test_nonpositive_values_are_rejected(self):
        self.client.force_authenticate(user=self.author)
        cases = [
            ('cooking_time', 0),
            ('cooking_time', -1),
            (
                'ingredients',
                [{'id': self.ingredient2.id, 'amount': 0}],
            ),
            (
                'ingredients',
                [{'id': self.ingredient2.id, 'amount': -1}],
            ),
        ]

        for field, value in cases:
            with self.subTest(field=field, value=value):
                data = self.recipe_data.copy()
                data[field] = value
                response = self.client.patch(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn(field, response.data)
                self._assert_recipe_unchanged()

    def test_invalid_images_are_rejected(self):
        self.client.force_authenticate(user=self.author)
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
                response = self.client.patch(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn('image', response.data)
                self._assert_recipe_unchanged()
