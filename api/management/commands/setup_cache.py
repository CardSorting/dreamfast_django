"""
Management command to set up database cache table.
Run this after switching from Redis to database cache backend.
"""
from django.core.management.base import BaseCommand
from django.core.cache import cache
from django.core.management import call_command


class Command(BaseCommand):
    help = 'Set up database cache table for Django cache backend'

    def handle(self, *args, **options):
        self.stdout.write('Setting up database cache table...')
        
        # Create the cache table
        call_command('createcachetable', 'cache_table', verbosity=1)
        
        # Test the cache
        try:
            cache.set('test_key', 'test_value', 30)
            test_value = cache.get('test_key')
            if test_value == 'test_value':
                self.stdout.write(
                    self.style.SUCCESS('✓ Database cache is working correctly')
                )
                cache.delete('test_key')
            else:
                self.stdout.write(
                    self.style.ERROR('✗ Database cache test failed')
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Database cache test failed: {e}')
            )
        
        self.stdout.write(
            self.style.SUCCESS('Database cache setup complete!')
        )
