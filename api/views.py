"""
API views for DreamFast Django
"""

import logging

from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import models
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from api.authentication import APIKeyAuthentication
from api.models import APIKey, GenerationHistory, UserProfile
from api.serializers import (
    AIModelSerializer,
    APIKeySerializer,
    CategorySerializer,
    GenerationHistorySerializer,
    ProcessingTaskSerializer,
    ReviewSerializer,
    UserProfileSerializer,
    UserSerializer,
)
from models.models import AIModel, Category, ModelConfiguration, Review
from processing.models import ProcessingTask
from processing.services import ProcessingService, process_image_generation_task

logger = logging.getLogger(__name__)


class ModelViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for AI models"""

    queryset = AIModel.objects.filter(is_active=True)
    serializer_class = AIModelSerializer
    permission_classes = [AllowAny]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def get_queryset(self):
        queryset = super().get_queryset()
        architecture = self.request.query_params.get("architecture")
        if architecture:
            queryset = queryset.filter(architecture__name=architecture)
        return queryset


class ProcessingTaskViewSet(viewsets.ModelViewSet):
    """ViewSet for processing tasks"""

    serializer_class = ProcessingTaskSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def get_queryset(self):
        queryset = ProcessingTask.objects.all()

        # Filter by user unless admin
        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)

        # Filter by status
        status_filter = self.request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset.order_by("-created_at")


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for categories"""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]


class ReviewViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for reviews"""

    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [AllowAny]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def get_queryset(self):
        queryset = super().get_queryset()
        model_id = self.request.query_params.get("model_id")
        if model_id:
            queryset = queryset.filter(model_id=model_id)
        return queryset.order_by("-created_at")


# Legacy API endpoints for CLI compatibility
@csrf_exempt
@require_http_methods(["POST"])
def generate_image_api(request):
    """Legacy API endpoint compatible with CLI tool and frontend - requires authentication"""
    try:
        import json

        # Debug session information
        logger.warning(f"🔍 Django generate_image_api called")
        logger.warning(f"🔍 User: {request.user}")
        logger.warning(f"🔍 User authenticated: {request.user.is_authenticated}")
        logger.warning(f"🔍 Session key: {request.session.session_key}")
        logger.warning(f"🔍 Session data: {dict(request.session)}")
        logger.warning(f"🔍 Request cookies: {request.COOKIES}")

        # Check authentication
        if not request.user.is_authenticated:
            logger.warning(f"❌ Authentication failed for user: {request.user}")
            return JsonResponse(
                {"error": "Authentication required for image generation"}, status=401
            )

        # Parse request data
        if request.content_type == "application/json":
            data = json.loads(request.body)
        else:
            data = request.POST

        # Validate required fields
        if not data.get("prompt"):
            return JsonResponse({"error": "Missing required field: prompt"}, status=400)

        # Create processing service
        service = ProcessingService()

        # Get or create user profile - authentication is required

        user = request.user  # User is guaranteed to be authenticated

        profile, created = UserProfile.objects.get_or_create(user=user)

        # Set default model if not specified
        model = None
        if data.get("model_name"):
            try:
                model = AIModel.objects.get(name=data["model_name"], is_active=True)
            except AIModel.DoesNotExist:
                return JsonResponse(
                    {"error": f'Model not found: {data["model_name"]}'}, status=400
                )
        elif profile.default_model:
            model = profile.default_model
        else:
            model = AIModel.objects.filter(is_fallback=True, is_active=True).first()
            if not model:
                model = AIModel.objects.filter(is_active=True).first()

        if not model:
            return JsonResponse({"error": "No models available"}, status=500)

        # Create task
        task = service.create_task(
            user=user,
            prompt=data["prompt"],
            negative_prompt=data.get("negative_prompt", ""),
            width=int(data.get("width", 512)),
            height=int(data.get("height", 512)),
            num_inference_steps=int(data.get("steps", 20)),
            guidance_scale=float(data.get("cfg_scale", 7.0)),
            seed=data.get("seed"),
            scheduler=data.get("scheduler", "DPM++ 2M"),
            model=model,
            enable_waifu2x=data.get("enable_waifu2x", True),
            waifu2x_method=data.get("waifu2x_method", "modern_ai"),
            waifu2x_scale=float(data.get("waifu2x_scale", 2.0)),
            waifu2x_noise_level=int(data.get("waifu2x_noise_level", 1)),
            waifu2x_style=data.get("waifu2x_style", "art"),
            waifu2x_tta=data.get("waifu2x_tta", False),
        )

        # Queue task
        process_image_generation_task.delay(task.task_id)

        return JsonResponse({
            "success": True,
            "task_id": task.task_id,
            "status": task.status,
            "message": "Task created and queued for processing",
        })

    except Exception as e:
        logger.error(f"❌ API error: {e}")
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def list_models_api(request):
    """Legacy API endpoint to list available models"""
    try:
        from django.conf import settings

        active_models = AIModel.objects.filter(is_active=True)

        models_data = {}
        for model in active_models:
            models_data[model.name] = {
                "name": model.name,
                "path": model.file_path,
                "size_gb": model.file_size_gb,
                "architecture": model.architecture.name,
                "is_fallback": model.is_fallback,
                "recommended_resolutions": model.recommended_resolutions,
                "recommended_cfg": model.recommended_cfg,
                "recommended_steps": model.recommended_steps,
                "recommended_samplers": model.recommended_samplers,
            }

            if model.architecture.name == "vpred":
                models_data[model.name]["prediction_type"] = model.prediction_type
                models_data[model.name]["default_prompts"] = model.default_prompts

        return JsonResponse({
            "success": True,
            "available_models": models_data,
            "model_count": len(models_data),
            "model_directory": settings.DREAMFAST["MODEL_BASE_PATH"],
            "architectures": ["sd15", "sdxl", "vpred"],
        })

    except Exception as e:
        logger.error(f"❌ List models API error: {e}")
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def task_status_api(request, task_id):
    """Legacy API endpoint to get task status"""
    try:
        task = ProcessingTask.objects.get(task_id=task_id)

        # Check permissions
        if not request.user.is_staff and task.user != request.user:
            return JsonResponse({"error": "Access denied"}, status=403)

        response_data = {
            "task_id": task.task_id,
            "status": task.status,
            "progress_percentage": task.progress_percentage,
            "created_at": task.created_at.isoformat(),
            "started_at": task.started_at.isoformat() if task.started_at else None,
            "completed_at": (
                task.completed_at.isoformat() if task.completed_at else None
            ),
        }

        if task.is_completed and not task.is_failed:
            response_data.update({
                "output_url": task.output_image_url,
                "stats": {
                    "inference_time": task.inference_time,
                    "waifu2x_time": task.waifu2x_time,
                    "total_time": task.total_time,
                    "memory_usage_mb": task.memory_usage_mb,
                    "peak_memory_mb": task.peak_memory_mb,
                },
                "waifu2x_info": task.waifu2x_metadata,
            })
        elif task.is_failed:
            response_data["error"] = task.error_message

        return JsonResponse(response_data)

    except ProcessingTask.DoesNotExist:
        return JsonResponse({"error": "Task not found"}, status=404)
    except Exception as e:
        logger.error(f"❌ Task status API error: {e}")
        return JsonResponse({"error": str(e)}, status=500)


# Health check endpoint
@csrf_exempt
@require_http_methods(["GET"])
def test_session(request):
    """Test endpoint to debug session authentication"""
    try:
        logger.warning(f"🧪 Test session endpoint called")
        logger.warning(f"🧪 User: {request.user}")
        logger.warning(f"🧪 User authenticated: {request.user.is_authenticated}")
        logger.warning(f"🧪 Session key: {request.session.session_key}")
        logger.warning(f"🧪 Session data: {dict(request.session)}")
        logger.warning(f"🧪 Request cookies: {request.COOKIES}")
        
        if request.user.is_authenticated:
            return JsonResponse({
                "success": True,
                "user": {
                    "id": request.user.id,
                    "username": request.user.username,
                    "email": request.user.email,
                },
                "session_key": request.session.session_key,
                "session_data": dict(request.session),
            })
        else:
            return JsonResponse({
                "success": False,
                "error": "Not authenticated",
                "session_key": request.session.session_key,
                "cookies": dict(request.COOKIES),
            }, status=401)
            
    except Exception as e:
        logger.error(f"❌ Test session error: {e}")
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def health_check(request):
    """Health check endpoint"""
    try:
        from diffusion.models import DiffusionPipeline

        # Check database
        model_count = AIModel.objects.filter(is_active=True).count()

        # Check pipelines
        pipeline_count = DiffusionPipeline.objects.count()
        ready_pipelines = DiffusionPipeline.objects.filter(status="ready").count()

        # Check queue
        from processing.models import ProcessingQueue

        queue_size = ProcessingQueue.objects.count()

        from django.utils import timezone

        return JsonResponse({
            "status": "healthy",
            "timestamp": timezone.now().isoformat(),
            "database": "connected",
            "models": {"total": model_count, "active": model_count},
            "pipelines": {"total": pipeline_count, "ready": ready_pipelines},
            "queue": {"size": queue_size},
        })

    except Exception as e:
        from django.utils import timezone

        logger.error(f"❌ Health check error: {e}")
        return JsonResponse(
            {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": timezone.now().isoformat(),
            },
            status=500,
        )


# Dashboard view
@login_required
def dashboard(request):
    """User dashboard"""
    # Get user stats
    total_tasks = ProcessingTask.objects.filter(user=request.user).count()
    completed_tasks = ProcessingTask.objects.filter(
        user=request.user, status="completed"
    ).count()
    failed_tasks = ProcessingTask.objects.filter(
        user=request.user, status="failed"
    ).count()

    # Get recent tasks
    recent_tasks = ProcessingTask.objects.filter(user=request.user).order_by(
        "-created_at"
    )[:10]

    # Get favorite generations

    favorite_generations = GenerationHistory.objects.filter(
        user=request.user, is_favorite=True
    ).order_by("-created_at")[:5]

    context = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "failed_tasks": failed_tasks,
        "recent_tasks": recent_tasks,
        "favorite_generations": favorite_generations,
    }

    return render(request, "dashboard.html", context)


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for current user"""

    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def get_queryset(self):
        return User.objects.filter(id=self.request.user.id)

    def list(self, request, *args, **kwargs):
        """Return current user data"""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)


