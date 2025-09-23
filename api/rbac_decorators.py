"""
RBAC decorators and middleware for Django views
"""

from functools import wraps
import logging

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from .rbac_models import Permissions
from .rbac_utils import RBACService

logger = logging.getLogger(__name__)


def rbac_required(permission_name):
    """
    Decorator to require specific RBAC permission for function-based views
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({"error": "Authentication required"}, status=401)

            if not RBACService.has_permission(request.user.id, permission_name):
                logger.warning(
                    f"User {request.user.id} denied access to {view_func.__name__} -"
                    f" missing permission: {permission_name}"
                )
                return JsonResponse({"error": "Insufficient permissions"}, status=403)

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def rbac_required_any(*permission_names):
    """
    Decorator to require any of the specified RBAC permissions
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({"error": "Authentication required"}, status=401)

            if not RBACService.has_any_permission(
                request.user.id, list(permission_names)
            ):
                logger.warning(
                    f"User {request.user.id} denied access to {view_func.__name__} -"
                    f" missing any of permissions: {permission_names}"
                )
                return JsonResponse({"error": "Insufficient permissions"}, status=403)

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def rbac_required_all(*permission_names):
    """
    Decorator to require all of the specified RBAC permissions
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({"error": "Authentication required"}, status=401)

            if not RBACService.has_all_permissions(
                request.user.id, list(permission_names)
            ):
                logger.warning(
                    f"User {request.user.id} denied access to {view_func.__name__} -"
                    f" missing all permissions: {permission_names}"
                )
                return JsonResponse({"error": "Insufficient permissions"}, status=403)

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def admin_required(view_func):
    """
    Decorator to require admin access
    """

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required"}, status=401)

        if not RBACService.is_admin(request.user.id):
            logger.warning(
                f"User {request.user.id} denied admin access to {view_func.__name__}"
            )
            return JsonResponse({"error": "Admin access required"}, status=403)

        return view_func(request, *args, **kwargs)

    return wrapper


def super_admin_required(view_func):
    """
    Decorator to require super admin access
    """

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required"}, status=401)

        if not RBACService.is_super_admin(request.user.id):
            logger.warning(
                f"User {request.user.id} denied super admin access to"
                f" {view_func.__name__}"
            )
            return JsonResponse({"error": "Super admin access required"}, status=403)

        return view_func(request, *args, **kwargs)

    return wrapper


def role_required(role_name):
    """
    Decorator to require specific role
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({"error": "Authentication required"}, status=401)

            if not RBACService.has_role(request.user.id, role_name):
                logger.warning(
                    f"User {request.user.id} denied access to {view_func.__name__} -"
                    f" missing role: {role_name}"
                )
                return JsonResponse({"error": f"Role {role_name} required"}, status=403)

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


# Class-based view decorators
class RBACRequiredMixin:
    """
    Mixin for class-based views to require RBAC permissions
    """

    required_permission = None
    required_permissions = []
    require_all_permissions = False
    required_role = None
    require_admin = False
    require_super_admin = False

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required"}, status=401)

        # Check single permission
        if self.required_permission:
            if not RBACService.has_permission(
                request.user.id, self.required_permission
            ):
                logger.warning(
                    f"User {request.user.id} denied access to"
                    f" {self.__class__.__name__} - missing permission:"
                    f" {self.required_permission}"
                )
                return JsonResponse({"error": "Insufficient permissions"}, status=403)

        # Check multiple permissions
        if self.required_permissions:
            if self.require_all_permissions:
                if not RBACService.has_all_permissions(
                    request.user.id, self.required_permissions
                ):
                    logger.warning(
                        f"User {request.user.id} denied access to"
                        f" {self.__class__.__name__} - missing all permissions:"
                        f" {self.required_permissions}"
                    )
                    return JsonResponse(
                        {"error": "Insufficient permissions"}, status=403
                    )
            else:
                if not RBACService.has_any_permission(
                    request.user.id, self.required_permissions
                ):
                    logger.warning(
                        f"User {request.user.id} denied access to"
                        f" {self.__class__.__name__} - missing any of permissions:"
                        f" {self.required_permissions}"
                    )
                    return JsonResponse(
                        {"error": "Insufficient permissions"}, status=403
                    )

        # Check role
        if self.required_role:
            if not RBACService.has_role(request.user.id, self.required_role):
                logger.warning(
                    f"User {request.user.id} denied access to"
                    f" {self.__class__.__name__} - missing role: {self.required_role}"
                )
                return JsonResponse(
                    {"error": f"Role {self.required_role} required"}, status=403
                )

        # Check admin access
        if self.require_admin:
            if not RBACService.is_admin(request.user.id):
                logger.warning(
                    f"User {request.user.id} denied admin access to"
                    f" {self.__class__.__name__}"
                )
                return JsonResponse({"error": "Admin access required"}, status=403)

        # Check super admin access
        if self.require_super_admin:
            if not RBACService.is_super_admin(request.user.id):
                logger.warning(
                    f"User {request.user.id} denied super admin access to"
                    f" {self.__class__.__name__}"
                )
                return JsonResponse(
                    {"error": "Super admin access required"}, status=403
                )

        return super().dispatch(request, *args, **kwargs)


# Convenience decorators for common permissions
def users_manage_required(view_func):
    """Require users:manage permission"""
    return rbac_required(Permissions.USERS_MANAGE)(view_func)


def roles_manage_required(view_func):
    """Require roles:manage permission"""
    return rbac_required(Permissions.ROLES_MANAGE)(view_func)


def models_manage_required(view_func):
    """Require models:manage permission"""
    return rbac_required(Permissions.MODELS_MANAGE)(view_func)


def system_manage_required(view_func):
    """Require system:manage permission"""
    return rbac_required(Permissions.SYSTEM_MANAGE)(view_func)


def content_moderate_required(view_func):
    """Require content:moderate permission"""
    return rbac_required(Permissions.CONTENT_MODERATE)(view_func)


# Template context processor for RBAC
def rbac_context(request):
    """
    Add RBAC information to template context
    """
    if request.user.is_authenticated:
        return {
            "user_permissions": RBACService.get_user_permissions(request.user.id),
            "user_roles": RBACService.get_user_roles(request.user.id),
            "is_admin": RBACService.is_admin(request.user.id),
            "is_super_admin": RBACService.is_super_admin(request.user.id),
        }
    return {
        "user_permissions": [],
        "user_roles": [],
        "is_admin": False,
        "is_super_admin": False,
    }
