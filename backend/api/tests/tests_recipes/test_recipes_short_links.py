from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import Recipe
from users.models import User


class RecipeShortLinkAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            username='author',
            email='author@mail.ru',
        )
        cls.recipe = Recipe.objects.create(
            name='название',
            text='описание приготовления',
            image='recipes/images/test.jpg',
            cooking_time=30,
            author=cls.author,
        )
        cls.link_url = reverse('recipe-get-link', args=[cls.recipe.id])
        cls.short_url = reverse('recipe-short-link', args=[cls.recipe.id])

    def test_guest_can_get_short_link(self):
        response = self.client.get(self.link_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {'short-link': f'http://testserver{self.short_url}'},
        )

    @override_settings(FRONTEND_URL='https://foodgram.example')
    def test_short_link_redirects_to_recipe(self):
        for recipe_id in (self.recipe.id, self.recipe.id + 1):
            with self.subTest(recipe_id=recipe_id):
                url = reverse('recipe-short-link', args=[recipe_id])
                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_302_FOUND,
                )
                self.assertEqual(
                    response['Location'],
                    f'https://foodgram.example/recipes/{recipe_id}/',
                )

    def test_cannot_get_link_for_missing_recipe(self):
        url = reverse('recipe-get-link', args=[self.recipe.id + 1])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
