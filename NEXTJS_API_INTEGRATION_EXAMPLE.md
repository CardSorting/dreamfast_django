# Next.js API Integration Example

This document shows how to update your Next.js admin panel to use the Django RBAC APIs instead of the local database.

## Configuration

### 1. Update API Configuration

Create or update your API configuration file:

```typescript
// lib/config.ts
export const API_CONFIG = {
  DJANGO_BASE_URL: process.env.NEXT_PUBLIC_DJANGO_URL || 'http://localhost:8000',
  API_BASE_URL: `${process.env.NEXT_PUBLIC_DJANGO_URL || 'http://localhost:8000'}/api`,
}

// Helper function for API calls
export async function djangoApiCall(endpoint: string, options: RequestInit = {}) {
  const url = `${API_CONFIG.API_BASE_URL}${endpoint}`
  
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: 'Unknown error' }))
    throw new Error(error.error || `HTTP ${response.status}`)
  }
  
  return response.json()
}
```

### 2. Update Authentication Check

Replace the existing admin access check:

```typescript
// lib/useAdminAccess.ts (updated)
'use client'

import { useState, useEffect, useRef } from 'react'
import { useSession } from './useSession'
import { djangoApiCall } from './config'

interface AdminAccessResponse {
  hasAdminAccess: boolean
  userId?: string
  userEmail?: string
  username?: string
  error?: string
}

export function useAdminAccess() {
  const { session, status } = useSession()
  const [hasAdminAccess, setHasAdminAccess] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const hasCheckedRef = useRef(false)
  const userIdRef = useRef<string | null>(null)

  useEffect(() => {
    const checkAdminAccess = async () => {
      if (status === 'loading') {
        return
      }

      if (!session?.user) {
        setHasAdminAccess(false)
        setIsLoading(false)
        hasCheckedRef.current = false
        userIdRef.current = null
        return
      }

      // Only check if we haven't checked for this user yet
      const currentUserId = session.user.id
      if (hasCheckedRef.current && userIdRef.current === currentUserId) {
        return
      }

      try {
        setIsLoading(true)
        setError(null)
        
        // Call Django API instead of local API
        const data: AdminAccessResponse = await djangoApiCall('/auth/check-admin-access/')

        setHasAdminAccess(data.hasAdminAccess)
        hasCheckedRef.current = true
        userIdRef.current = currentUserId
      } catch (err: any) {
        console.error('Error checking admin access:', err)
        setError(err.message || 'Network error')
        setHasAdminAccess(false)
      } finally {
        setIsLoading(false)
      }
    }

    checkAdminAccess()
  }, [session?.user?.id, status])

  return {
    hasAdminAccess,
    isLoading,
    error,
    isAuthenticated: !!session?.user
  }
}
```

### 3. Update Role Management

Replace the role management API calls:

```typescript
// components/admin/RoleManagement.tsx (updated sections)

// Replace the fetchRoles function
const fetchRoles = async () => {
  try {
    setLoading(true)
    // Call Django API instead of local API
    const data = await djangoApiCall('/admin/roles/')
    setRoles(data.roles)
    setAvailablePermissions(data.availablePermissions)
  } catch (error: any) {
    console.error('Error fetching roles:', error)
    alert(error.message || 'Failed to fetch roles')
  } finally {
    setLoading(false)
  }
}

// Replace the handleDeleteRole function
const handleDeleteRole = async (roleId: string, roleName: string) => {
  if (!permissions.canDeleteRoles) return
  
  if (!confirm(`Are you sure you want to delete the role "${roleName}"? This action cannot be undone.`)) {
    return
  }

  try {
    setActionLoading(roleId)
    // Call Django API instead of local API
    await djangoApiCall(`/admin/roles/${roleId}/`, {
      method: 'DELETE',
    })

    // Refresh roles list
    fetchRoles()
  } catch (error: any) {
    console.error('Error deleting role:', error)
    alert(error.message || 'Failed to delete role')
  } finally {
    setActionLoading(null)
  }
}
```

### 4. Update User Management

Replace the user management API calls:

