"""
Django models for image processing and generation tasks
"""

import json

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class ProcessingTask(models.Model):
    """Image generation and processing tasks"""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("cancelled", "Cancelled"),
    ]

    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("normal", "Normal"),
        ("high", "High"),
        ("urgent", "Urgent"),
    ]

    # Task identification
    task_id = models.CharField(max_length=100, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)

    # Task status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    priority = models.CharField(
        max_length=20, choices=PRIORITY_CHOICES, default="normal"
    )
    progress_percentage = models.FloatField(
        default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(100.0)]
    )

    # Input parameters
    prompt = models.TextField()
    negative_prompt = models.TextField(blank=True)
    width = models.PositiveIntegerField(default=512)
    height = models.PositiveIntegerField(default=512)
    num_inference_steps = models.PositiveIntegerField(default=20)
    guidance_scale = models.FloatField(default=7.0)
    seed = models.BigIntegerField(null=True, blank=True)
    scheduler = models.CharField(max_length=50, default="DPM++ 2M")

    # Model configuration
    model = models.ForeignKey("models.AIModel", on_delete=models.CASCADE)
    model_config = models.ForeignKey(
        "models.ModelConfiguration", on_delete=models.SET_NULL, null=True, blank=True
    )
    lora_scale = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-3.0), MaxValueValidator(3.0)],
    )

    # Waifu2x settings
    enable_waifu2x = models.BooleanField(default=True)
    waifu2x_method = models.CharField(max_length=50, default="modern_ai")
    waifu2x_scale = models.FloatField(
        default=2.0, validators=[MinValueValidator(1.0), MaxValueValidator(8.0)]
    )
    waifu2x_noise_level = models.IntegerField(
        default=1, validators=[MinValueValidator(0), MaxValueValidator(3)]
    )
    waifu2x_style = models.CharField(max_length=20, default="art")
    waifu2x_tta = models.BooleanField(default=False)

    # Results and metadata
    output_image_path = models.CharField(max_length=500, blank=True)
    output_image_url = models.URLField(blank=True)

    # Performance metrics
    model_loading_time = models.FloatField(default=0.0)
    inference_time = models.FloatField(default=0.0)
    waifu2x_time = models.FloatField(default=0.0)
    total_time = models.FloatField(default=0.0)
    memory_usage_mb = models.FloatField(default=0.0)
    peak_memory_mb = models.FloatField(default=0.0)

    # Error handling
    error_message = models.TextField(blank=True)
    error_traceback = models.TextField(blank=True)

    # Waifu2x enhancement results
    waifu2x_metadata = models.JSONField(default=dict, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"Task {self.task_id} - {self.status}"

    @property
    def duration(self):
        """Calculate task duration"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None

    @property
    def is_completed(self):
        """Check if task is completed"""
        return self.status == "completed"

    @property
    def is_failed(self):
        """Check if task failed"""
        return self.status == "failed"

    @property
    def is_processing(self):
        """Check if task is currently processing"""
        return self.status == "processing"


class ProcessingQueue(models.Model):
    """Queue management for processing tasks"""

    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("normal", "Normal"),
        ("high", "High"),
        ("urgent", "Urgent"),
    ]

    task = models.OneToOneField(ProcessingTask, on_delete=models.CASCADE)
    priority = models.CharField(
        max_length=20, choices=PRIORITY_CHOICES, default="normal"
    )
    queue_position = models.PositiveIntegerField(default=0)
    estimated_wait_time = models.FloatField(default=0.0)  # in seconds
    scheduled_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["priority", "created_at"]

    def __str__(self):
        return f"Queue #{self.queue_position} - {self.task.task_id}"


class ProcessingStats(models.Model):
    """Statistics and performance metrics"""

    date = models.DateField(unique=True)

    # Task counts
    total_tasks = models.PositiveIntegerField(default=0)
    completed_tasks = models.PositiveIntegerField(default=0)
    failed_tasks = models.PositiveIntegerField(default=0)
    cancelled_tasks = models.PositiveIntegerField(default=0)

    # Performance metrics
    avg_processing_time = models.FloatField(default=0.0)
    avg_model_loading_time = models.FloatField(default=0.0)
    avg_inference_time = models.FloatField(default=0.0)
    avg_waifu2x_time = models.FloatField(default=0.0)
    avg_memory_usage = models.FloatField(default=0.0)

    # Model usage
    model_usage_stats = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"Stats for {self.date}"


class ProcessingConfiguration(models.Model):
    """System-wide processing configuration"""

    name = models.CharField(max_length=100, unique=True)

    # System limits
    max_concurrent_tasks = models.PositiveIntegerField(default=4)
    max_queue_size = models.PositiveIntegerField(default=100)
    max_image_size = models.PositiveIntegerField(default=2048)
    max_memory_usage_gb = models.FloatField(default=8.0)

    # Timeouts
    model_loading_timeout = models.PositiveIntegerField(default=300)  # 5 minutes
    inference_timeout = models.PositiveIntegerField(default=600)  # 10 minutes
    waifu2x_timeout = models.PositiveIntegerField(default=300)  # 5 minutes

    # Default settings
    default_device = models.CharField(
        max_length=20,
        default="auto",
        choices=[
            ("auto", "Auto-detect"),
            ("cuda", "CUDA GPU"),
            ("cpu", "CPU"),
        ],
    )
    enable_gpu_acceleration = models.BooleanField(default=True)
    enable_memory_optimization = models.BooleanField(default=True)

    # Waifu2x configuration
    waifu2x_enabled = models.BooleanField(default=True)
    waifu2x_fallback_enabled = models.BooleanField(default=True)
    waifu2x_max_scale = models.FloatField(default=4.0)

    is_active = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_active", "name"]

    def __str__(self):
        status = "Active" if self.is_active else "Inactive"
        return f"{self.name} ({status})"

    def save(self, *args, **kwargs):
        # Ensure only one active configuration
        if self.is_active:
            ProcessingConfiguration.objects.filter(is_active=True).update(
                is_active=False
            )
        super().save(*args, **kwargs)
