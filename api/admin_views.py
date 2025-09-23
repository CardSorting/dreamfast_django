"""
Admin API views for Django backend
Provides admin functionality for the Next.js frontend
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from api.models import APILog, GenerationHistory, UserProfile
from api.rbac_models import (
    DefaultRoles,
    Permission,
    Permissions,
    RBACAuditLog,
    Role,
    UserRole,
)
from models.models import AIModel, Category
from processing.models import ProcessingTask

logger = logging.getLogger(__name__)


def is_admin_user(user: User) -> bool:
    """Check if user has admin access"""
    if not user.is_authenticated:
        return False
    
    # Superuser has full access
    if user.is_superuser:
        return True
    
    # Check if user has admin role
    admin_roles = [DefaultRoles.SUPER_ADMIN, DefaultRoles.ADMIN, DefaultRoles.MODERATOR]
    return UserRole.objects.filter(
        user=user,
        role__name__in=admin_roles,
        expires_at__isnull=True
    ).exists() or UserRole.objects.filter(
        user=user,
        role__name__in=admin_roles,
        expires_at__gt=timezone.now()
    ).exists()


def is_superuser(user: User) -> bool:
    """Check if user is superuser"""
    if not user.is_authenticated:
        return False
    
    return user.is_superuser or UserRole.objects.filter(
        user=user,
        role__name=DefaultRoles.SUPER_ADMIN,
        expires_at__isnull=True
    ).exists() or UserRole.objects.filter(
        user=user,
        role__name=DefaultRoles.SUPER_ADMIN,
        expires_at__gt=timezone.now()
    ).exists()


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_admin_access(request):
    """Check if current user has admin access"""
    try:
        has_access = is_admin_user(request.user)
        
        return Response({
            'success': True,
            'hasAdminAccess': has_access,
            'isSuperUser': is_superuser(request.user),
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'is_staff': request.user.is_staff,
                'is_active': request.user.is_active,
                'is_superuser': request.user.is_superuser,
                'date_joined': request.user.date_joined.isoformat(),
                'last_login': request.user.last_login.isoformat() if request.user.last_login else None,
            }
        })
    except Exception as e:
        logger.error(f"Error checking admin access: {e}")
        return Response({
            'success': False,
            'error': 'Failed to check admin access'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_stats(request):
    """Get admin dashboard statistics"""
    try:
        if not is_admin_user(request.user):
            return Response({
                'success': False,
                'error': 'Admin access required'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Calculate statistics
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        
        # Users active in last 30 days
        thirty_days_ago = timezone.now() - timedelta(days=30)
        recent_active_users = User.objects.filter(
            last_login__gte=thirty_days_ago
        ).count()
        
        # AI Models statistics
        total_models = AIModel.objects.count()
        active_models = AIModel.objects.filter(is_active=True).count()
        
        # Processing tasks statistics
        total_tasks = ProcessingTask.objects.count()
        completed_tasks = ProcessingTask.objects.filter(status='completed').count()
        pending_tasks = ProcessingTask.objects.filter(status='pending').count()
        
        # Generation history statistics
        total_generations = GenerationHistory.objects.count()
        total_downloads = GenerationHistory.objects.aggregate(
            total=models.Sum('task__download_count')
        )['total'] or 0
        
        # Average rating
        avg_rating = GenerationHistory.objects.filter(
            rating__isnull=False
        ).aggregate(
            avg_rating=models.Avg('rating')
        )['avg_rating'] or 0
        
        # System health (mock calculation)
        system_health = 98.5  # This could be calculated based on actual system metrics
        
        # Storage usage (mock calculation)
        storage_used = 78.2  # This could be calculated based on actual storage usage
        
        stats = {
            'total_users': total_users,
            'active_users': active_users,
            'recent_active_users': recent_active_users,
            'total_models': total_models,
            'active_models': active_models,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'total_generations': total_generations,
            'total_downloads': total_downloads,
            'average_rating': round(avg_rating, 1),
            'system_health': system_health,
            'storage_used': storage_used,
        }
        
        return Response({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Error fetching admin stats: {e}")
        return Response({
            'success': False,
            'error': 'Failed to fetch admin statistics'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_activity(request):
    """Get recent admin activity"""
    try:
        if not is_admin_user(request.user):
            return Response({
                'success': False,
                'error': 'Admin access required'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Get recent activities from various sources
        activities = []
        
        # Recent user registrations
        recent_users = User.objects.filter(
            date_joined__gte=timezone.now() - timedelta(days=7)
        ).order_by('-date_joined')[:5]
        
        for user in recent_users:
            activities.append({
                'id': f"user_{user.id}",
                'action': 'New user registered',
                'user': user.email or user.username,
                'timestamp': user.date_joined.isoformat(),
                'type': 'user',
                'details': f"User {user.username} joined the platform"
            })
        
        # Recent model uploads
        recent_models = AIModel.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=7)
        ).order_by('-created_at')[:5]
        
        for model in recent_models:
            activities.append({
                'id': f"model_{model.id}",
                'action': 'New AI model uploaded',
                'user': model.uploaded_by.username if model.uploaded_by else 'System',
                'timestamp': model.created_at.isoformat(),
                'type': 'model',
                'details': f"Model {model.name} was uploaded"
            })
        
        # Recent processing tasks
        recent_tasks = ProcessingTask.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=7)
        ).order_by('-created_at')[:5]
        
        for task in recent_tasks:
            activities.append({
                'id': f"task_{task.id}",
                'action': 'Image generation completed',
                'user': task.user.username if task.user else 'Anonymous',
                'timestamp': task.created_at.isoformat(),
                'type': 'generation',
                'details': f"Generated {task.status} image"
            })
        
        # Recent RBAC changes
        recent_rbac = RBACAuditLog.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=7)
        ).order_by('-created_at')[:5]
        
        for audit in recent_rbac:
            activities.append({
                'id': f"rbac_{audit.id}",
                'action': audit.get_action_display(),
                'user': audit.performed_by.username if audit.performed_by else 'System',
                'timestamp': audit.created_at.isoformat(),
                'type': 'admin',
                'details': audit.details.get('description', '')
            })
        
        # Sort by timestamp and limit
        activities.sort(key=lambda x: x['timestamp'], reverse=True)
        activities = activities[:20]
        
        return Response({
            'success': True,
            'activities': activities
        })
        
    except Exception as e:
        logger.error(f"Error fetching admin activity: {e}")
        return Response({
            'success': False,
            'error': 'Failed to fetch admin activity'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_users(request):
    """Get users with pagination and search"""
    try:
        if not is_admin_user(request.user):
            return Response({
                'success': False,
                'error': 'Admin access required'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Get query parameters
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        search = request.GET.get('search', '')
        
        # Build queryset
        queryset = User.objects.all()
        
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )
        
        # Calculate pagination
        total = queryset.count()
        total_pages = (total + limit - 1) // limit
        offset = (page - 1) * limit
        
        # Get users for current page
        users = queryset[offset:offset + limit]
        
        # Serialize users
        user_data = []
        for user in users:
            # Get user roles
            user_roles = UserRole.objects.filter(
                user=user,
                expires_at__isnull=True
            ).select_related('role') | UserRole.objects.filter(
                user=user,
                expires_at__gt=timezone.now()
            ).select_related('role')
            
            roles = [ur.role.name for ur in user_roles]
            
            user_data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_staff': user.is_staff,
                'is_active': user.is_active,
                'is_superuser': user.is_superuser,
                'date_joined': user.date_joined.isoformat(),
                'last_login': user.last_login.isoformat() if user.last_login else None,
                'roles': roles,
            })
        
        return Response({
            'success': True,
            'data': {
                'users': user_data,
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total': total,
                    'pages': total_pages
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Error fetching admin users: {e}")
        return Response({
            'success': False,
            'error': 'Failed to fetch users'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def admin_create_user(request):
    """Create a new user (superuser only)"""
    try:
        if not is_superuser(request.user):
            return Response({
                'success': False,
                'error': 'Superuser access required'
            }, status=status.HTTP_403_FORBIDDEN)
        
        data = request.data
        
        # Validate required fields
        required_fields = ['username', 'email', 'first_name', 'last_name', 'password']
        for field in required_fields:
            if not data.get(field):
                return Response({
                    'success': False,
                    'error': f'{field} is required'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if username or email already exists
        if User.objects.filter(username=data['username']).exists():
            return Response({
                'success': False,
                'error': 'Username already exists'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if User.objects.filter(email=data['email']).exists():
            return Response({
                'success': False,
                'error': 'Email already exists'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create user
        user = User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            is_staff=data.get('is_staff', False),
            is_active=data.get('is_active', True)
        )
        
        # Log the action
        RBACAuditLog.objects.create(
            action='user_created',
            performed_by=request.user,
            target_user=user,
            details={
                'description': f'User {user.username} created by {request.user.username}',
                'user_data': {
                    'username': user.username,
                    'email': user.email,
                    'is_staff': user.is_staff,
                    'is_active': user.is_active
                }
            },
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_staff': user.is_staff,
                'is_active': user.is_active,
                'is_superuser': user.is_superuser,
                'date_joined': user.date_joined.isoformat(),
            }
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        return Response({
            'success': False,
            'error': 'Failed to create user'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def admin_update_user(request, user_id):
    """Update user information"""
    try:
        if not is_admin_user(request.user):
            return Response({
                'success': False,
                'error': 'Admin access required'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({
                'success': False,
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        data = request.data
        
        # Update user fields
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            # Check if email is already taken by another user
            if User.objects.filter(email=data['email']).exclude(id=user_id).exists():
                return Response({
                    'success': False,
                    'error': 'Email already exists'
                }, status=status.HTTP_400_BAD_REQUEST)
            user.email = data['email']
        if 'is_active' in data:
            user.is_active = data['is_active']
        if 'is_staff' in data and is_superuser(request.user):
            user.is_staff = data['is_staff']
        
        user.save()
        
        # Log the action
        RBACAuditLog.objects.create(
            action='user_updated',
            performed_by=request.user,
            target_user=user,
            details={
                'description': f'User {user.username} updated by {request.user.username}',
                'changes': data
            },
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return Response({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_staff': user.is_staff,
                'is_active': user.is_active,
                'is_superuser': user.is_superuser,
                'date_joined': user.date_joined.isoformat(),
            }
        })
        
    except Exception as e:
        logger.error(f"Error updating user: {e}")
        return Response({
            'success': False,
            'error': 'Failed to update user'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def admin_delete_user(request, user_id):
    """Delete a user (superuser only)"""
    try:
        if not is_superuser(request.user):
            return Response({
                'success': False,
                'error': 'Superuser access required'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({
                'success': False,
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Prevent deleting yourself
        if user.id == request.user.id:
            return Response({
                'success': False,
                'error': 'Cannot delete your own account'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        username = user.username
        
        # Log the action before deletion
        RBACAuditLog.objects.create(
            action='user_deleted',
            performed_by=request.user,
            target_user=user,
            details={
                'description': f'User {username} deleted by {request.user.username}',
                'deleted_user_data': {
                    'username': user.username,
                    'email': user.email,
                    'is_staff': user.is_staff,
                    'is_active': user.is_active
                }
            },
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        user.delete()
        
        return Response({
            'success': True,
            'message': f'User {username} deleted successfully'
        })
        
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        return Response({
            'success': False,
            'error': 'Failed to delete user'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_roles(request):
    """Get all roles"""
    try:
        if not is_admin_user(request.user):
            return Response({
                'success': False,
                'error': 'Admin access required'
            }, status=status.HTTP_403_FORBIDDEN)
        
        roles = Role.objects.all().order_by('name')
        
        role_data = []
        for role in roles:
            # Get permissions for this role
            permissions = Permission.objects.filter(
                role_permissions__role=role
            ).values('id', 'name', 'resource', 'action', 'description')
            
            role_data.append({
                'id': role.id,
                'name': role.name,
                'description': role.description,
                'is_system': role.is_system,
                'color': role.color,
                'icon': role.icon,
                'user_count': role.user_count,
                'permission_count': role.permission_count,
                'permissions': list(permissions),
                'created_at': role.created_at.isoformat(),
            })
        
        return Response({
            'success': True,
            'roles': role_data
        })
        
    except Exception as e:
        logger.error(f"Error fetching roles: {e}")
        return Response({
            'success': False,
            'error': 'Failed to fetch roles'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_permissions(request):
    """Get all permissions"""
    try:
        if not is_admin_user(request.user):
            return Response({
                'success': False,
                'error': 'Admin access required'
            }, status=status.HTTP_403_FORBIDDEN)
        
        permissions = Permission.objects.all().order_by('resource', 'action')
        
        permission_data = []
        for permission in permissions:
            permission_data.append({
                'id': permission.id,
                'name': permission.name,
                'resource': permission.resource,
                'action': permission.action,
                'description': permission.description,
                'display_name': permission.display_name,
                'created_at': permission.created_at.isoformat(),
            })
        
        return Response({
            'success': True,
            'permissions': permission_data
        })
        
    except Exception as e:
        logger.error(f"Error fetching permissions: {e}")
        return Response({
            'success': False,
            'error': 'Failed to fetch permissions'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
