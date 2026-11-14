from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import Recipe
from users.models import Subscription, User


class SubscriptionAPITests(APITestCase):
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
        cls.recipe1 = Recipe.objects.create(
            name='название',
            text='описание приготовления',
            image='recipes/images/test.jpg',
            cooking_time=90,
            author=cls.author,
        )
        cls.recipe2 = Recipe.objects.create(
            name='второй рецепт',
            text='описание второго рецепта',
            image='recipes/images/test2.jpg',
            cooking_time=80,
            author=cls.author,
        )
        cls.url = reverse('user-subscribe', args=[cls.author.id])

    def test_user_can_subscribe(self):
        self.client.force_authenticate(user=self.user)
        cases = (
            (None, [self.recipe2.id, self.recipe1.id]),
            (1, [self.recipe2.id]),
            (0, []),
        )

        for limit, recipe_ids in cases:
            with self.subTest(recipes_limit=limit):
                Subscription.objects.filter(
                    user=self.user,
                    author=self.author,
                ).delete()
                url = self.url
                if limit is not None:
                    url = f'{url}?recipes_limit={limit}'
                response = self.client.post(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                )
                self.assertCountEqual(
                    Subscription.objects.values_list('user_id', 'author_id'),
                    [(self.user.id, self.author.id)],
                )
                self.assertEqual(response.data['id'], self.author.id)
                self.assertTrue(response.data['is_subscribed'])
                self.assertEqual(response.data['recipes_count'], 2)
                self.assertEqual(
                    [recipe['id'] for recipe in response.data['recipes']],
                    recipe_ids,
                )

    def test_user_cannot_subscribe_twice(self):
        subscription = Subscription.objects.create(
            user=self.user,
            author=self.author,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', response.data)
        self.assertEqual(
            list(Subscription.objects.values_list('id', flat=True)),
            [subscription.id],
        )

    def test_user_cannot_subscribe_to_self(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('user-subscribe', args=[self.user.id])
        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', response.data)
        self.assertFalse(Subscription.objects.exists())

    def test_user_can_unsubscribe(self):
        other_user = User.objects.create_user(
            username='other-user',
            email='other@mail.ru',
        )
        Subscription.objects.create(user=self.user, author=self.author)
        other_user_subscription = Subscription.objects.create(
            user=other_user,
            author=self.author,
        )
        other_author_subscription = Subscription.objects.create(
            user=self.user,
            author=other_user,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b'')
        self.assertCountEqual(
            Subscription.objects.values_list('id', flat=True),
            [other_user_subscription.id, other_author_subscription.id],
        )

    def test_user_cannot_remove_missing_subscription(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', response.data)
        self.assertFalse(Subscription.objects.exists())

    def test_guest_cannot_change_subscriptions(self):
        subscription = Subscription.objects.create(
            user=self.user,
            author=self.author,
        )

        for method in ('post', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.client, method)(self.url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_401_UNAUTHORIZED,
                )
                self.assertEqual(
                    list(Subscription.objects.values_list('id', flat=True)),
                    [subscription.id],
                )

    def test_missing_author(self):
        subscription = Subscription.objects.create(
            user=self.user,
            author=self.author,
        )
        self.client.force_authenticate(user=self.user)
        url = reverse('user-subscribe', args=[self.user.id + 1])

        for method in ('post', 'delete'):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_404_NOT_FOUND,
                )
                self.assertEqual(
                    list(Subscription.objects.values_list('id', flat=True)),
                    [subscription.id],
                )

    def test_invalid_recipes_limit(self):
        self.client.force_authenticate(user=self.user)

        for limit in ('-1', 'abc'):
            with self.subTest(recipes_limit=limit):
                response = self.client.post(
                    f'{self.url}?recipes_limit={limit}',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn('recipes_limit', response.data)
                self.assertFalse(Subscription.objects.exists())

    def test_user_gets_own_subscriptions(self):
        Subscription.objects.create(user=self.user, author=self.author)
        Subscription.objects.create(user=self.author, author=self.user)
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse('user-subscriptions'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(
            [author['id'] for author in response.data['results']],
            [self.author.id],
        )
        author = response.data['results'][0]
        self.assertTrue(author['is_subscribed'])
        self.assertEqual(author['recipes_count'], 2)
        self.assertCountEqual(
            [recipe['id'] for recipe in author['recipes']],
            [self.recipe1.id, self.recipe2.id],
        )

    def test_subscriptions_pagination(self):
        other_author = User.objects.create_user(
            username='other-author',
            email='other@mail.ru',
        )
        for author in (self.author, other_author):
            Subscription.objects.create(user=self.user, author=author)
        self.client.force_authenticate(user=self.user)
        response = self.client.get(
            reverse('user-subscriptions'),
            {'limit': 1, 'recipes_limit': 1},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
        self.assertIsNone(response.data['previous'])
        self.assertIsNotNone(response.data['next'])
        self.assertEqual(
            [author['id'] for author in response.data['results']],
            [self.author.id],
        )
        author = response.data['results'][0]
        self.assertEqual(author['recipes_count'], 2)
        self.assertEqual(
            [recipe['id'] for recipe in author['recipes']],
            [self.recipe2.id],
        )

        response = self.client.get(response.data['next'])

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data['next'])
        self.assertIsNotNone(response.data['previous'])
        self.assertEqual(
            [author['id'] for author in response.data['results']],
            [other_author.id],
        )

    def test_user_without_subscriptions_gets_empty_list(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse('user-subscriptions'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {'count': 0, 'next': None, 'previous': None, 'results': []},
        )

    def test_guest_cannot_get_subscriptions(self):
        response = self.client.get(reverse('user-subscriptions'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
