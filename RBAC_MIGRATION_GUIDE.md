# RBAC Migration Guide

This guide explains how to migrate the complex RBAC (Role-Based Access Control) system from the Next.js frontend to the Django backend while keeping the Next.js admin panel for UI management.

## Overview

The migration maintains the existing Next.js admin interface while moving all RBAC logic to Django:

- **Frontend (Next.js)**: Keeps the beautiful admin UI for role and user management
- **Backend (Django)**: Handles all RBAC logic, permissions, and data storage
- **API Integration**: Next.js admin panel calls Django RBAC APIs

## Architecture

```
┌─────────────────┐    API Calls    ┌─────────────────┐
│   Next.js       │ ──────────────► │   Django        │
│   Admin Panel   │                 │   RBAC Backend  │
│   (UI Only)     │ ◄────────────── │   (Logic + DB)  │
└─────────────────┘                 └─────────────────┘
```

## Setup Instructions

### 1. Django Backend Setup

#### Install Dependencies
```bash
cd /Users/bozoegg/Desktop/dreamfast_django
pip install -r requirements.txt
```

#### Create and Run Migrations
```bash
# Create migrations for RBAC models
python manage.py makemigrations api

# Apply migrations
python manage.py migrate
```

#### Initialize RBAC System
```bash
# Initialize with default roles and permissions
python manage.py init_rbac

# Or create with super admin user
python manage.py init_rbac --create-super-admin --username admin --email admin@example.com --password admin123
```

#### Set up Database Cache
```bash
# Create cache table for Django cache backend
python manage.py setup_cache
```

### 2. Start Django Backend
```bash
# Start Django development server
python manage.py runserver 8000

# In another terminal, start Celery worker
celery -A dreamfast_django worker --loglevel=info

# In another terminal, start Celery beat
celery -A dreamfast_django beat --loglevel=info
```

### 3. Next.js Frontend Configuration

#### Update API Base URL
In your Next.js project (`/Users/bozoegg/Desktop/dreamappscloud`), update the API base URL to point to Django:

```typescript
// lib/config.ts or similar
export const API_BASE_URL = 'http://localhost:8000/api'
```

#### Update API Calls
Replace the existing RBAC API calls in your Next.js admin components to call Django endpoints:

**Before (local database):**
```typescript
const response = await fetch('/api/admin/roles')
```

**After (Django backend):**
```typescript
const response = await fetch('http://localhost:8000/api/admin/roles/')
```

## API Endpoints

### Authentication & Setup
- `GET /api/auth/check-admin-access/` - Check if user has admin access
- `GET /api/admin/setup/check/` - Check if system needs setup
- `POST /api/admin/setup/create-super-admin/` - Create initial super admin

### Roles Management
- `GET /api/admin/roles/` - Get all roles with permissions
- `POST /api/admin/roles/` - Create new role
- `PUT /api/admin/roles/{id}/` - Update role
- `DELETE /api/admin/roles/{id}/` - Delete role

### Users Management
- `GET /api/admin/users/` - Get all users (paginated)
- `PUT /api/admin/users/{id}/roles/` - Update user roles
- `GET /api/admin/users/{id}/permissions/` - Get user permissions

### Audit Logs
- `GET /api/admin/audit-logs/` - Get RBAC audit logs

## Permission System

### Available Permissions
The system includes comprehensive permissions for:

- **User Management**: `users:create`, `users:read`, `users:update`, `users:delete`, `users:manage`
- **Role Management**: `roles:create`, `roles:read`, `roles:update`, `roles:delete`, `roles:manage`
- **AI Models**: `models:create`, `models:read`, `models:update`, `models:delete`, `models:manage`, `models:moderate`
- **Categories**: `categories:create`, `categories:read`, `categories:update`, `categories:delete`, `categories:manage`
- **System**: `system:read`, `system:manage`, `system:analytics`, `system:logs`
- **Content**: `content:moderate`, `content:review`, `content:approve`, `content:reject`
- **Admin**: `admin:access`, `admin:dashboard`

