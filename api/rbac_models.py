"""
Django RBAC models for role-based access control
Migrated from Next.js frontend implementation
"""

import uuid

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Permission(models.Model):
    """System permissions for RBAC"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    resource = models.CharField(
        max_length=50
    )  # e.g., 'users', 'roles', 'models', 'system'
    action = models.CharField(
        max_length=50
    )  # e.g., 'create', 'read', 'update', 'delete', 'manage'
    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["resource", "action"]
        unique_together = ["resource", "action"]

    def __str__(self):
        return f"{self.resource}:{self.action}"

    @property
    def display_name(self):
        """Human-readable permission name"""
        return f"{self.action.title()} {self.resource.title()}"


class Role(models.Model):
    """User roles for RBAC"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    is_system = models.BooleanField(default=False)  # System roles cannot be deleted

    # Role metadata
    color = models.CharField(max_length=7, default="#3B82F6")  # Hex color for UI
    icon = models.CharField(max_length=50, default="shield")  # Icon name for UI

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def user_count(self):
        """Get number of users with this role"""
        return self.user_roles.count()

    @property
    def permission_count(self):
        """Get number of permissions for this role"""
        return self.role_permissions.count()


class RolePermission(models.Model):
    """Many-to-many relationship between roles and permissions"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(
        Role, on_delete=models.CASCADE, related_name="role_permissions"
    )
    permission = models.ForeignKey(
        Permission, on_delete=models.CASCADE, related_name="role_permissions"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["role", "permission"]
        ordering = ["role__name", "permission__resource", "permission__action"]

    def __str__(self):
        return f"{self.role.name} - {self.permission.name}"


class UserRole(models.Model):
    """Many-to-many relationship between users and roles"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_roles")
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_roles",
    )

    # Role assignment metadata
    assigned_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    # Assignment reason/notes
    assignment_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["user", "role"]
        ordering = ["-assigned_at"]

    def __str__(self):
        return f"{self.user.username} - {self.role.name}"

    @property
    def is_expired(self):
        """Check if role assignment has expired"""
        if not self.expires_at:
            return False
        from django.utils import timezone

        return timezone.now() > self.expires_at

    @property
    def is_active(self):
        """Check if role assignment is active"""
        return not self.is_expired


class UserPermission(models.Model):
    """Direct user permissions (bypassing roles)"""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="rbac_user_permissions"
    )
    permission = models.ForeignKey(
        Permission, on_delete=models.CASCADE, related_name="rbac_user_permissions"
    )
    granted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rbac_granted_permissions",
    )

    # Permission metadata
    granted_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    reason = models.TextField(blank=True)

    class Meta:
        unique_together = ["user", "permission"]
        ordering = ["-granted_at"]

    def __str__(self):
        return f"{self.user.username} - {self.permission.name}"

    @property
    def is_expired(self):
        """Check if permission has expired"""
        if not self.expires_at:
            return False
        from django.utils import timezone

        return timezone.now() > self.expires_at

    @property
    def is_active(self):
        """Check if permission is active"""
        return not self.is_expired


class RBACAuditLog(models.Model):
    """Audit log for RBAC operations"""

    ACTION_CHOICES = [
        ("role_assigned", "Role Assigned"),
        ("role_removed", "Role Removed"),
        ("permission_granted", "Permission Granted"),
        ("permission_revoked", "Permission Revoked"),
        ("role_created", "Role Created"),
        ("role_updated", "Role Updated"),
        ("role_deleted", "Role Deleted"),
        ("permission_created", "Permission Created"),
        ("permission_updated", "Permission Updated"),
        ("permission_deleted", "Permission Deleted"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Action details
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    performed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="rbac_actions"
    )

    # Target details
    target_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="rbac_audit_logs",
    )
    target_role = models.ForeignKey(
        Role, on_delete=models.CASCADE, null=True, blank=True
    )
    target_permission = models.ForeignKey(
        Permission, on_delete=models.CASCADE, null=True, blank=True
    )

    # Additional data
    details = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["performed_by", "created_at"]),
            models.Index(fields=["target_user", "created_at"]),
            models.Index(fields=["action", "created_at"]),
        ]

    def __str__(self):
        return f"{self.action} by {self.performed_by} at {self.created_at}"


