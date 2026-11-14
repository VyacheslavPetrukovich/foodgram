from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import User


@override_settings(STORAGES={
    'default': {
        'BACKEND': 'django.core.files.storage.InMemoryStorage',
    },
})
class UserAvatarAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='user',
            email='user@mail.ru',
        )
        cls.image = (
            'data:image/png;base64,'
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1Pe'
            'AAAADElEQVR4nGP4//8/AAX+Av4N70a4AAAAAElFTkSuQmCC'
        )
        cls.url = reverse('user-me-avatar')

    def test_user_can_upload_and_delete_avatar(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.put(
            self.url,
            data={'avatar': self.image},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        avatar_name = self.user.avatar.name
        self.assertTrue(self.user.avatar.storage.exists(avatar_name))
        self.assertEqual(
            response.data,
            {'avatar': f'http://testserver{self.user.avatar.url}'},
        )

        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.user.refresh_from_db()
        self.assertFalse(self.user.avatar)
        self.assertFalse(self.user.avatar.storage.exists(avatar_name))

    def test_invalid_avatar_is_rejected(self):
        self.client.force_authenticate(user=self.user)

        for data in ({}, {'avatar': 'data:image/png;base64,broken'}):
            with self.subTest(data=data):
                response = self.client.put(
                    self.url,
                    data=data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )
                self.assertIn('avatar', response.data)
                self.user.refresh_from_db()
                self.assertFalse(self.user.avatar)

    def test_guest_cannot_change_avatar(self):
        response = self.client.put(
            self.url,
            data={'avatar': self.image},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