### Default Roles
- **Super Admin**: Full system access
- **Admin**: Limited admin access, content management
- **Moderator**: Content moderation, limited admin access
- **User**: Basic user permissions (no admin access)

## Django Admin Interface

Access the Django admin at `http://localhost:8000/admin/` for backend RBAC management:

- **Permissions**: Manage system permissions
- **Roles**: Manage user roles and their permissions
- **User Roles**: View and manage user role assignments
- **User Permissions**: Manage direct user permissions
- **RBAC Audit Logs**: View all RBAC-related actions

## Usage Examples

### Protecting Django Views
```python
from api.rbac_decorators import rbac_required, admin_required

@rbac_required('models:manage')
def manage_models_view(request):
    # Only users with models:manage permission can access
    pass

@admin_required
def admin_dashboard_view(request):
    # Only admin users can access
    pass
```

### Class-Based Views
```python
from api.rbac_decorators import RBACRequiredMixin

class ModelManagementView(RBACRequiredMixin, View):
    required_permission = 'models:manage'
    
    def get(self, request):
        # Only users with models:manage permission can access
        pass
```

### Checking Permissions in Templates
```html
{% if is_admin %}
    <a href="/admin/">Admin Panel</a>
{% endif %}

{% if 'models:create' in user_permissions %}
    <button>Create Model</button>
{% endif %}
```

## Migration Checklist

### Django Backend
- [ ] Install dependencies
- [ ] Create and run migrations
- [ ] Initialize RBAC system
- [ ] Create super admin user
- [ ] Start Django server
- [ ] Start Celery workers
- [ ] Test API endpoints

### Next.js Frontend
- [ ] Update API base URL
- [ ] Update role management API calls
- [ ] Update user management API calls
- [ ] Update permission checking logic
- [ ] Test admin panel functionality
- [ ] Update authentication flow

### Testing
- [ ] Test role creation and management
- [ ] Test user role assignments
- [ ] Test permission checking
- [ ] Test admin access control
- [ ] Test audit logging
- [ ] Test API authentication

## Troubleshooting

### Common Issues

1. **Migration Errors**
   ```bash
   # Reset migrations if needed
   python manage.py migrate api zero
   python manage.py makemigrations api
   python manage.py migrate
   ```

2. **Permission Denied Errors**
   - Check if user has correct roles assigned
   - Verify permissions are properly configured
   - Check Django admin for role assignments

3. **API Connection Issues**
   - Verify Django server is running on port 8000
   - Check CORS settings in Django
   - Verify API endpoint URLs

4. **Authentication Issues**
   - Ensure user is logged in to Next.js
   - Check API key authentication
   - Verify session authentication

### Debug Commands
```bash
# Check RBAC system status
python manage.py shell
>>> from api.rbac_utils import RBACService
>>> RBACService.needs_system_setup()

# Check user permissions
>>> RBACService.get_user_permissions(user_id)

# Check user roles
>>> RBACService.get_user_roles(user_id)
```

## Benefits of This Architecture

1. **Separation of Concerns**: UI logic in Next.js, business logic in Django
2. **Scalability**: Django backend can handle complex RBAC operations
3. **Maintainability**: Clear separation between frontend and backend
4. **Flexibility**: Easy to extend permissions and roles
5. **Audit Trail**: Complete logging of all RBAC operations
6. **Performance**: Efficient database queries and caching
7. **Security**: Centralized permission checking and validation

## Next Steps

1. **Complete Migration**: Update all Next.js API calls to use Django endpoints
2. **Testing**: Comprehensive testing of all RBAC functionality
3. **Documentation**: Update user documentation for new admin interface
4. **Monitoring**: Set up monitoring for RBAC operations
5. **Backup**: Regular backups of RBAC data
6. **Performance**: Monitor and optimize RBAC queries

This migration provides a robust, scalable RBAC system while maintaining the excellent user experience of the Next.js admin interface.
