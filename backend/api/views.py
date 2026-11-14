import re

from django.conf import settings
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import redirect
from djoser.views import UserViewSet as DjoserUserViewSet
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.mixins import (
    CreateModelMixin,
    DestroyModelMixin,
    UpdateModelMixin,
)
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.viewsets import ReadOnlyModelViewSet

from recipes.models import (
    FavoriteRecipe,
    Ingredient,
    Recipe,
    RecipeIngredient,
    ShoppingCart,
    Tag,
)
from users.models import Subscription

from .pagination import RecipePagination
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    IngredientSerializer,
    RecipeMinifiedSerializer,
    RecipeReadSerializer,
    RecipeWriteSerializer,
    TagSerializer,
    UserAvatarSerializer,
    UserWithRecipesSerializer,
)


class TagViewSet(ReadOnlyModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = (AllowAny,)
    pagination_class = None


class IngredientViewSet(ReadOnlyModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    permission_classes = (AllowAny,)
    pagination_class = None

    def get_queryset(self):
        queryset = super().get_queryset()
        name = self.request.query_params.get('name', '')
        queryset = queryset.filter(name__iregex='^' + re.escape(name))
        return queryset


class UserViewSet(DjoserUserViewSet):
    def get_serializer_class(self):
        if self.action in ('subscribe', 'subscriptions'):
            return UserWithRecipesSerializer
        if self.action == 'me_avatar':
            return UserAvatarSerializer
        return super().get_serializer_class()

    def get_serializer_context(self):
        context = super().get_serializer_context()

        if self.action not in ('subscribe', 'subscriptions'):
            return context

        raw_limit = self.request.query_params.get('recipes_limit')
        if raw_limit is None:
            return context

        errors = {
            'recipes_limit': 'Введите целое число не меньше нуля.',
        }
        try:
            limit = int(raw_limit)
        except ValueError:
            raise ValidationError(errors)

        if limit < 0:
            raise ValidationError(errors)

        context['recipes_limit'] = limit
        return context

    @action(
        detail=True,
        methods=('post', 'delete'),
        permission_classes=(IsAuthenticated,),
    )
    def subscribe(self, request, id=None):
        author = self.get_object()
        user = request.user

        if request.method == 'POST':
            if user.id == author.id:
                return Response(
                    {'errors': 'Нельзя подписаться на себя.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer = self.get_serializer(author)
            _, created = Subscription.objects.get_or_create(
                user=user,
                author=author,
            )
            if not created:
                return Response(
                    {'errors': 'Вы уже подписаны на этого автора.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED,
            )

        deleted_count, _ = Subscription.objects.filter(
            user=user,
            author=author,
        ).delete()
        if not deleted_count:
            return Response(
                {'errors': 'Вы не подписаны на этого автора.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=('get',),
        permission_classes=(IsAuthenticated,),
    )
    def subscriptions(self, request):
        queryset = self.get_queryset().filter(subscribers__user=request.user)
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @action(
        detail=False,
        methods=('put', 'delete'),
        permission_classes=(IsAuthenticated,),
        url_path='me/avatar',
    )
    def me_avatar(self, request):
        user = request.user

        if request.method == 'PUT':
            serializer = self.get_serializer(instance=user, data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        user.avatar.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RecipeViewSet(
    CreateModelMixin,
    DestroyModelMixin,
    UpdateModelMixin,
    ReadOnlyModelViewSet,
):
    queryset = Recipe.objects.all()
    permission_classes = (IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly)
    pagination_class = RecipePagination
    http_method_names = (
        'get',
        'post',
        'patch',
        'delete',
        'head',
        'options',
    )

    def get_queryset(self):
        queryset = super().get_queryset()

        tags = self.request.query_params.getlist('tags')
        if tags:
            queryset = queryset.filter(tags__slug__in=tags).distinct()

        author = self.request.query_params.get('author')
        if author is not None:
            try:
                author = int(author)
            except ValueError:
                raise ValidationError(
                    {'author': 'Укажите целочисленный ID автора.'},
                )
            queryset = queryset.filter(author_id=author)

        is_favorited = self.request.query_params.get('is_favorited')
        if is_favorited not in (None, '0', '1'):
            raise ValidationError(
                {'is_favorited': 'Укажите 0 или 1.'},
            )

        if is_favorited == '1':
            if self.request.user.is_authenticated:
                queryset = queryset.filter(favorites__user=self.request.user)
            else:
                queryset = queryset.none()

        is_in_shopping_cart = self.request.query_params.get(
            'is_in_shopping_cart',
        )
        if is_in_shopping_cart not in (None, '0', '1'):
            raise ValidationError(
                {'is_in_shopping_cart': 'Укажите 0 или 1.'},
            )

        if is_in_shopping_cart == '1':
            if self.request.user.is_authenticated:
                queryset = queryset.filter(
                    shopping_cart__user=self.request.user,
                )
            else:
                queryset = queryset.none()
        return queryset

    def get_serializer_class(self):
        if self.action in ('create', 'partial_update'):
            return RecipeWriteSerializer
        return RecipeReadSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def _change_recipe_relation(self, request, model):
        recipe = self.get_object()
        user = request.user

        if request.method == 'POST':
            _, created = model.objects.get_or_create(
                user=request.user,
                recipe=recipe,
            )

            if not created:
                return Response(
                    {'errors': 'Действие уже выполнено.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer = RecipeMinifiedSerializer(
                recipe,
                context=self.get_serializer_context(),
            )
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED,
            )

        deleted_count, _ = model.objects.filter(
            user=user,
            recipe=recipe,
        ).delete()

        if not deleted_count:
            return Response(
                {'errors': 'Рецепта нет в списке.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=('post', 'delete'),
        permission_classes=(IsAuthenticated,),
    )
    def favorite(self, request, pk=None):
        return self._change_recipe_relation(request, FavoriteRecipe)

    @action(
        detail=True,
        methods=('post', 'delete'),
        permission_classes=(IsAuthenticated,),
    )
    def shopping_cart(self, request, pk=None):
        return self._change_recipe_relation(request, ShoppingCart)

    @action(
        detail=False,
        methods=('get',),
        permission_classes=(IsAuthenticated,),
    )
    def download_shopping_cart(self, request):
        ingredients = RecipeIngredient.objects.filter(
            recipe__shopping_cart__user=request.user,
        ).values(
            'ingredient__name',
            'ingredient__measurement_unit',
        ).annotate(
            total_amount=Sum('amount'),
        )
        lines = ['Список покупок:', '']
        for ingredient in ingredients:
            lines.append(
                f"{ingredient['ingredient__name']} — "
                f"{ingredient['total_amount']} "
                f"{ingredient['ingredient__measurement_unit']}",
            )
        text = '\n'.join(lines)
        response = HttpResponse(text, content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = (
            'attachment; filename="shopping_cart.txt"'
        )
        return response

    @action(
        detail=True,
        methods=('get',),
        permission_classes=(AllowAny,),
        url_path='get-link',
    )
    def get_link(self, request, pk=None):
        recipe = self.get_object()
        short_link = reverse(
            'recipe-short-link', args=[recipe.id], request=request,
        )
        return Response({'short-link': short_link}, status=status.HTTP_200_OK)

    def redirect_short_link(self, request, pk=None):
        return redirect(f'{settings.FRONTEND_URL}/recipes/{pk}/')
