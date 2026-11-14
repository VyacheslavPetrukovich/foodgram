import base64
from uuid import uuid4

from django.core.files.base import ContentFile
from rest_framework import serializers


class Base64ImageField(serializers.ImageField):
    def to_internal_value(self, data):
        if isinstance(data, str) and data.startswith('data:image/'):
            try:
                header, encoded_image = data.split(';base64,', 1)
                ext = header.split('/')[-1]
                data = ContentFile(
                    base64.b64decode(encoded_image, validate=True),
                    name=f'{uuid4().hex}.{ext}',
                )
            except ValueError:
                raise serializers.ValidationError('Некорректное изображение.')
        return super().to_internal_value(data)