# Permission constants (matching frontend)
class Permissions:
    """Permission constants matching the frontend implementation"""

    # User management
    USERS_CREATE = "users:create"
    USERS_READ = "users:read"
    USERS_UPDATE = "users:update"
    USERS_DELETE = "users:delete"
    USERS_MANAGE = "users:manage"

    # Role management
    ROLES_CREATE = "roles:create"
    ROLES_READ = "roles:read"
    ROLES_UPDATE = "roles:update"
    ROLES_DELETE = "roles:delete"
    ROLES_MANAGE = "roles:manage"

    # AI Models management
    MODELS_CREATE = "models:create"
    MODELS_READ = "models:read"
    MODELS_UPDATE = "models:update"
    MODELS_DELETE = "models:delete"
    MODELS_MANAGE = "models:manage"
    MODELS_MODERATE = "models:moderate"

    # Categories management
    CATEGORIES_CREATE = "categories:create"
    CATEGORIES_READ = "categories:read"
    CATEGORIES_UPDATE = "categories:update"
    CATEGORIES_DELETE = "categories:delete"
    CATEGORIES_MANAGE = "categories:manage"

    # System administration
    SYSTEM_READ = "system:read"
    SYSTEM_MANAGE = "system:manage"
    SYSTEM_ANALYTICS = "system:analytics"
    SYSTEM_LOGS = "system:logs"

    # Content moderation
    CONTENT_MODERATE = "content:moderate"
    CONTENT_REVIEW = "content:review"
    CONTENT_APPROVE = "content:approve"
    CONTENT_REJECT = "content:reject"

    # Admin panel access
    ADMIN_ACCESS = "admin:access"
    ADMIN_DASHBOARD = "admin:dashboard"

    @classmethod
    def get_all_permissions(cls):
        """Get all permission constants"""
        return [
            cls.USERS_CREATE,
            cls.USERS_READ,
            cls.USERS_UPDATE,
            cls.USERS_DELETE,
            cls.USERS_MANAGE,
            cls.ROLES_CREATE,
            cls.ROLES_READ,
            cls.ROLES_UPDATE,
            cls.ROLES_DELETE,
            cls.ROLES_MANAGE,
            cls.MODELS_CREATE,
            cls.MODELS_READ,
            cls.MODELS_UPDATE,
            cls.MODELS_DELETE,
            cls.MODELS_MANAGE,
            cls.MODELS_MODERATE,
            cls.CATEGORIES_CREATE,
            cls.CATEGORIES_READ,
            cls.CATEGORIES_UPDATE,
            cls.CATEGORIES_DELETE,
            cls.CATEGORIES_MANAGE,
            cls.SYSTEM_READ,
            cls.SYSTEM_MANAGE,
            cls.SYSTEM_ANALYTICS,
            cls.SYSTEM_LOGS,
            cls.CONTENT_MODERATE,
            cls.CONTENT_REVIEW,
            cls.CONTENT_APPROVE,
            cls.CONTENT_REJECT,
            cls.ADMIN_ACCESS,
            cls.ADMIN_DASHBOARD,
        ]


# Default roles (matching frontend)
class DefaultRoles:
    """Default role constants matching the frontend implementation"""

    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    MODERATOR = "moderator"
    USER = "user"

    @classmethod
    def get_all_roles(cls):
        """Get all default role constants"""
        return [cls.SUPER_ADMIN, cls.ADMIN, cls.MODERATOR, cls.USER]


# Role permissions mapping (matching frontend)
ROLE_PERMISSIONS = {
    DefaultRoles.SUPER_ADMIN: [
        # Full system access
        Permissions.ADMIN_ACCESS,
        Permissions.ADMIN_DASHBOARD,
        Permissions.SYSTEM_MANAGE,
        Permissions.SYSTEM_READ,
        Permissions.SYSTEM_ANALYTICS,
        Permissions.SYSTEM_LOGS,
        # Full user management
        Permissions.USERS_MANAGE,
        Permissions.USERS_CREATE,
        Permissions.USERS_READ,
        Permissions.USERS_UPDATE,
        Permissions.USERS_DELETE,
        # Full role management
        Permissions.ROLES_MANAGE,
        Permissions.ROLES_CREATE,
        Permissions.ROLES_READ,
        Permissions.ROLES_UPDATE,
        Permissions.ROLES_DELETE,
        # Full content management
        Permissions.MODELS_MANAGE,
        Permissions.MODELS_CREATE,
        Permissions.MODELS_READ,
        Permissions.MODELS_UPDATE,
        Permissions.MODELS_DELETE,
        Permissions.MODELS_MODERATE,
        Permissions.CATEGORIES_MANAGE,
        Permissions.CATEGORIES_CREATE,
        Permissions.CATEGORIES_READ,
        Permissions.CATEGORIES_UPDATE,
        Permissions.CATEGORIES_DELETE,
        # Full content moderation
        Permissions.CONTENT_MODERATE,
        Permissions.CONTENT_REVIEW,
        Permissions.CONTENT_APPROVE,
        Permissions.CONTENT_REJECT,
    ],
    DefaultRoles.ADMIN: [
        # Admin panel access
        Permissions.ADMIN_ACCESS,
        Permissions.ADMIN_DASHBOARD,
        Permissions.SYSTEM_READ,
        Permissions.SYSTEM_ANALYTICS,
        # User management (limited)
        Permissions.USERS_READ,
        Permissions.USERS_UPDATE,
        # Role reading only
        Permissions.ROLES_READ,
        # Content management
        Permissions.MODELS_MANAGE,
        Permissions.MODELS_CREATE,
        Permissions.MODELS_READ,
        Permissions.MODELS_UPDATE,
        Permissions.MODELS_DELETE,
        Permissions.MODELS_MODERATE,
        Permissions.CATEGORIES_MANAGE,
        Permissions.CATEGORIES_CREATE,
        Permissions.CATEGORIES_READ,
        Permissions.CATEGORIES_UPDATE,
        Permissions.CATEGORIES_DELETE,
        # Content moderation
        Permissions.CONTENT_MODERATE,
        Permissions.CONTENT_REVIEW,
        Permissions.CONTENT_APPROVE,
        Permissions.CONTENT_REJECT,
    ],
    DefaultRoles.MODERATOR: [
        # Limited admin access
        Permissions.ADMIN_ACCESS,
        Permissions.ADMIN_DASHBOARD,
        # Read-only user access
        Permissions.USERS_READ,
        # Content moderation
        Permissions.MODELS_READ,
        Permissions.MODELS_MODERATE,
        Permissions.CATEGORIES_READ,
        Permissions.CONTENT_MODERATE,
        Permissions.CONTENT_REVIEW,
        Permissions.CONTENT_APPROVE,
        Permissions.CONTENT_REJECT,
    ],
    DefaultRoles.USER: [
        # Basic user permissions (no admin access)
    ],
}
