"""
API serializers for DreamFast Django
"""

from rest_framework import serializers

from django.contrib.auth.models import User

from api.models import APIKey, GenerationHistory, UserProfile
from models.models import (
    AIModel,
    Category,
    LoRAAdapter,
    ModelArchitecture,
    ModelConfiguration,
    Review,
)
from processing.models import ProcessingTask


class ModelArchitectureSerializer(serializers.ModelSerializer):
    """Serializer for model architectures"""

    class Meta:
        model = ModelArchitecture
        fields = ["id", "name", "display_name", "description", "created_at"]


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for categories"""

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "icon",
            "app_count",
            "featured_apps",
            "created_at",
            "updated_at",
        ]


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer for reviews"""

    class Meta:
        model = Review
        fields = [
            "id",
            "model",
            "user_name",
            "user_avatar",
            "rating",
            "title",
            "content",
            "date",
            "helpful",
            "created_at",
            "updated_at",
        ]


class AIModelSerializer(serializers.ModelSerializer):
    """Serializer for AI models"""

    architecture = ModelArchitectureSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    architecture_name = serializers.CharField(
        source="architecture.name", read_only=True
    )
    recommended_resolutions_display = serializers.SerializerMethodField()
    cfg_range = serializers.SerializerMethodField()
    steps_range = serializers.SerializerMethodField()

    class Meta:
        model = AIModel
        fields = [
            # Frontend-compatible fields
            "id",
            "name",
            "slug",
            "creator",
            "category",
            "model_type",
            "base_model",
            "description",
            "long_description",
            "version",
            "images",
            "tags",
            "trained_words",
            "rating",
            "rating_count",
            "favorite_count",
            "comment_count",
            "nsfw",
            "is_featured",
            "is_editor_choice",
            "is_trending",
            "is_new_release",
            "release_date",
            "last_updated",
            # Backend-specific fields
            "architecture",
            "architecture_name",
            "file_path",
            "file_size_gb",
            "is_fallback",
            "is_active",
            "recommended_resolutions",
            "recommended_resolutions_display",
            "recommended_cfg",
            "cfg_range",
            "recommended_steps",
            "steps_range",
            "recommended_samplers",
            "prediction_type",
            "default_prompts",
            "loading_time_seconds",
            "memory_usage_mb",
            "created_at",
            "updated_at",
        ]

    def get_recommended_resolutions_display(self, obj):
        """Get formatted resolution list for display"""
        return [
            f"{r['width']}x{r['height']} ({r['label']})"
            for r in obj.recommended_resolutions
        ]

    def get_cfg_range(self, obj):
        """Get CFG scale range"""
        cfg = obj.recommended_cfg
        return (
            f"{cfg.get('min', 0)}-{cfg.get('max', 0)} (default:"
            f" {cfg.get('default', 0)})"
        )

    def get_steps_range(self, obj):
        """Get inference steps range"""
        steps = obj.recommended_steps
        return (
            f"{steps.get('min', 0)}-{steps.get('max', 0)} (default:"
            f" {steps.get('default', 0)})"
        )


class LoRAAdapterSerializer(serializers.ModelSerializer):
    """Serializer for LoRA adapters"""

    architecture = ModelArchitectureSerializer(read_only=True)

    class Meta:
        model = LoRAAdapter
        fields = [
            "id",
            "name",
            "file_path",
            "adapter_name",
            "architecture",
            "lora_scale_min",
            "lora_scale_max",
            "lora_scale_default",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]


class ModelConfigurationSerializer(serializers.ModelSerializer):
    """Serializer for model configurations"""

    model = AIModelSerializer(read_only=True)
    lora_adapter = LoRAAdapterSerializer(read_only=True)

    class Meta:
        model = ModelConfiguration
        fields = [
            "id",
            "name",
            "description",
            "model",
            "lora_adapter",
            "lora_scale",
            "default_width",
            "default_height",
            "default_steps",
            "default_cfg_scale",
            "default_scheduler",
            "enable_waifu2x",
            "waifu2x_method",
            "waifu2x_scale",
            "waifu2x_noise_level",
            "waifu2x_style",
            "is_active",
            "is_default",
            "created_at",
            "updated_at",
        ]


