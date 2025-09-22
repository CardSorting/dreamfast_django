"""
Django models for API management and user interactions
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import secrets
import string


class APIKey(models.Model):
    """API keys for programmatic access"""
    
    name = models.CharField(max_length=100)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    key = models.CharField(max_length=64, unique=True)
    
    # Permissions
    can_generate_images = models.BooleanField(default=True)
    can_manage_models = models.BooleanField(default=False)
    can_access_admin = models.BooleanField(default=False)
    
    # Rate limiting
    requests_per_hour = models.PositiveIntegerField(default=100)
    requests_per_day = models.PositiveIntegerField(default=1000)
    
    # Usage tracking
    total_requests = models.PositiveIntegerField(default=0)
    last_used_at = models.DateTimeField(null=True, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.user.username})"
    
    def save(self, *args, **kwargs):
        if not self.key:
            self.key = self.generate_key()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_key():
        """Generate a secure API key"""
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(64))
    
    def is_valid(self):
        """Check if API key is valid and not expired"""
        if not self.is_active:
            return False
        if self.expires_at and self.expires_at < models.timezone.now():
            return False
        return True


class UserProfile(models.Model):
    """Extended user profile for DreamFast"""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    
    # User preferences
    default_model = models.ForeignKey('models.AIModel', on_delete=models.SET_NULL, null=True, blank=True)
    default_configuration = models.ForeignKey('models.ModelConfiguration', on_delete=models.SET_NULL, null=True, blank=True)
    
    # Generation preferences
    default_width = models.PositiveIntegerField(default=512)
    default_height = models.PositiveIntegerField(default=512)
    default_steps = models.PositiveIntegerField(default=20)
    default_cfg_scale = models.FloatField(default=7.0)
    default_scheduler = models.CharField(max_length=50, default="DPM++ 2M")
    
    # Waifu2x preferences
    enable_waifu2x_by_default = models.BooleanField(default=True)
    default_waifu2x_method = models.CharField(max_length=50, default="modern_ai")
    default_waifu2x_scale = models.FloatField(default=2.0)
    
    # Usage statistics
    total_generations = models.PositiveIntegerField(default=0)
    total_images_generated = models.PositiveIntegerField(default=0)
    total_processing_time = models.FloatField(default=0.0)
    
    # Account limits
    max_concurrent_tasks = models.PositiveIntegerField(default=2)
    daily_generation_limit = models.PositiveIntegerField(default=50)
    monthly_generation_limit = models.PositiveIntegerField(default=1000)
    
    # Subscription info
    subscription_tier = models.CharField(max_length=20, default='free', choices=[
        ('free', 'Free'),
        ('basic', 'Basic'),
        ('pro', 'Pro'),
        ('enterprise', 'Enterprise'),
    ])
    subscription_expires_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} Profile"
    
    @property
    def is_premium_user(self):
        """Check if user has premium subscription"""
        return self.subscription_tier in ['pro', 'enterprise']
    
    @property
    def remaining_daily_generations(self):
        """Calculate remaining daily generations"""
        from django.utils import timezone
        from django.db.models import Count
        
        today = timezone.now().date()
        today_generations = self.user.processingtask_set.filter(
            created_at__date=today
        ).count()
        
        return max(0, self.daily_generation_limit - today_generations)


class GenerationHistory(models.Model):
    """User generation history and favorites"""
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    task = models.ForeignKey('processing.ProcessingTask', on_delete=models.CASCADE)
    
    # User interaction
    is_favorite = models.BooleanField(default=False)
    rating = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)])
    tags = models.JSONField(default=list)
    notes = models.TextField(blank=True)
    
    # Sharing
    is_public = models.BooleanField(default=False)
    share_token = models.CharField(max_length=32, blank=True, unique=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['user', 'task']
    
    def __str__(self):
        return f"{self.user.username} - {self.task.task_id}"
    
    def save(self, *args, **kwargs):
        if not self.share_token and self.is_public:
            self.share_token = secrets.token_urlsafe(24)
        super().save(*args, **kwargs)


class APILog(models.Model):
    """API request logging"""
    
    METHOD_CHOICES = [
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('DELETE', 'DELETE'),
    ]
    
    # Request details
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    api_key = models.ForeignKey(APIKey, on_delete=models.SET_NULL, null=True, blank=True)
    
    method = models.CharField(max_length=10, choices=METHOD_CHOICES)
    endpoint = models.CharField(max_length=200)
    request_data = models.JSONField(default=dict)
    
    # Response details
    status_code = models.PositiveIntegerField()
    response_data = models.JSONField(default=dict)
    response_time_ms = models.FloatField()
    
    # Error tracking
    error_message = models.TextField(blank=True)
    error_traceback = models.TextField(blank=True)
    
    # Request metadata
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['api_key', 'created_at']),
            models.Index(fields=['status_code']),
        ]
    
    def __str__(self):
        return f"{self.method} {self.endpoint} - {self.status_code}"


class SystemNotification(models.Model):
    """System-wide notifications"""
    
    TYPE_CHOICES = [
        ('info', 'Information'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('maintenance', 'Maintenance'),
    ]
    
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    
    # Targeting
    target_users = models.ManyToManyField(User, blank=True)
    target_subscription_tiers = models.JSONField(default=list)
    
    # Display settings
    is_active = models.BooleanField(default=True)
    show_on_login = models.BooleanField(default=False)
    show_in_api = models.BooleanField(default=False)
    
    # Scheduling
    start_at = models.DateTimeField()
    end_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_at']
    
    def __str__(self):
        return self.title
    
    def is_currently_active(self):
        """Check if notification is currently active"""
        from django.utils import timezone
        now = timezone.now()
        
        if not self.is_active:
            return False
        
        if self.start_at > now:
            return False
        
        if self.end_at and self.end_at < now:
            return False
        
        return True