from django.contrib import admin

from .models import AIModel, LoRAAdapter, ModelArchitecture, ModelConfiguration


@admin.register(ModelArchitecture)
class ModelArchitectureAdmin(admin.ModelAdmin):
    list_display = ["name", "display_name", "created_at"]
    search_fields = ["name", "display_name"]


@admin.register(AIModel)
class AIModelAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "architecture",
        "file_size_gb",
        "is_fallback",
        "is_active",
        "created_at",
    ]
    list_filter = ["architecture", "is_active", "is_fallback"]
    search_fields = ["name"]
    readonly_fields = ["file_size_gb", "created_at", "updated_at"]


@admin.register(LoRAAdapter)
class LoRAAdapterAdmin(admin.ModelAdmin):
    list_display = ["name", "adapter_name", "architecture", "is_active", "created_at"]
    list_filter = ["architecture", "is_active"]
    search_fields = ["name", "adapter_name"]


@admin.register(ModelConfiguration)
class ModelConfigurationAdmin(admin.ModelAdmin):
    list_display = ["name", "model", "is_default", "is_active", "created_at"]
    list_filter = ["is_default", "is_active", "model__architecture"]
    search_fields = ["name"]
    readonly_fields = ["created_at", "updated_at"]
