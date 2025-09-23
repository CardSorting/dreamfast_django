"""
RBAC API views for Next.js frontend consumption
"""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views import View
import json
import logging

from .rbac_utils import RBACService
from .rbac_models import Permission, Role, UserRole, Permissions, DefaultRoles
from .authentication import APIKeyAuthentication

logger = logging.getLogger(__name__)


def rbac_required(permission_name):
    """Decorator to require specific RBAC permission"""
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({'error': 'Authentication required'}, status=401)
            
            if not RBACService.has_permission(request.user.id, permission_name):
                return JsonResponse({'error': 'Insufficient permissions'}, status=403)
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def admin_required(view_func):
    """Decorator to require admin access"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Authentication required'}, status=401)
        
        if not RBACService.is_admin(request.user.id):
            return JsonResponse({'error': 'Admin access required'}, status=403)
        
        return view_func(request, *args, **kwargs)
    return wrapper


@csrf_exempt
@require_http_methods(["GET"])
def check_admin_access(request):
    """Check if current user has admin access"""
    try:
        # Try API key authentication first
        api_auth = APIKeyAuthentication()
        user = api_auth.authenticate(request)
        
        if not user:
            # Fall back to session authentication
            if not request.user.is_authenticated:
                return JsonResponse({
                    'hasAdminAccess': False,
                    'error': 'Authentication required'
                }, status=401)
            user = request.user
        
        has_admin_access = RBACService.is_admin(user.id)
        
        return JsonResponse({
            'hasAdminAccess': has_admin_access,
            'userId': str(user.id),
            'userEmail': user.email,
            'username': user.username
        })
    except Exception as e:
        logger.error(f"Error checking admin access: {e}")
        return JsonResponse({
            'hasAdminAccess': False,
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def check_system_setup(request):
    """Check if system needs initial setup"""
    try:
        needs_setup = RBACService.needs_system_setup()
        return JsonResponse({
            'needsSetup': needs_setup
        })
    except Exception as e:
        logger.error(f"Error checking system setup: {e}")
        return JsonResponse({
            'needsSetup': True,
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def create_super_admin(request):
    """Create initial super admin user"""
    try:
        data = json.loads(request.body)
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if not all([username, email, password]):
            return JsonResponse({
                'error': 'Username, email, and password are required'
            }, status=400)
        
        # Check if system already has super admin
        if not RBACService.needs_system_setup():
            return JsonResponse({
                'error': 'System already has a super admin'
            }, status=400)
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        
        # Assign super admin role
        success = RBACService.assign_role(user.id, DefaultRoles.SUPER_ADMIN)
        
        if success:
            return JsonResponse({
                'success': True,
                'message': 'Super admin created successfully',
                'userId': str(user.id)
            })
        else:
            # Clean up user if role assignment failed
            user.delete()
            return JsonResponse({
                'error': 'Failed to assign super admin role'
            }, status=500)
            
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error creating super admin: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@admin_required
@require_http_methods(["GET"])
def get_roles(request):
    """Get all roles with permissions"""
    try:
        roles = RBACService.get_all_roles()
        permissions = RBACService.get_all_permissions()
        
        return JsonResponse({
            'roles': roles,
            'availablePermissions': permissions
        })
    except Exception as e:
        logger.error(f"Error fetching roles: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@rbac_required(Permissions.ROLES_CREATE)
@require_http_methods(["POST"])
def create_role(request):
    """Create a new role"""
    try:
        data = json.loads(request.body)
        name = data.get('name')
        description = data.get('description', '')
        permission_ids = data.get('permissions', [])
        
        if not name:
            return JsonResponse({
                'error': 'Role name is required'
            }, status=400)
        
        # Check if role already exists
        if Role.objects.filter(name=name).exists():
            return JsonResponse({
                'error': 'Role with this name already exists'
            }, status=400)
        
        # Create role
        role = Role.objects.create(
            name=name,
            description=description,
            is_system=False
        )
        
        # Assign permissions
        for permission_id in permission_ids:
            try:
                permission = Permission.objects.get(id=permission_id)
                role.role_permissions.create(permission=permission)
            except Permission.DoesNotExist:
                continue
        
        # Get role with permissions
        role_data = {
            'id': str(role.id),
            'name': role.name,
            'description': role.description,
            'is_system': role.is_system,
            'color': role.color,
            'icon': role.icon,
            'user_count': 0,
            'permission_count': role.role_permissions.count(),
            'permissions': [
                {
                    'id': str(rp.permission.id),
                    'name': rp.permission.name,
                    'resource': rp.permission.resource,
                    'action': rp.permission.action,
                    'description': rp.permission.description,
                }
                for rp in role.role_permissions.all()
            ],
            'created_at': role.created_at,
            'updated_at': role.updated_at,
        }
        
        return JsonResponse({
            'role': role_data
        }, status=201)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error creating role: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@rbac_required(Permissions.ROLES_UPDATE)
@require_http_methods(["PUT"])
def update_role(request, role_id):
    """Update a role"""
    try:
        data = json.loads(request.body)
        name = data.get('name')
        description = data.get('description', '')
        permission_ids = data.get('permissions', [])
        
        if not name:
            return JsonResponse({
                'error': 'Role name is required'
            }, status=400)
        
        # Get role
        try:
            role = Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            return JsonResponse({
                'error': 'Role not found'
            }, status=404)
        
        # Check if it's a system role
        if role.is_system:
            return JsonResponse({
                'error': 'Cannot modify system roles'
            }, status=400)
        
        # Check if name is already taken by another role
        if Role.objects.filter(name=name).exclude(id=role_id).exists():
            return JsonResponse({
                'error': 'Role with this name already exists'
            }, status=400)
        
        # Update role
        role.name = name
        role.description = description
        role.save()
        
        # Update permissions
        role.role_permissions.all().delete()
        for permission_id in permission_ids:
            try:
                permission = Permission.objects.get(id=permission_id)
                role.role_permissions.create(permission=permission)
            except Permission.DoesNotExist:
                continue
        
        # Get updated role with permissions
        role_data = {
            'id': str(role.id),
            'name': role.name,
            'description': role.description,
            'is_system': role.is_system,
            'color': role.color,
            'icon': role.icon,
            'user_count': role.user_count,
            'permission_count': role.role_permissions.count(),
            'permissions': [
                {
                    'id': str(rp.permission.id),
                    'name': rp.permission.name,
                    'resource': rp.permission.resource,
                    'action': rp.permission.action,
                    'description': rp.permission.description,
                }
                for rp in role.role_permissions.all()
            ],
            'created_at': role.created_at,
            'updated_at': role.updated_at,
        }
        
        return JsonResponse({
            'role': role_data
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error updating role: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@rbac_required(Permissions.ROLES_DELETE)
@require_http_methods(["DELETE"])
def delete_role(request, role_id):
    """Delete a role"""
    try:
        # Get role
        try:
            role = Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            return JsonResponse({
                'error': 'Role not found'
            }, status=404)
        
        # Check if it's a system role
        if role.is_system:
            return JsonResponse({
                'error': 'Cannot delete system roles'
            }, status=400)
        
        # Check if role has users
        if role.user_count > 0:
            return JsonResponse({
                'error': 'Cannot delete role with assigned users'
            }, status=400)
        
        # Delete role
        role.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Role deleted successfully'
        })
        
    except Exception as e:
        logger.error(f"Error deleting role: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@admin_required
@require_http_methods(["GET"])
def get_users(request):
    """Get all users with pagination and search"""
    try:
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        search = request.GET.get('search', '')
        
        # Build query
        users_query = User.objects.all()
        if search:
            users_query = users_query.filter(
                Q(username__icontains=search) |
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )
        
        # Paginate
        paginator = Paginator(users_query, limit)
        page_obj = paginator.get_page(page)
        
        # Build response data
        users_data = []
        for user in page_obj:
            user_roles = RBACService.get_user_roles(user.id)
            users_data.append({
                'id': str(user.id),
                'name': user.get_full_name() or user.username,
                'username': user.username,
                'email': user.email,
                'image': None,  # Django User model doesn't have image field
                'emailVerified': user.is_active,
                'roles': user_roles,
                'rolesCount': len(user_roles),
                'isActive': user.is_active,
                'dateJoined': user.date_joined,
                'lastLogin': user.last_login,
            })
        
        return JsonResponse({
            'users': users_data,
            'pagination': {
                'page': page,
                'limit': limit,
                'total': paginator.count,
                'pages': paginator.num_pages,
            }
        })
        
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@rbac_required(Permissions.USERS_UPDATE)
@require_http_methods(["PUT"])
def update_user_roles(request, user_id):
    """Update user roles"""
    try:
        data = json.loads(request.body)
        role_ids = data.get('roles', [])
        
        # Get user
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return JsonResponse({
                'error': 'User not found'
            }, status=404)
        
        # Get current roles
        current_roles = set(str(ur.role.id) for ur in user.user_roles.all())
        new_roles = set(role_ids)
        
        # Remove roles that are no longer assigned
        for role_id in current_roles - new_roles:
            try:
                role = Role.objects.get(id=role_id)
                RBACService.remove_role(user.id, role.name, request.user.id)
            except Role.DoesNotExist:
                continue
        
        # Add new roles
        for role_id in new_roles - current_roles:
            try:
                role = Role.objects.get(id=role_id)
                RBACService.assign_role(user.id, role.name, request.user.id)
            except Role.DoesNotExist:
                continue
        
        # Get updated user roles
        user_roles = RBACService.get_user_roles(user.id)
        
        return JsonResponse({
            'success': True,
            'message': 'User roles updated successfully',
            'roles': user_roles
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error updating user roles: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@admin_required
@require_http_methods(["GET"])
def get_user_permissions(request, user_id):
    """Get user permissions"""
    try:
        # Get user
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return JsonResponse({
                'error': 'User not found'
            }, status=404)
        
        permissions = RBACService.get_user_permissions(user.id)
        roles = RBACService.get_user_roles(user.id)
        
        return JsonResponse({
            'permissions': permissions,
            'roles': roles
        })
        
    except Exception as e:
        logger.error(f"Error fetching user permissions: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)


@csrf_exempt
@admin_required
@require_http_methods(["GET"])
def get_audit_logs(request):
    """Get RBAC audit logs"""
    try:
        from .rbac_models import RBACAuditLog
        
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 20))
        
        logs = RBACAuditLog.objects.all().select_related(
            'performed_by', 'target_user', 'target_role', 'target_permission'
        ).order_by('-created_at')
        
        paginator = Paginator(logs, limit)
        page_obj = paginator.get_page(page)
        
        logs_data = [
            {
                'id': str(log.id),
                'action': log.action,
                'performed_by': {
                    'id': str(log.performed_by.id),
                    'username': log.performed_by.username,
                    'email': log.performed_by.email,
                } if log.performed_by else None,
                'target_user': {
                    'id': str(log.target_user.id),
                    'username': log.target_user.username,
                    'email': log.target_user.email,
                } if log.target_user else None,
                'target_role': {
                    'id': str(log.target_role.id),
                    'name': log.target_role.name,
                } if log.target_role else None,
                'target_permission': {
                    'id': str(log.target_permission.id),
                    'name': log.target_permission.name,
                } if log.target_permission else None,
                'details': log.details,
                'ip_address': log.ip_address,
                'created_at': log.created_at,
            }
            for log in page_obj
        ]
        
        return JsonResponse({
            'logs': logs_data,
            'pagination': {
                'page': page,
                'limit': limit,
                'total': paginator.count,
                'pages': paginator.num_pages,
            }
        })
        
    except Exception as e:
        logger.error(f"Error fetching audit logs: {e}")
        return JsonResponse({
            'error': 'Internal server error'
        }, status=500)
