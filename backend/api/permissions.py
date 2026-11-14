from rest_framework.permissions import SAFE_METHODS, BasePermission


class UserReadOrCurrentUser(BasePermission):
    def has_permission(self, request, view):
        if view.action == 'me':
            return request.user.is_authenticated

        return (
            request.method in SAFE_METHODS
            or request.user.is_authenticated
        )

    def has_object_permission(self, request, view, obj):
        return (
            request.method in SAFE_METHODS
            or obj == request.user
            or request.user.is_staff
        )


class IsAuthorOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        return (
            request.method in SAFE_METHODS
            or obj.author_id == request.user.id
        )
