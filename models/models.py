"""
Django models for AI model management
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
import json


class ModelArchitecture(models.Model):
    """Different model architectures (SD1.5, SDXL, V-pred)"""
    
    ARCHITECTURE_CHOICES = [
        ('sd15', 'Stable Diffusion 1.5'),
        ('sdxl', 'Stable Diffusion XL'),
        ('vpred', 'V-prediction'),
    ]
    
    name = models.CharField(max_length=50, choices=ARCHITECTURE_CHOICES, unique=True)
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.display_name


class AIModel(models.Model):
    """AI models for image generation"""
    
    name = models.CharField(max_length=100, unique=True)
    architecture = models.ForeignKey(ModelArchitecture, on_delete=models.CASCADE)
    file_path = models.CharField(max_length=500)
    file_size_gb = models.FloatField()
    is_fallback = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    # Model metadata
    recommended_resolutions = models.JSONField(default=list)
    recommended_cfg = models.JSONField(default=dict)
    recommended_steps = models.JSONField(default=dict)
    recommended_samplers = models.JSONField(default=list)
    
    # V-pred specific fields
    prediction_type = models.CharField(max_length=50, blank=True)
    default_prompts = models.JSONField(default=dict, blank=True)
    
    # Performance metrics
    loading_time_seconds = models.FloatField(default=0.0)
    memory_usage_mb = models.FloatField(default=0.0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_fallback', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.architecture.display_name})"
    
    def get_recommended_resolutions_display(self):
        """Get formatted resolution list for display"""
        return [f"{r['width']}x{r['height']} ({r['label']})" for r in self.recommended_resolutions]
    
    def get_cfg_range(self):
        """Get CFG scale range"""
        cfg = self.recommended_cfg
        return f"{cfg.get('min', 0)}-{cfg.get('max', 0)} (default: {cfg.get('default', 0)})"
    
    def get_steps_range(self):
        """Get inference steps range"""
        steps = self.recommended_steps
        return f"{steps.get('min', 0)}-{steps.get('max', 0)} (default: {steps.get('default', 0)})"


class LoRAAdapter(models.Model):
    """LoRA adapters for model enhancement"""
    
    name = models.CharField(max_length=100, unique=True)
    file_path = models.CharField(max_length=500)
    adapter_name = models.CharField(max_length=100)
    architecture = models.ForeignKey(ModelArchitecture, on_delete=models.CASCADE, null=True, blank=True)
    lora_scale_min = models.FloatField(default=-3.0, validators=[MinValueValidator(-3.0), MaxValueValidator(3.0)])
    lora_scale_max = models.FloatField(default=3.0, validators=[MinValueValidator(-3.0), MaxValueValidator(3.0)])
    lora_scale_default = models.FloatField(default=1.5, validators=[MinValueValidator(-3.0), MaxValueValidator(3.0)])
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} (LoRA)"


class ModelConfiguration(models.Model):
    """Configuration profiles for different use cases"""
    
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE)
    lora_adapter = models.ForeignKey(LoRAAdapter, on_delete=models.SET_NULL, null=True, blank=True)
    lora_scale = models.FloatField(default=1.5, validators=[MinValueValidator(-3.0), MaxValueValidator(3.0)])
    
    # Generation parameters
    default_width = models.PositiveIntegerField(default=512)
    default_height = models.PositiveIntegerField(default=512)
    default_steps = models.PositiveIntegerField(default=20)
    default_cfg_scale = models.FloatField(default=7.0)
    default_scheduler = models.CharField(max_length=50, default="DPM++ 2M")
    
    # Waifu2x settings
    enable_waifu2x = models.BooleanField(default=True)
    waifu2x_method = models.CharField(max_length=50, default="modern_ai")
    waifu2x_scale = models.FloatField(default=2.0, validators=[MinValueValidator(1.0), MaxValueValidator(8.0)])
    waifu2x_noise_level = models.IntegerField(default=1, validators=[MinValueValidator(0), MaxValueValidator(3)])
    waifu2x_style = models.CharField(max_length=20, default="art", choices=[
        ('art', 'Art'),
        ('photo', 'Photo'),
        ('face', 'Face'),
    ])
    
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_default', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.model.name})"
    
    def save(self, *args, **kwargs):
        # Ensure only one default configuration
        if self.is_default:
            ModelConfiguration.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)