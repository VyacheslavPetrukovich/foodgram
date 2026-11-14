from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import Ingredient


class IngredientAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ingredient = Ingredient.objects.create(
            name='Соль',
            measurement_unit='г',
        )

    def test_guest_can_get_ingredients(self):
        url = reverse('ingredient-list')
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        expected_data = [
            {
                'id': self.ingredient.id,
                'name': 'Соль',
                'measurement_unit': 'г',
            },
        ]
        self.assertEqual(response.data, expected_data)

    def test_guest_can_get_ingredient(self):
        url = reverse('ingredient-detail', kwargs={'pk': self.ingredient.id})
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        expected_data = {
            'id': self.ingredient.id,
            'name': 'Соль',
            'measurement_unit': 'г',
        }
        self.assertEqual(response.data, expected_data)

    def test_guest_gets_404_for_missing_ingredient(self):
        url = reverse(
            'ingredient-detail', kwargs={'pk': self.ingredient.id + 1},
        )
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_guest_cannot_create_ingredient(self):
        url = reverse('ingredient-list')
        count_before = Ingredient.objects.count()
        response = self.client.post(
            url,
            data={'name': 'Перец', 'measurement_unit': 'г'},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(Ingredient.objects.count(), count_before)


class IngredientSearchAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ingredient1 = Ingredient.objects.create(
            name='соль',
            measurement_unit='г',
        )
        cls.ingredient2 = Ingredient.objects.create(
            name='соль морская',
            measurement_unit='г',
        )
        cls.ingredient3 = Ingredient.objects.create(
            name='фасоль',
            measurement_unit='г',
        )

    def test_search_matches_name_prefix(self):
        url = reverse('ingredient-list')
        cases = [
            ('со', [self.ingredient1.id, self.ingredient2.id]),
            ('соль м', [self.ingredient2.id]),
        ]

        for name, expected_ids in cases:
            with self.subTest(name=name):
                response = self.client.get(url, {'name': name})

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                )
                results_ids = [item['id'] for item in response.data]
                self.assertCountEqual(results_ids, expected_ids)

    def test_search_no_matches(self):
        url = reverse('ingredient-list')
        response = self.client.get(url, {'name': 'несуществующий ингредиент'})

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, [])

    def test_search_ignores_case(self):
        url = reverse('ingredient-list')
        response = self.client.get(url, {'name': 'Со'})

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        results_ids = [item['id'] for item in response.data]

        self.assertCountEqual(
            results_ids,
            [self.ingredient1.id, self.ingredient2.id],
        )
