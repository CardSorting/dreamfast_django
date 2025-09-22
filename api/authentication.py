"""
Custom authentication classes for DreamFast Django
"""
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from api.models import APIKey


class APIKeyAuthentication(BaseAuthentication):
    """API Key authentication"""
    
    def authenticate(self, request):
        api_key = request.META.get('HTTP_X_API_KEY') or request.META.get('HTTP_AUTHORIZATION')
        
        if not api_key:
            return None
        
        # Handle "Bearer <token>" format
        if api_key.startswith('Bearer '):
            api_key = api_key[7:]
        
        try:
            key_obj = APIKey.objects.get(key=api_key, is_active=True)
            
            # Check if key is expired
            if key_obj.expires_at and key_obj.expires_at < timezone.now():
                raise AuthenticationFailed('API key expired')
            
            # Update last used timestamp
            key_obj.last_used_at = timezone.now()
            key_obj.total_requests += 1
            key_obj.save()
            
            # Return user and auth tuple
            return (key_obj.user, key_obj)
            
        except APIKey.DoesNotExist:
            raise AuthenticationFailed('Invalid API key')
    
    def authenticate_header(self, request):
        return 'Bearer api_key="API_KEY"'
