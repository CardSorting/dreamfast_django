"""
RBAC utility functions and services
"""
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from .rbac_models import (
    Permission, Role, RolePermission, UserRole, UserPermission, RBACAuditLog,
    Permissions, DefaultRoles, ROLE_PERMISSIONS
)
import logging

logger = logging.getLogger(__name__)


class RBACService:
    """Service class for RBAC operations"""
    
    @staticmethod
    def initialize_rbac():
        """Initialize the RBAC system with default roles and permissions"""
        try:
            with transaction.atomic():
                # Create default permissions
                for permission_name in Permissions.get_all_permissions():
                    resource, action = permission_name.split(':')
                    Permission.objects.get_or_create(
                        name=permission_name,
                        defaults={
                            'resource': resource,
                            'action': action,
                            'description': f"{action.title()} access for {resource}"
                        }
                    )
                
                # Create default roles
                for role_name in DefaultRoles.get_all_roles():
                    Role.objects.get_or_create(
                        name=role_name,
                        defaults={
                            'description': f"Default {role_name.replace('_', ' ')} role",
                            'is_system': True,
                            'color': '#3B82F6' if role_name != 'super_admin' else '#EF4444',
                            'icon': 'shield' if role_name != 'super_admin' else 'crown'
                        }
                    )
                
                # Assign permissions to roles
                for role_name, permission_names in ROLE_PERMISSIONS.items():
                    try:
                        role = Role.objects.get(name=role_name)
                        for permission_name in permission_names:
                            try:
                                permission = Permission.objects.get(name=permission_name)
                                RolePermission.objects.get_or_create(
                                    role=role,
                                    permission=permission
                                )
                            except Permission.DoesNotExist:
                                logger.warning(f"Permission {permission_name} not found")
                    except Role.DoesNotExist:
                        logger.warning(f"Role {role_name} not found")
                
                logger.info("RBAC system initialized successfully")
                return True
        except Exception as e:
            logger.error(f"Failed to initialize RBAC system: {e}")
            return False
    
    @staticmethod
    def get_user_permissions(user_id):
        """Get all permissions for a user (from roles and direct permissions)"""
        try:
            user = User.objects.get(id=user_id)
            
            # Get permissions from roles
            role_permissions = Permission.objects.filter(
                role_permissions__role__user_roles__user=user,
                role_permissions__role__user_roles__expires_at__isnull=True
            ).union(
                Permission.objects.filter(
                    role_permissions__role__user_roles__user=user,
                    role_permissions__role__user_roles__expires_at__gt=timezone.now()
                )
            )
            
            # Get direct permissions
            direct_permissions = Permission.objects.filter(
                rbac_user_permissions__user=user,
                rbac_user_permissions__expires_at__isnull=True
            ).union(
                Permission.objects.filter(
                    rbac_user_permissions__user=user,
                    rbac_user_permissions__expires_at__gt=timezone.now()
                )
            )
            
            # Combine and deduplicate
            all_permissions = role_permissions.union(direct_permissions)
            return [p.name for p in all_permissions]
        except User.DoesNotExist:
            return []
        except Exception as e:
            logger.error(f"Failed to get user permissions: {e}")
            return []
    
    @staticmethod
    def get_user_roles(user_id):
        """Get all roles for a user"""
        try:
            user = User.objects.get(id=user_id)
            user_roles = UserRole.objects.filter(
                user=user
            ).filter(
                models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=timezone.now())
            ).select_related('role')
            
            return [
                {
                    'id': str(ur.role.id),
                    'name': ur.role.name,
                    'description': ur.role.description,
                    'is_system': ur.role.is_system,
                    'assigned_at': ur.assigned_at,
                    'expires_at': ur.expires_at,
                    'assigned_by': ur.assigned_by.username if ur.assigned_by else None,
                }
                for ur in user_roles
            ]
        except User.DoesNotExist:
            return []
        except Exception as e:
            logger.error(f"Failed to get user roles: {e}")
            return []
    
    @staticmethod
    def has_permission(user_id, permission_name):
        """Check if user has a specific permission"""
        user_permissions = RBACService.get_user_permissions(user_id)
        return permission_name in user_permissions
    
    @staticmethod
    def has_any_permission(user_id, permission_names):
        """Check if user has any of the specified permissions"""
        user_permissions = RBACService.get_user_permissions(user_id)
        return any(perm in user_permissions for perm in permission_names)
    
    @staticmethod
    def has_all_permissions(user_id, permission_names):
        """Check if user has all of the specified permissions"""
        user_permissions = RBACService.get_user_permissions(user_id)
        return all(perm in user_permissions for perm in permission_names)
    
    @staticmethod
    def has_role(user_id, role_name):
        """Check if user has a specific role"""
        try:
            user = User.objects.get(id=user_id)
            return UserRole.objects.filter(
                user=user,
                role__name=role_name
            ).filter(
                models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=timezone.now())
            ).exists()
        except User.DoesNotExist:
            return False
        except Exception as e:
            logger.error(f"Failed to check user role: {e}")
            return False
    
    @staticmethod
    def is_admin(user_id):
        """Check if user has admin access"""
        return RBACService.has_permission(user_id, Permissions.ADMIN_ACCESS)
    
    @staticmethod
    def is_super_admin(user_id):
        """Check if user is super admin"""
        return RBACService.has_role(user_id, DefaultRoles.SUPER_ADMIN)
    
    @staticmethod
    def assign_role(user_id, role_name, assigned_by_id=None, expires_at=None, reason=""):
        """Assign a role to a user"""
        try:
            with transaction.atomic():
                user = User.objects.get(id=user_id)
                role = Role.objects.get(name=role_name)
                assigned_by = User.objects.get(id=assigned_by_id) if assigned_by_id else None
                
                # Check if user already has this role
                existing_role = UserRole.objects.filter(
                    user=user,
                    role=role
                ).first()
                
                if existing_role:
                    if existing_role.is_expired:
                        # Update expired role
                        existing_role.expires_at = expires_at
                        existing_role.assigned_by = assigned_by
                        existing_role.assignment_reason = reason
                        existing_role.assigned_at = timezone.now()
                        existing_role.save()
                    else:
                        return False  # User already has this role
                else:
                    # Create new role assignment
                    UserRole.objects.create(
                        user=user,
                        role=role,
                        assigned_by=assigned_by,
                        expires_at=expires_at,
                        assignment_reason=reason
                    )
                
                # Log the action
                RBACAuditLog.objects.create(
                    action='role_assigned',
                    performed_by=assigned_by,
                    target_user=user,
                    target_role=role,
                    details={
                        'role_name': role_name,
                        'expires_at': expires_at.isoformat() if expires_at else None,
                        'reason': reason
                    }
                )
                
                return True
        except (User.DoesNotExist, Role.DoesNotExist) as e:
            logger.error(f"Failed to assign role: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to assign role: {e}")
            return False
    
    @staticmethod
    def remove_role(user_id, role_name, removed_by_id=None):
        """Remove a role from a user"""
        try:
            with transaction.atomic():
                user = User.objects.get(id=user_id)
                role = Role.objects.get(name=role_name)
                removed_by = User.objects.get(id=removed_by_id) if removed_by_id else None
                
                # Find and delete the role assignment
                user_role = UserRole.objects.filter(
                    user=user,
                    role=role
                ).first()
                
                if user_role:
                    user_role.delete()
                    
                    # Log the action
                    RBACAuditLog.objects.create(
                        action='role_removed',
                        performed_by=removed_by,
                        target_user=user,
                        target_role=role,
                        details={'role_name': role_name}
                    )
                    
                    return True
                else:
                    return False  # User doesn't have this role
        except (User.DoesNotExist, Role.DoesNotExist) as e:
            logger.error(f"Failed to remove role: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to remove role: {e}")
            return False
    
    @staticmethod
    def grant_permission(user_id, permission_name, granted_by_id=None, expires_at=None, reason=""):
        """Grant a direct permission to a user"""
        try:
            with transaction.atomic():
                user = User.objects.get(id=user_id)
                permission = Permission.objects.get(name=permission_name)
                granted_by = User.objects.get(id=granted_by_id) if granted_by_id else None
                
                # Check if user already has this permission
                existing_permission = UserPermission.objects.filter(
                    user=user,
                    permission=permission
                ).first()
                
                if existing_permission:
                    if existing_permission.is_expired:
                        # Update expired permission
                        existing_permission.expires_at = expires_at
                        existing_permission.granted_by = granted_by
                        existing_permission.reason = reason
                        existing_permission.granted_at = timezone.now()
                        existing_permission.save()
                    else:
                        return False  # User already has this permission
                else:
                    # Create new permission grant
                    UserPermission.objects.create(
                        user=user,
                        permission=permission,
                        granted_by=granted_by,
                        expires_at=expires_at,
                        reason=reason
                    )
                
                # Log the action
                RBACAuditLog.objects.create(
                    action='permission_granted',
                    performed_by=granted_by,
                    target_user=user,
                    target_permission=permission,
                    details={
                        'permission_name': permission_name,
                        'expires_at': expires_at.isoformat() if expires_at else None,
                        'reason': reason
                    }
                )
                
                return True
        except (User.DoesNotExist, Permission.DoesNotExist) as e:
            logger.error(f"Failed to grant permission: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to grant permission: {e}")
            return False
    
    @staticmethod
    def revoke_permission(user_id, permission_name, revoked_by_id=None):
        """Revoke a direct permission from a user"""
        try:
            with transaction.atomic():
                user = User.objects.get(id=user_id)
                permission = Permission.objects.get(name=permission_name)
                revoked_by = User.objects.get(id=revoked_by_id) if revoked_by_id else None
                
                # Find and delete the permission grant
                user_permission = UserPermission.objects.filter(
                    user=user,
                    permission=permission
                ).first()
                
                if user_permission:
                    user_permission.delete()
                    
                    # Log the action
                    RBACAuditLog.objects.create(
                        action='permission_revoked',
                        performed_by=revoked_by,
                        target_user=user,
                        target_permission=permission,
                        details={'permission_name': permission_name}
                    )
                    
                    return True
                else:
                    return False  # User doesn't have this permission
        except (User.DoesNotExist, Permission.DoesNotExist) as e:
            logger.error(f"Failed to revoke permission: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to revoke permission: {e}")
            return False
    
    @staticmethod
    def needs_system_setup():
        """Check if system needs setup (no super admin exists)"""
        try:
            # Check if super admin role exists
            super_admin_role = Role.objects.filter(name=DefaultRoles.SUPER_ADMIN).first()
            if not super_admin_role:
                return True
            
            # Check if any users have super admin role
            super_admin_users = UserRole.objects.filter(
                role=super_admin_role
            ).filter(
                models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=timezone.now())
            )
            
            return super_admin_users.count() == 0
        except Exception as e:
            logger.error(f"Failed to check system setup status: {e}")
            return True
    
    @staticmethod
    def get_all_roles():
        """Get all roles with their details"""
        roles = Role.objects.all().prefetch_related('role_permissions__permission')
        return [
            {
                'id': str(role.id),
                'name': role.name,
                'description': role.description,
                'is_system': role.is_system,
                'color': role.color,
                'icon': role.icon,
                'user_count': role.user_count,
                'permission_count': role.permission_count,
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
            for role in roles
        ]
    
    @staticmethod
    def get_all_permissions():
        """Get all permissions"""
        permissions = Permission.objects.all()
        return [
            {
                'id': str(perm.id),
                'name': perm.name,
                'resource': perm.resource,
                'action': perm.action,
                'description': perm.description,
                'created_at': perm.created_at,
                'updated_at': perm.updated_at,
            }
            for perm in permissions
        ]


# Import models for Q objects
from django.db import models
