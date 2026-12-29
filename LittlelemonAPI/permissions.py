from rest_framework import permissions


def _is_manager_or_super(user):
    return bool(
        user and user.is_authenticated and
        (user.is_superuser or user.groups.filter(name='Manager').exists())
    )


class IsManager(permissions.BasePermission):
    """Full access only to superusers or the Manager group."""
    def has_permission(self, request, view):
        return _is_manager_or_super(request.user)


def user_is_manager(user):
    return bool(
        user and user.is_authenticated and (
            user.is_superuser or user.is_staff
            or user.groups.filter(name='Manager').exists()
        )
    )


class IsManagerOrReadOnly(permissions.BasePermission):
    """Anyone can read; only managers and admins can write."""

    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS or user_is_manager(request.user)

def user_is_delivery_crew(user):
    return bool(
        user and user.is_authenticated
        and user.groups.filter(name='Delivery crew').exists()
    )


class CanUpdateOrder(permissions.BasePermission):
    """
    Read:  managers and admins can open any order, delivery crew the orders
           assigned to them, everyone else only their own.
    Write: managers and admins can update any order. Delivery crew can update
           only orders assigned to them, and cannot change the assignment.
    """
    message = "You don't have permission to access or change this order."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return user_is_manager(user) or user_is_delivery_crew(user)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user_is_manager(user):
            return True
        if user_is_delivery_crew(user):
            if obj.delivery_crew_id != user.id:
                return False
            return (request.method in permissions.SAFE_METHODS
                    or 'delivery_crew' not in request.data)
        return request.method in permissions.SAFE_METHODS and obj.user_id == user.id


class DeliveryCrewPermission(permissions.BasePermission):
    """
    Any authenticated user can list delivery crew.
    Only Manager/superuser can add or remove delivery crew members.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return _is_manager_or_super(user)