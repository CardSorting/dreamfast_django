"""
Django models for diffusion pipeline management
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
import json


class DiffusionPipeline(models.Model):
    """Diffusion pipeline instances and their state"""
    
    STATUS_CHOICES = [
        ('idle', 'Idle'),
        ('loading', 'Loading Model'),
        ('ready', 'Ready'),
        ('processing', 'Processing'),
        ('error', 'Error'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='idle')
    device = models.CharField(max_length=20, default='auto')
    
    # Current model
    current_model = models.ForeignKey('models.AIModel', on_delete=models.SET_NULL, null=True, blank=True)
    current_architecture = models.CharField(max_length=20, blank=True)
    
    # Pipeline state
    is_loaded = models.BooleanField(default=False)
    loaded_model_path = models.CharField(max_length=500, blank=True)
    lora_loaded = models.BooleanField(default=False)
    current_lora_adapter = models.ForeignKey('models.LoRAAdapter', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Performance metrics
    memory_usage_mb = models.FloatField(default=0.0)
    peak_memory_mb = models.FloatField(default=0.0)
    total_generations = models.PositiveIntegerField(default=0)
    total_processing_time = models.FloatField(default=0.0)
    
    # Configuration
    enable_waifu2x = models.BooleanField(default=True)
    waifu2x_processor_type = models.CharField(max_length=50, blank=True)
    
    # Error tracking
    last_error = models.TextField(blank=True)
    error_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} - {self.status}"
    
    @property
    def is_ready(self):
        """Check if pipeline is ready for processing"""
        return self.status == 'ready' and self.is_loaded
    
    @property
    def is_processing(self):
        """Check if pipeline is currently processing"""
        return self.status == 'processing'
    
    def get_available_schedulers(self):
        """Get available schedulers for current model"""
        if not self.current_model:
            return []
        return self.current_model.recommended_samplers


class PipelineSession(models.Model):
    """Active pipeline sessions for tracking usage"""
    
    pipeline = models.ForeignKey(DiffusionPipeline, on_delete=models.CASCADE)
    session_id = models.CharField(max_length=100, unique=True)
    
    # Session state
    is_active = models.BooleanField(default=True)
    current_task = models.ForeignKey('processing.ProcessingTask', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Session metrics
    tasks_completed = models.PositiveIntegerField(default=0)
    total_processing_time = models.FloatField(default=0.0)
    memory_peak_mb = models.FloatField(default=0.0)
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"Session {self.session_id} - {self.pipeline.name}"
    
    @property
    def duration(self):
        """Calculate session duration"""
        end_time = self.ended_at or self.last_activity_at
        return (end_time - self.started_at).total_seconds()


class ModelPerformanceLog(models.Model):
    """Performance logs for model operations"""
    
    pipeline = models.ForeignKey(DiffusionPipeline, on_delete=models.CASCADE)
    model = models.ForeignKey('models.AIModel', on_delete=models.CASCADE)
    
    # Operation details
    operation_type = models.CharField(max_length=50, choices=[
        ('load', 'Model Loading'),
        ('unload', 'Model Unloading'),
        ('switch', 'Model Switching'),
        ('generate', 'Image Generation'),
        ('enhance', 'Waifu2x Enhancement'),
    ])
    
    # Performance metrics
    duration_seconds = models.FloatField()
    memory_usage_mb = models.FloatField()
    peak_memory_mb = models.FloatField()
    gpu_utilization_percent = models.FloatField(default=0.0)
    
    # Additional data
    operation_details = models.JSONField(default=dict)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model', 'operation_type']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.operation_type} - {self.model.name} ({self.duration_seconds:.2f}s)"


class PipelineHealthCheck(models.Model):
    """Health check results for pipeline monitoring"""
    
    pipeline = models.ForeignKey(DiffusionPipeline, on_delete=models.CASCADE)
    
    # Health status
    is_healthy = models.BooleanField()
    status_message = models.TextField()
    
    # System metrics
    memory_usage_mb = models.FloatField()
    gpu_memory_mb = models.FloatField(default=0.0)
    cpu_usage_percent = models.FloatField(default=0.0)
    disk_usage_percent = models.FloatField(default=0.0)
    
    # Model status
    model_loaded = models.BooleanField()
    model_name = models.CharField(max_length=100, blank=True)
    waifu2x_available = models.BooleanField(default=False)
    
    # Performance indicators
    avg_response_time = models.FloatField(default=0.0)
    error_rate = models.FloatField(default=0.0)
    
    checked_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-checked_at']
    
    def __str__(self):
        status = "Healthy" if self.is_healthy else "Unhealthy"
        return f"{self.pipeline.name} - {status} ({self.checked_at})"