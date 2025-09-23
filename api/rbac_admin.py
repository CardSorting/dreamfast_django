"""
Django admin interface for RBAC models
"""

from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .rbac_models import (
    Permission,
    RBACAuditLog,
    Role,
    RolePermission,
    UserPermission,
    UserRole,
)


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ["name", "resource", "action", "description", "created_at"]
    list_filter = ["resource", "action", "created_at"]
    search_fields = ["name", "resource", "action", "description"]
    ordering = ["resource", "action"]
    readonly_fields = ["id", "created_at", "updated_at"]

    fieldsets = (
        (
            "Basic Information",
            {"fields": ("id", "name", "resource", "action", "description")},
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )


class RolePermissionInline(admin.TabularInline):
    model = RolePermission
    extra = 0
    autocomplete_fields = ["permission"]


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "description",
        "is_system",
        "user_count_display",
        "permission_count_display",
        "created_at",
    ]
    list_filter = ["is_system", "created_at"]
    search_fields = ["name", "description"]
    ordering = ["name"]
    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
        "user_count_display",
        "permission_count_display",
    ]
    inlines = [RolePermissionInline]

    fieldsets = (
        ("Basic Information", {"fields": ("id", "name", "description", "is_system")}),
        ("UI Settings", {"fields": ("color", "icon"), "classes": ("collapse",)}),
        (
            "Statistics",
            {
                "fields": ("user_count_display", "permission_count_display"),
                "classes": ("collapse",),
            },
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def user_count_display(self, obj):
        """Display user count with link to users"""
        count = obj.user_count
        if count > 0:
            url = (
                reverse("admin:api_userrole_changelist") + f"?role__id__exact={obj.id}"
            )
            return format_html('<a href="{}">{} users</a>', url, count)
        return f"{count} users"

    user_count_display.short_description = "Users"

    def permission_count_display(self, obj):
        """Display permission count with link to permissions"""
        count = obj.permission_count
        if count > 0:
            url = (
                reverse("admin:api_rolepermission_changelist")
                + f"?role__id__exact={obj.id}"
            )
            return format_html('<a href="{}">{} permissions</a>', url, count)
        return f"{count} permissions"

    permission_count_display.short_description = "Permissions"


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ["role", "permission", "created_at"]
    list_filter = ["role", "permission__resource", "created_at"]
    search_fields = ["role__name", "permission__name"]
    autocomplete_fields = ["role", "permission"]
    readonly_fields = ["id", "created_at"]

    fieldsets = (
        ("Assignment", {"fields": ("id", "role", "permission")}),
        ("Timestamps", {"fields": ("created_at",), "classes": ("collapse",)}),
    )


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "role",
        "assigned_by",
        "assigned_at",
        "expires_at",
        "is_active_display",
    ]
    list_filter = ["role", "assigned_at", "expires_at", "role__is_system"]
    search_fields = [
        "user__username",
        "user__email",
        "role__name",
        "assigned_by__username",
    ]
    autocomplete_fields = ["user", "role", "assigned_by"]
    readonly_fields = ["id", "assigned_at", "is_active_display"]

    fieldsets = (
        ("Assignment", {"fields": ("id", "user", "role", "assigned_by")}),
        ("Timing", {"fields": ("assigned_at", "expires_at")}),
        (
            "Details",
            {
                "fields": ("assignment_reason", "is_active_display"),
                "classes": ("collapse",),
            },
        ),
    )

    def is_active_display(self, obj):
        """Display if role assignment is active"""
        if obj.is_active:
            return format_html('<span style="color: green;">✓ Active</span>')
        else:
            return format_html('<span style="color: red;">✗ Expired</span>')

    is_active_display.short_description = "Status"


@admin.register(UserPermission)
class UserPermissionAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "permission",
        "granted_by",
        "granted_at",
        "expires_at",
        "is_active_display",
    ]
    list_filter = ["permission__resource", "granted_at", "expires_at"]
    search_fields = [
        "user__username",
        "user__email",
        "permission__name",
        "granted_by__username",
    ]
    autocomplete_fields = ["user", "permission", "granted_by"]
    readonly_fields = ["id", "granted_at", "is_active_display"]

    fieldsets = (
        ("Permission Grant", {"fields": ("id", "user", "permission", "granted_by")}),
        ("Timing", {"fields": ("granted_at", "expires_at")}),
        (
            "Details",
            {"fields": ("reason", "is_active_display"), "classes": ("collapse",)},
        ),
    )

    def is_active_display(self, obj):
        """Display if permission grant is active"""
        if obj.is_active:
            return format_html('<span style="color: green;">✓ Active</span>')
        else:
            return format_html('<span style="color: red;">✗ Expired</span>')

    is_active_display.short_description = "Status"


@admin.register(RBACAuditLog)
class RBACAuditLogAdmin(admin.ModelAdmin):
    list_display = [
        "action",
        "performed_by",
        "target_user",
        "target_role",
        "target_permission",
        "created_at",
    ]
    list_filter = ["action", "created_at", "performed_by"]
    search_fields = [
        "performed_by__username",
        "target_user__username",
        "target_role__name",
        "target_permission__name",
    ]
    readonly_fields = ["id", "created_at", "details_display"]
    date_hierarchy = "created_at"

    fieldsets = (
        ("Action Details", {"fields": ("id", "action", "performed_by", "created_at")}),
        ("Targets", {"fields": ("target_user", "target_role", "target_permission")}),
        (
            "Additional Information",
            {
                "fields": ("details_display", "ip_address", "user_agent"),
                "classes": ("collapse",),
            },
        ),
    )

    def details_display(self, obj):
        """Display details in a readable format"""
        if obj.details:
            html = "<ul>"
            for key, value in obj.details.items():
                html += f"<li><strong>{key}:</strong> {value}</li>"
            html += "</ul>"
            return mark_safe(html)
        return "-"

    details_display.short_description = "Details"

    def has_add_permission(self, request):
        """Disable adding audit logs manually"""
        return False

    def has_change_permission(self, request, obj=None):
        """Disable editing audit logs"""
        return False

    def has_delete_permission(self, request, obj=None):
        """Disable deleting audit logs"""
        return False


# Customize admin site headers
admin.site.site_header = "DreamFast Django RBAC Administration"
admin.site.site_title = "DreamFast RBAC Admin"
admin.site.index_title = "RBAC Management"
