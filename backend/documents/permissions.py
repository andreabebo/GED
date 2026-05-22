from rest_framework import permissions

class IsAuthenticatedOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated

class IsAdminOrSelf(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        # Lecture : admin ou l'utilisateur lui-même
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_superuser or obj == request.user
        # Écriture : admin ou l'utilisateur lui-même
        return request.user.is_superuser or obj == request.user

class IsAdminUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_superuser