```typescript
// components/admin/UserManagement.tsx (updated sections)

// Replace the fetchUsers function
const fetchUsers = async (page = 1, search = '') => {
  try {
    setLoading(true)
    const params = new URLSearchParams({
      page: page.toString(),
      limit: '10',
      search,
    })

    // Call Django API instead of local API
    const data = await djangoApiCall(`/admin/users/?${params}`)
    setUsers(data.users)
    setTotalPages(data.pagination.pages)
    setTotalUsers(data.pagination.total)
  } catch (error: any) {
    console.error('Error fetching users:', error)
    alert(error.message || 'Failed to fetch users')
  } finally {
    setLoading(false)
  }
}

// Replace the handleDeleteUser function
const handleDeleteUser = async (userId: string) => {
  if (!permissions.canDeleteUsers) return
  
  if (!confirm('Are you sure you want to delete this user? This action cannot be undone.')) {
    return
  }

  try {
    setActionLoading(userId)
    // Call Django API instead of local API
    await djangoApiCall(`/admin/users/${userId}/`, {
      method: 'DELETE',
    })

    // Refresh users list
    fetchUsers(currentPage, searchTerm)
  } catch (error: any) {
    console.error('Error deleting user:', error)
    alert(error.message || 'Failed to delete user')
  } finally {
    setActionLoading(null)
  }
}
```

### 5. Update System Setup Check

Replace the system setup check:

```typescript
// app/admin-setup/page.tsx (updated sections)

const checkSystemSetup = async () => {
  try {
    setLoading(true)
    // Call Django API instead of local API
    const data = await djangoApiCall('/admin/setup/check/')
    setNeedsSetup(data.needsSetup)
  } catch (error: any) {
    console.error('Error checking system setup:', error)
    setError(error.message || 'Failed to check system setup')
  } finally {
    setLoading(false)
  }
}

const createSuperAdmin = async (formData: any) => {
  try {
    setSubmitting(true)
    // Call Django API instead of local API
    const data = await djangoApiCall('/admin/setup/create-super-admin/', {
      method: 'POST',
      body: JSON.stringify(formData),
    })

    if (data.success) {
      alert('Super admin created successfully!')
      router.push('/admin')
    }
  } catch (error: any) {
    console.error('Error creating super admin:', error)
    alert(error.message || 'Failed to create super admin')
  } finally {
    setSubmitting(false)
  }
}
```

## Environment Variables

Add these to your Next.js `.env.local` file:

```env
# Django Backend URL
NEXT_PUBLIC_DJANGO_URL=http://localhost:8000

# Optional: API timeout
NEXT_PUBLIC_API_TIMEOUT=30000
```

## Error Handling

Update your error handling to work with Django API responses:

```typescript
// lib/api-utils.ts
export class DjangoAPIError extends Error {
  constructor(
    message: string,
    public status: number,
    public details?: any
  ) {
    super(message)
    this.name = 'DjangoAPIError'
  }
}

export async function handleDjangoResponse(response: Response) {
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ error: 'Unknown error' }))
    throw new DjangoAPIError(
      errorData.error || `HTTP ${response.status}`,
      response.status,
      errorData
    )
  }
  
  return response.json()
}
```

## Testing the Integration

1. **Start Django Backend**:
   ```bash
   cd /Users/bozoegg/Desktop/dreamfast_django
   python manage.py runserver 8000
   ```

2. **Start Next.js Frontend**:
   ```bash
   cd /Users/bozoegg/Desktop/dreamappscloud
   npm run dev
   ```

3. **Test Admin Access**:
   - Visit `http://localhost:3000/admin`
   - Check if admin access is properly detected
   - Test role and user management

4. **Verify API Calls**:
   - Open browser developer tools
   - Check Network tab for API calls to Django
   - Verify responses are coming from `localhost:8000`

## Migration Checklist

- [ ] Update API configuration
- [ ] Replace admin access check
- [ ] Update role management API calls
- [ ] Update user management API calls
- [ ] Update system setup API calls
- [ ] Add environment variables
- [ ] Test all admin functionality
- [ ] Verify error handling
- [ ] Check authentication flow
- [ ] Test permission checking

This integration maintains your beautiful Next.js admin interface while leveraging Django's robust RBAC backend system.
