"""
URL patterns for RBAC API endpoints
"""

from django.urls import path

from . import rbac_views

urlpatterns = [
    # System setup and admin access
    path(
        "auth/check-admin-access/",
        rbac_views.check_admin_access,
        name="check_admin_access",
    ),
    path(
        "admin/setup/check/", rbac_views.check_system_setup, name="check_system_setup"
    ),
    path(
        "admin/setup/create-super-admin/",
        rbac_views.create_super_admin,
        name="create_super_admin",
    ),
    # Roles management
    path("admin/roles/", rbac_views.get_roles, name="get_roles"),
    path("admin/roles/", rbac_views.create_role, name="create_role"),
    path("admin/roles/<uuid:role_id>/", rbac_views.update_role, name="update_role"),
    path("admin/roles/<uuid:role_id>/", rbac_views.delete_role, name="delete_role"),
    # Users management
    path("admin/users/", rbac_views.get_users, name="get_users"),
    path(
        "admin/users/<uuid:user_id>/roles/",
        rbac_views.update_user_roles,
        name="update_user_roles",
    ),
    path(
        "admin/users/<uuid:user_id>/permissions/",
        rbac_views.get_user_permissions,
        name="get_user_permissions",
    ),
    # Audit logs
    path("admin/audit-logs/", rbac_views.get_audit_logs, name="get_audit_logs"),
]
