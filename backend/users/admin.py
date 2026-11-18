from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group

from recipes.admin_mixins import RecipeCountMixin

from .models import Subscription, User


AVATAR_FIELDSET = ('Аватар', {'fields': ('avatar',)})

admin.site.unregister(Group)


@admin.register(User)
class FoodgramUserAdmin(RecipeCountMixin, UserAdmin):
    list_display = (
        'email', 'username', 'first_name',
        'last_name', 'is_staff', 'is_active', 'recipes_count',
    )
    search_fields = ('email', 'username',)
    fieldsets = UserAdmin.fieldsets + (AVATAR_FIELDSET,)
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            'Персональные данные',
            {'fields': ('email', 'first_name', 'last_name')},
        ),
        AVATAR_FIELDSET,
    )


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'author')
    search_fields = (
        'user__username', 'user__email', 'author__username', 'author__email',
    )
    list_filter = ('user', 'author')
    list_select_related = ('user', 'author')
