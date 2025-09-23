"""
API URL configuration
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.authtoken.views import obtain_auth_token

from api.views import (
    ModelViewSet, ProcessingTaskViewSet, CategoryViewSet, ReviewViewSet
)

# Create router
router = DefaultRouter()
router.register(r'models', ModelViewSet, basename='model')
router.register(r'tasks', ProcessingTaskViewSet, basename='task')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'reviews', ReviewViewSet, basename='review')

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
            'generate': '/api/generate/',
            'health': '/api/health/',
        }
    }), name='api_info'),
]
