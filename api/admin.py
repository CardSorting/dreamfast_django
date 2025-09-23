from django.contrib import admin

from .models import APIKey, APILog, GenerationHistory, SystemNotification, UserProfile


@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "user",
        "is_active",
        "requests_per_hour",
        "requests_per_day",
        "total_requests",
        "created_at",
    ]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "user__username", "key"]
    readonly_fields = [
        "key",
        "total_requests",
        "last_used_at",
        "created_at",
        "updated_at",
    ]
    fieldsets = (
        ("Key Info", {"fields": ("name", "user", "key", "is_active", "expires_at")}),
        (
            "Permissions",
            {
                "fields": (
                    "can_generate_images",
                    "can_manage_models",
                    "can_access_admin",
                )
            },
        ),
        ("Rate Limiting", {"fields": ("requests_per_hour", "requests_per_day")}),
        ("Usage", {"fields": ("total_requests", "last_used_at")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "subscription_tier",
        "total_generations",
        "max_concurrent_tasks",
        "created_at",
    ]
    list_filter = ["subscription_tier", "created_at"]
    search_fields = ["user__username", "user__email"]
    readonly_fields = [
        "total_generations",
        "total_images_generated",
        "total_processing_time",
        "created_at",
        "updated_at",
    ]


@admin.register(GenerationHistory)
class GenerationHistoryAdmin(admin.ModelAdmin):
    list_display = ["user", "task", "is_favorite", "rating", "is_public", "created_at"]
    list_filter = ["is_favorite", "is_public", "created_at"]
    search_fields = ["user__username", "task__task_id", "tags"]
    readonly_fields = ["share_token", "created_at"]


@admin.register(APILog)
class APILogAdmin(admin.ModelAdmin):
    list_display = [
        "method",
        "endpoint",
        "status_code",
        "response_time_ms",
        "user",
        "created_at",
    ]
    list_filter = ["method", "status_code", "created_at"]
    search_fields = ["endpoint", "user__username", "ip_address"]
    readonly_fields = ["created_at"]
    fieldsets = (
        (
            "Request",
            {
                "fields": (
                    "method",
                    "endpoint",
                    "request_data",
                    "ip_address",
                    "user_agent",
                )
            },
        ),
        ("Response", {"fields": ("status_code", "response_data", "response_time_ms")}),
        ("User Info", {"fields": ("user", "api_key")}),
        ("Error Info", {"fields": ("error_message", "error_traceback")}),
        ("Timestamp", {"fields": ("created_at",)}),
    )


@admin.register(SystemNotification)
class SystemNotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "notification_type", "is_active", "start_at", "end_at"]
    list_filter = ["notification_type", "is_active", "start_at"]
    search_fields = ["title", "message"]
    readonly_fields = ["created_at", "updated_at"]
