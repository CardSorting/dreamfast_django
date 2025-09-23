"""
URL configuration for dreamfast_django project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import include, path

# API URLs
from api.views import (
    dashboard,
    generate_image_api,
    health_check,
    list_models_api,
    task_status_api,
    test_session,
)

urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),
    # API Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # API v1
    path("api/v1/", include("api.urls")),
    # RBAC API endpoints (for Next.js frontend)
    path("api/", include("api.rbac_urls")),
    # Legacy CLI-compatible endpoints
    path("api/generate/", generate_image_api, name="generate_image_api"),
    path("api/models/", list_models_api, name="list_models_api"),
    path("api/task/<str:task_id>/", task_status_api, name="task_status_api"),
    # Health check
    path("api/health/", health_check, name="health_check"),
    # Test session endpoint
    path("api/test-session/", test_session, name="test_session"),
    # Dashboard
    path("dashboard/", dashboard, name="dashboard"),
    # Root redirect to dashboard
    path("", lambda request: HttpResponseRedirect("/dashboard/"), name="home"),
]

# Add media files serving in development
if settings.DEBUG:
    from django.urls import re_path
    from django.views.static import serve

    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

    # Debug toolbar (if installed)
    try:
        import debug_toolbar

        urlpatterns = [
            path("__debug__/", include(debug_toolbar.urls)),
        ] + urlpatterns
    except ImportError:
        pass
