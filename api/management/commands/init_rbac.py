"""
Management command to initialize the RBAC system
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from api.rbac_utils import RBACService
from api.rbac_models import DefaultRoles


class Command(BaseCommand):
    help = 'Initialize the RBAC system with default roles and permissions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--create-super-admin',
            action='store_true',
            help='Create a super admin user after initializing RBAC',
        )
        parser.add_argument(
            '--username',
            type=str,
            help='Username for super admin (required with --create-super-admin)',
        )
        parser.add_argument(
            '--email',
            type=str,
            help='Email for super admin (required with --create-super-admin)',
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Password for super admin (required with --create-super-admin)',
        )

    def handle(self, *args, **options):
        self.stdout.write('Initializing RBAC system...')
        
        # Initialize RBAC
        success = RBACService.initialize_rbac()
        
        if success:
            self.stdout.write(
                self.style.SUCCESS('✓ RBAC system initialized successfully')
            )
        else:
            self.stdout.write(
                self.style.ERROR('✗ Failed to initialize RBAC system')
            )
            return
        
        # Create super admin if requested
        if options['create_super_admin']:
            username = options.get('username')
            email = options.get('email')
            password = options.get('password')
            
            if not all([username, email, password]):
                self.stdout.write(
                    self.style.ERROR('✗ Username, email, and password are required for super admin creation')
                )
                return
            
            try:
                # Create user
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )
                
                # Assign super admin role
                role_success = RBACService.assign_role(user.id, DefaultRoles.SUPER_ADMIN)
                
                if role_success:
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Super admin user "{username}" created successfully')
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR('✗ Failed to assign super admin role')
                    )
                    user.delete()
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Failed to create super admin: {e}')
                )
        
        # Display system status
        self.stdout.write('\nRBAC System Status:')
        self.stdout.write(f'  - Needs setup: {RBACService.needs_system_setup()}')
        
        from api.rbac_models import Role, Permission
        role_count = Role.objects.count()
        permission_count = Permission.objects.count()
        
        self.stdout.write(f'  - Roles: {role_count}')
        self.stdout.write(f'  - Permissions: {permission_count}')
        
        if role_count > 0:
            self.stdout.write('\nAvailable Roles:')
            for role in Role.objects.all():
                self.stdout.write(f'  - {role.name} ({role.description})')
        
        self.stdout.write(
            self.style.SUCCESS('\nRBAC initialization complete!')
        )