class UserProfileViewSet(viewsets.ModelViewSet):
    """ViewSet for user profiles"""

    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def get_queryset(self):
        return UserProfile.objects.filter(user=self.request.user)

    def list(self, request, *args, **kwargs):
        """Return current user's profile"""
        try:
            profile = UserProfile.objects.get(user=request.user)
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        except UserProfile.DoesNotExist:
            # Create profile if it doesn't exist
            profile = UserProfile.objects.create(user=request.user)
            serializer = self.get_serializer(profile)
            return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        """Return current user's profile"""
        return self.list(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        """Update current user's profile"""
        try:
            profile = UserProfile.objects.get(user=request.user)
            serializer = self.get_serializer(profile, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except UserProfile.DoesNotExist:
            # Create profile if it doesn't exist
            serializer = self.get_serializer(data=request.data)
            if serializer.is_valid():
                serializer.save(user=request.user)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class APIKeyViewSet(viewsets.ModelViewSet):
    """ViewSet for API keys"""

    serializer_class = APIKeySerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def get_queryset(self):
        return APIKey.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GenerationHistoryViewSet(viewsets.ModelViewSet):
    """ViewSet for generation history"""

    serializer_class = GenerationHistorySerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def get_queryset(self):
        queryset = GenerationHistory.objects.filter(user=self.request.user)

        # Filter by favorite status
        is_favorite = self.request.query_params.get("is_favorite")
        if is_favorite is not None:
            queryset = queryset.filter(is_favorite=is_favorite.lower() == "true")

        # Filter by public status
        is_public = self.request.query_params.get("is_public")
        if is_public is not None:
            queryset = queryset.filter(is_public=is_public.lower() == "true")

        return queryset.order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SearchViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for search functionality"""

    permission_classes = [AllowAny]
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def list(self, request, *args, **kwargs):
        """Search across models, categories, and reviews"""
        query = request.query_params.get("q", "").strip()

        if not query:
            return Response({
                "models": [],
                "categories": [],
                "reviews": [],
                "query": query,
                "total_results": 0,
            })

        results = {
            "models": [],
            "categories": [],
            "reviews": [],
            "query": query,
            "total_results": 0,
        }

        # Search models
        from django.db.models import Q

        search_models = AIModel.objects.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(creator__icontains=query)
            | Q(tags__icontains=query)
        ).filter(is_active=True)[:10]

        results["models"] = AIModelSerializer(search_models, many=True).data

        # Search categories
        categories = Category.objects.filter(Q(name__icontains=query))[:10]

        results["categories"] = CategorySerializer(categories, many=True).data

        # Search reviews
        reviews = Review.objects.filter(
            Q(title__icontains=query)
            | Q(content__icontains=query)
            | Q(user_name__icontains=query)
        )[:10]

        results["reviews"] = ReviewSerializer(reviews, many=True).data

        # Calculate total results
        results["total_results"] = (
            len(results["models"])
            + len(results["categories"])
            + len(results["reviews"])
        )

        return Response(results)


class ImageGenerationViewSet(viewsets.ViewSet):
    """ViewSet for image generation"""

    permission_classes = [
        IsAuthenticated
    ]  # Require authentication for image generation
    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
        APIKeyAuthentication,
    ]

    def create(self, request, *args, **kwargs):
        """Generate image using Django backend"""
        try:
            # Parse request data
            data = request.data

            # Validate required fields
            if not data.get("prompt"):
                return Response({"error": "Missing required field: prompt"}, status=400)

            # Create processing service
            service = ProcessingService()

            # Get or create user profile - authentication is required
            from api.models import UserProfile

            user = (
                request.user
            )  # User is guaranteed to be authenticated due to IsAuthenticated permission

            profile, created = UserProfile.objects.get_or_create(user=user)

            # Set default model if not specified
            model = None
            if data.get("model_name"):
                try:
                    model = AIModel.objects.get(name=data["model_name"], is_active=True)
                except AIModel.DoesNotExist:
                    return Response(
                        {"error": f'Model not found: {data["model_name"]}'}, status=400
                    )
            elif profile.default_model:
                model = profile.default_model
            else:
                model = AIModel.objects.filter(is_fallback=True, is_active=True).first()
                if not model:
                    model = AIModel.objects.filter(is_active=True).first()

            if not model:
                return Response({"error": "No models available"}, status=500)

            # Create task
            task = service.create_task(
                user=user,
                prompt=data["prompt"],
                negative_prompt=data.get("negative_prompt", ""),
                width=int(data.get("width", 512)),
                height=int(data.get("height", 512)),
                num_inference_steps=int(data.get("steps", 20)),
                guidance_scale=float(data.get("cfg_scale", 7.0)),
                seed=data.get("seed"),
                scheduler=data.get("scheduler", "DPM++ 2M"),
                model=model,
                enable_waifu2x=data.get("enable_waifu2x", True),
                waifu2x_method=data.get("waifu2x_method", "modern_ai"),
                waifu2x_scale=float(data.get("waifu2x_scale", 2.0)),
                waifu2x_noise_level=int(data.get("waifu2x_noise_level", 1)),
                waifu2x_style=data.get("waifu2x_style", "art"),
                waifu2x_tta=data.get("waifu2x_tta", False),
            )

            # Queue task
            process_image_generation_task.delay(task.task_id)

            return Response({
                "success": True,
                "task_id": task.task_id,
                "status": task.status,
                "message": "Task created and queued for processing",
            })

        except Exception as e:
            logger.error(f"❌ Image generation error: {e}")
            return Response({"error": str(e)}, status=500)


# Authentication endpoints for Next.js frontend
@csrf_exempt
@require_http_methods(["POST"])
def django_login(request):
    """Django login endpoint for session-based authentication"""
    try:
        import json
        
        # Parse request data
        if request.content_type == "application/json":
            data = json.loads(request.body)
        else:
            data = request.POST
        
        username = data.get("username")
        password = data.get("password")
        
        if not username or not password:
            return JsonResponse(
                {"error": "Username and password are required"}, status=400
            )
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.is_active:
                # Log the user in
                login(request, user)
                
                # Create response with session cookie
                response = JsonResponse({
                    "success": True,
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "is_staff": user.is_staff,
                        "is_active": user.is_active,
                    }
                })
                
                # Ensure session cookie is set
                request.session.save()
                
                return response
            else:
                return JsonResponse(
                    {"error": "Account is disabled"}, status=403
                )
        else:
            return JsonResponse(
                {"error": "Invalid username or password"}, status=401
            )
            
    except Exception as e:
        logger.error(f"❌ Login error: {e}")
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def django_logout(request):
    """Django logout endpoint for session-based authentication"""
    try:
        logout(request)
        return JsonResponse({"success": True})
    except Exception as e:
        logger.error(f"❌ Logout error: {e}")
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def django_user(request):
    """Django user endpoint for session-based authentication"""
    try:
        if request.user.is_authenticated:
            return JsonResponse({
                "id": request.user.id,
                "username": request.user.username,
                "email": request.user.email,
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "is_staff": request.user.is_staff,
                "is_active": request.user.is_active,
            })
        else:
            return JsonResponse(
                {"error": "Authentication required"}, status=403
            )
    except Exception as e:
        logger.error(f"❌ User endpoint error: {e}")
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def django_register(request):
    """Django user registration endpoint"""
    try:
        import json
        
        # Parse request data
        if request.content_type == "application/json":
            data = json.loads(request.body)
        else:
            data = request.POST
        
        username = data.get("username")
        email = data.get("email")
        password = data.get("password")
        first_name = data.get("first_name", "")
        last_name = data.get("last_name", "")
        
        # Validate required fields
        if not username or not email or not password:
            return JsonResponse(
                {"error": "Username, email, and password are required"}, status=400
            )
        
        # Check if user already exists
        if User.objects.filter(username=username).exists():
            return JsonResponse(
                {"error": "Username already exists"}, status=400
            )
        
        if User.objects.filter(email=email).exists():
            return JsonResponse(
                {"error": "Email already exists"}, status=400
            )
        
        # Create new user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        
        # Create user profile
        from api.models import UserProfile
        UserProfile.objects.create(user=user)
        
        logger.info(f"✅ New user registered: {username} ({email})")
        
        return JsonResponse({
            "success": True,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "is_staff": user.is_staff,
                "is_active": user.is_active,
            }
        })
        
    except Exception as e:
        logger.error(f"❌ Registration error: {e}")
        return JsonResponse({"error": str(e)}, status=500)
