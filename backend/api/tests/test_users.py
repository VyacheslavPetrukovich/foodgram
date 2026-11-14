from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from users.models import User


class UserAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='admin',
            email='test@mail.ru',
            password='FHSJKSIOFDL1',
            first_name='Test',
            last_name='User',
        )

    def test_guest_can_register(self):
        url = reverse('user-list')
        response = self.client.post(
            url,
            data={
                'username': 'new-user',
                'email': 'new@mail.ru',
                'password': 'NewPassword123!',
                'first_name': 'New',
                'last_name': 'User',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertTrue(
            User.objects.filter(email='new@mail.ru').exists(),
        )
        self.assertEqual(response.data['email'], 'new@mail.ru')

    def test_cannot_register_duplicate_email(self):
        url = reverse('user-list')
        count_before = User.objects.count()
        response = self.client.post(
            url,
            data={
                'username': 'another-user',
                'email': self.user.email,
                'password': 'NewPassword123!',
                'first_name': 'Another',
                'last_name': 'User',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn('email', response.data)
        self.assertEqual(User.objects.count(), count_before)

    def test_guest_can_get_users(self):
        url = reverse('user-list')
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertIsInstance(response.data, dict)
        self.assertEqual(response.data['count'], User.objects.count())
        self.assertIsNone(response.data['next'])
        self.assertIsNone(response.data['previous'])

        results_ids = [item['id'] for item in response.data['results']]
        self.assertEqual(results_ids, [self.user.id])

    def test_guest_can_get_user(self):
        url = reverse('user-detail', args=[self.user.id])
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(response.data['id'], self.user.id)
        self.assertEqual(response.data['email'], self.user.email)
        self.assertEqual(response.data['username'], self.user.username)
        self.assertEqual(response.data['first_name'], self.user.first_name)
        self.assertEqual(response.data['last_name'], self.user.last_name)
        self.assertFalse(response.data['is_subscribed'])

    def test_guest_gets_404_for_missing_user(self):
        url = reverse('user-detail', args=[self.user.id + 1])
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_guest_cannot_get_me(self):
        url = reverse('user-me')
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_user_can_get_me(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('user-me')
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(response.data['id'], self.user.id)
        self.assertEqual(response.data['email'], self.user.email)

    def test_user_can_login(self):
        url = reverse('login')
        response = self.client.post(
            url,
            data={
                'email': self.user.email,
                'password': 'FHSJKSIOFDL1',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertIn('auth_token', response.data)

    def test_user_can_logout(self):
        token = Token.objects.create(user=self.user)
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {token.key}',
        )
        url = reverse('logout')
        response = self.client.post(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(Token.objects.filter(pk=token.pk).exists())

    def test_user_can_change_password(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('user-set-password')
        response = self.client.post(
            url,
            data={
                'current_password': 'FHSJKSIOFDL1',
                'new_password': 'NewPassword123!',
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.user.refresh_from_db()
        self.assertTrue(
            self.user.check_password('NewPassword123!'),
        )
