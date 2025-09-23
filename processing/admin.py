from django.contrib import admin

from .models import (
    ProcessingConfiguration,
    ProcessingQueue,
    ProcessingStats,
    ProcessingTask,
)


@admin.register(ProcessingTask)
class ProcessingTaskAdmin(admin.ModelAdmin):
    list_display = ["task_id", "user", "status", "progress_percentage", "created_at"]
    list_filter = ["status", "priority", "created_at"]
    search_fields = ["task_id", "user__username", "prompt"]
    readonly_fields = ["task_id", "created_at", "started_at", "completed_at"]
    fieldsets = (
        (
            "Task Info",
            {
                "fields": (
                    "task_id",
                    "user",
                    "status",
                    "priority",
                    "progress_percentage",
                )
            },
        ),
        (
            "Parameters",
            {
                "fields": (
                    "prompt",
                    "negative_prompt",
                    "width",
                    "height",
                    "num_inference_steps",
                    "guidance_scale",
                    "seed",
                    "scheduler",
                )
            },
        ),
        ("Model Config", {"fields": ("model", "model_config", "lora_scale")}),
        (
            "Waifu2x",
            {
                "fields": (
                    "enable_waifu2x",
                    "waifu2x_method",
                    "waifu2x_scale",
                    "waifu2x_noise_level",
                    "waifu2x_style",
                    "waifu2x_tta",
                )
            },
        ),
        (
            "Results",
            {"fields": ("output_image_path", "output_image_url", "waifu2x_metadata")},
        ),
        (
            "Performance",
            {
                "fields": (
                    "model_loading_time",
                    "inference_time",
                    "waifu2x_time",
                    "total_time",
                    "memory_usage_mb",
                    "peak_memory_mb",
                )
            },
        ),
        ("Error Info", {"fields": ("error_message", "error_traceback")}),
        ("Timestamps", {"fields": ("created_at", "started_at", "completed_at")}),
    )


@admin.register(ProcessingQueue)
class ProcessingQueueAdmin(admin.ModelAdmin):
    list_display = [
        "task",
        "priority",
        "queue_position",
        "estimated_wait_time",
        "created_at",
    ]
    list_filter = ["priority", "created_at"]
    search_fields = ["task__task_id"]


@admin.register(ProcessingStats)
class ProcessingStatsAdmin(admin.ModelAdmin):
    list_display = [
        "date",
        "total_tasks",
        "completed_tasks",
        "failed_tasks",
        "avg_processing_time",
    ]
    list_filter = ["date"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(ProcessingConfiguration)
class ProcessingConfigurationAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "is_active",
        "max_concurrent_tasks",
        "default_device",
        "created_at",
    ]
    list_filter = ["is_active", "default_device"]
    readonly_fields = ["created_at", "updated_at"]
