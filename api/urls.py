"""
API URL configuration
"""

from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from django.http import JsonResponse
from django.urls import include, path

from api.views import (
    APIKeyViewSet,
    CategoryViewSet,
    GenerationHistoryViewSet,
    ImageGenerationViewSet,
    ModelViewSet,
    ProcessingTaskViewSet,
    ReviewViewSet,
    SearchViewSet,
    UserProfileViewSet,
    UserViewSet,
    django_login,
    django_logout,
    django_register,
    django_user,
    health_check,
)

# Create router
router = DefaultRouter()
router.register(r"models", ModelViewSet, basename="model")
router.register(r"tasks", ProcessingTaskViewSet, basename="task")
router.register(r"categories", CategoryViewSet, basename="category")
router.register(r"reviews", ReviewViewSet, basename="review")
router.register(r"user", UserViewSet, basename="user")
router.register(r"user/profile", UserProfileViewSet, basename="userprofile")
router.register(r"api-keys", APIKeyViewSet, basename="apikey")
router.register(
    r"generation-history", GenerationHistoryViewSet, basename="generationhistory"
)
router.register(r"search", SearchViewSet, basename="search")
router.register(r"generate", ImageGenerationViewSet, basename="generate")

urlpatterns = [
    # API v1 routes
    path("", include(router.urls)),
    # Health check endpoint
    path("health/", health_check, name="api_v1_health"),
    # Authentication
    path("auth/login/", django_login, name="api_v1_login"),
    path("auth/logout/", django_logout, name="api_v1_logout"),
    path("auth/register/", django_register, name="api_v1_register"),
    path("auth/token/", obtain_auth_token, name="api_token_auth"),
    # Session-based user endpoint
    path("user/", django_user, name="api_v1_user"),
    # Admin API routes
    path("admin/", include("api.admin_urls")),
    # API info
    path(
        "info/",
        lambda request: JsonResponse({
            "name": "DreamFast API",
            "version": "1.0.0",
            "description": "AI Image Generation API with Waifu2x Enhancement",
            "endpoints": {
                "models": "/api/v1/models/",
                "tasks": "/api/v1/tasks/",
                "categories": "/api/v1/categories/",
                "reviews": "/api/v1/reviews/",
                "user": "/api/v1/user/",
                "user_profile": "/api/v1/user/profile/",
                "api_keys": "/api/v1/api-keys/",
                "generation_history": "/api/v1/generation-history/",
                "search": "/api/v1/search/",
                "generate": "/api/v1/generate/",
                "generate_legacy": "/api/generate/",
                "health": "/api/v1/health/",
                "health_legacy": "/api/health/",
                "auth_login": "/api/v1/auth/login/",
                "auth_logout": "/api/v1/auth/logout/",
                "auth_register": "/api/v1/auth/register/",
                "admin": "/api/v1/admin/",
            },
        }),
        name="api_info",
    ),
]