class ProcessingTaskSerializer(serializers.ModelSerializer):
    """Serializer for processing tasks"""

    model = AIModelSerializer(read_only=True)
    model_id = serializers.IntegerField(write_only=True, required=False)
    model_config = ModelConfigurationSerializer(read_only=True)
    model_config_id = serializers.IntegerField(write_only=True, required=False)

    # Computed fields
    is_completed = serializers.ReadOnlyField()
    is_failed = serializers.ReadOnlyField()
    is_processing = serializers.ReadOnlyField()
    duration = serializers.ReadOnlyField()

    class Meta:
        model = ProcessingTask
        fields = [
            "id",
            "task_id",
            "user",
            "status",
            "priority",
            "progress_percentage",
            "prompt",
            "negative_prompt",
            "width",
            "height",
            "num_inference_steps",
            "guidance_scale",
            "seed",
            "scheduler",
            "model",
            "model_id",
            "model_config",
            "model_config_id",
            "lora_scale",
            "enable_waifu2x",
            "waifu2x_method",
            "waifu2x_scale",
            "waifu2x_noise_level",
            "waifu2x_style",
            "waifu2x_tta",
            "output_image_path",
            "output_image_url",
            "model_loading_time",
            "inference_time",
            "waifu2x_time",
            "total_time",
            "memory_usage_mb",
            "peak_memory_mb",
            "error_message",
            "error_traceback",
            "waifu2x_metadata",
            "created_at",
            "started_at",
            "completed_at",
            "is_completed",
            "is_failed",
            "is_processing",
            "duration",
        ]
        read_only_fields = [
            "id",
            "task_id",
            "user",
            "status",
            "progress_percentage",
            "output_image_path",
            "output_image_url",
            "model_loading_time",
            "inference_time",
            "waifu2x_time",
            "total_time",
            "memory_usage_mb",
            "peak_memory_mb",
            "error_message",
            "error_traceback",
            "waifu2x_metadata",
            "created_at",
            "started_at",
            "completed_at",
        ]

    def validate_model_id(self, value):
        """Validate model ID"""
        try:
            model = AIModel.objects.get(id=value, is_active=True)
            return value
        except AIModel.DoesNotExist:
            raise serializers.ValidationError("Invalid model ID")

    def validate_model_config_id(self, value):
        """Validate model configuration ID"""
        if value is None:
            return value
        try:
            config = ModelConfiguration.objects.get(id=value, is_active=True)
            return value
        except ModelConfiguration.DoesNotExist:
            raise serializers.ValidationError("Invalid model configuration ID")


class APIKeySerializer(serializers.ModelSerializer):
    """Serializer for API keys"""

    key = serializers.CharField(read_only=True)
    total_requests = serializers.IntegerField(read_only=True)
    last_used_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = APIKey
        fields = [
            "id",
            "name",
            "key",
            "can_generate_images",
            "can_manage_models",
            "can_access_admin",
            "requests_per_hour",
            "requests_per_day",
            "total_requests",
            "last_used_at",
            "is_active",
            "expires_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "key",
            "total_requests",
            "last_used_at",
            "created_at",
            "updated_at",
        ]


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profiles"""

    user = serializers.StringRelatedField(read_only=True)
    default_model = AIModelSerializer(read_only=True)
    default_model_id = serializers.IntegerField(write_only=True, required=False)
    default_configuration = ModelConfigurationSerializer(read_only=True)
    default_configuration_id = serializers.IntegerField(write_only=True, required=False)

    # Computed fields
    is_premium_user = serializers.ReadOnlyField()
    remaining_daily_generations = serializers.ReadOnlyField()

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "user",
            "default_model",
            "default_model_id",
            "default_configuration",
            "default_configuration_id",
            "default_width",
            "default_height",
            "default_steps",
            "default_cfg_scale",
            "default_scheduler",
            "enable_waifu2x_by_default",
            "default_waifu2x_method",
            "default_waifu2x_scale",
            "total_generations",
            "total_images_generated",
            "total_processing_time",
            "max_concurrent_tasks",
            "daily_generation_limit",
            "monthly_generation_limit",
            "subscription_tier",
            "subscription_expires_at",
            "is_premium_user",
            "remaining_daily_generations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "total_generations",
            "total_images_generated",
            "total_processing_time",
            "created_at",
            "updated_at",
        ]

    def validate_default_model_id(self, value):
        """Validate default model ID"""
        if value is None:
            return value
        try:
            model = AIModel.objects.get(id=value, is_active=True)
            return value
        except AIModel.DoesNotExist:
            raise serializers.ValidationError("Invalid model ID")

    def validate_default_configuration_id(self, value):
        """Validate default configuration ID"""
        if value is None:
            return value
        try:
            config = ModelConfiguration.objects.get(id=value, is_active=True)
            return value
        except ModelConfiguration.DoesNotExist:
            raise serializers.ValidationError("Invalid model configuration ID")


class GenerationHistorySerializer(serializers.ModelSerializer):
    """Serializer for generation history"""

    task = ProcessingTaskSerializer(read_only=True)

    class Meta:
        model = GenerationHistory
        fields = [
            "id",
            "user",
            "task",
            "is_favorite",
            "rating",
            "tags",
            "notes",
            "is_public",
            "share_token",
            "created_at",
        ]
        read_only_fields = ["id", "user", "task", "share_token", "created_at"]


class UserSerializer(serializers.ModelSerializer):
    """Serializer for users"""

    profile = UserProfileSerializer(source="userprofile", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "date_joined",
            "last_login",
            "profile",
        ]
        read_only_fields = ["id", "date_joined", "last_login"]
