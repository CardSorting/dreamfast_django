"""
Admin API URL configuration
"""

from django.urls import path

from api.admin_views import (
    admin_activity,
    admin_create_user,
    admin_delete_user,
    admin_permissions,
    admin_roles,
    admin_stats,
    admin_update_user,
    admin_users,
    check_admin_access,
)

urlpatterns = [
    # Admin access check
    path('check-access/', check_admin_access, name='admin_check_access'),
    
    # Admin dashboard
    path('stats/', admin_stats, name='admin_stats'),
    path('activity/', admin_activity, name='admin_activity'),
    
    # User management
    path('users/', admin_users, name='admin_users'),
    path('users/create/', admin_create_user, name='admin_create_user'),
    path('users/<int:user_id>/', admin_update_user, name='admin_update_user'),
    path('users/<int:user_id>/delete/', admin_delete_user, name='admin_delete_user'),
    
    # Role management
    path('roles/', admin_roles, name='admin_roles'),
    
    # Permission management
    path('permissions/', admin_permissions, name='admin_permissions'),
]
