"""
API URL configuration
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.authtoken.views import obtain_auth_token
from django.http import JsonResponse

from api.views import (
    ModelViewSet, ProcessingTaskViewSet, CategoryViewSet, ReviewViewSet,
    UserViewSet, UserProfileViewSet, APIKeyViewSet, GenerationHistoryViewSet,
    SearchViewSet, ImageGenerationViewSet
)

# Create router
router = DefaultRouter()
router.register(r'models', ModelViewSet, basename='model')
router.register(r'tasks', ProcessingTaskViewSet, basename='task')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'reviews', ReviewViewSet, basename='review')
router.register(r'user', UserViewSet, basename='user')
router.register(r'user/profile', UserProfileViewSet, basename='userprofile')
router.register(r'api-keys', APIKeyViewSet, basename='apikey')
router.register(r'generation-history', GenerationHistoryViewSet, basename='generationhistory')
router.register(r'search', SearchViewSet, basename='search')
router.register(r'generate', ImageGenerationViewSet, basename='generate')

urlpatterns = [
    # API v1 routes
    path('', include(router.urls)),
    
    # Authentication
    path('auth/token/', obtain_auth_token, name='api_token_auth'),
    
    # API info
    path('info/', lambda request: JsonResponse({
        'name': 'DreamFast API',
        'version': '1.0.0',
        'description': 'AI Image Generation API with Waifu2x Enhancement',
        'endpoints': {
            'models': '/api/v1/models/',
            'tasks': '/api/v1/tasks/',
            'categories': '/api/v1/categories/',
            'reviews': '/api/v1/reviews/',
            'user': '/api/v1/user/',
            'user_profile': '/api/v1/user/profile/',
            'api_keys': '/api/v1/api-keys/',
            'generation_history': '/api/v1/generation-history/',
            'search': '/api/v1/search/',
            'generate': '/api/v1/generate/',
            'generate_legacy': '/api/generate/',
            'health': '/api/health/',
        }
    }), name='api_info'),
]
