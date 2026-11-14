from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from recipes.models import Tag


class TagAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tag = Tag.objects.create(
            name='Ужин',
            slug='dinner',
        )

    def test_guest_can_get_tags(self):
        url = reverse('tag-list')
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        expected_data = [
            {
                'id': self.tag.id,
                'name': 'Ужин',
                'slug': 'dinner',
            },
        ]
        self.assertEqual(response.data, expected_data)

    def test_guest_can_get_tag(self):
        url = reverse('tag-detail', kwargs={'pk': self.tag.id})
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        expected_data = {
            'id': self.tag.id,
            'name': 'Ужин',
            'slug': 'dinner',
        }
        self.assertEqual(response.data, expected_data)

    def test_guest_gets_404_for_missing_tag(self):
        url = reverse('tag-detail', kwargs={'pk': self.tag.id + 1})
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_guest_cannot_create_tag(self):
        url = reverse('tag-list')
        count_before = Tag.objects.count()
        response = self.client.post(
            url,
            data={'name': 'Завтрак', 'slug': 'breakfast'},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(Tag.objects.count(), count_before)
