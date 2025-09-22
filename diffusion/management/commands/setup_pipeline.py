"""
Django management command to setup diffusion pipelines
"""
import logging
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from diffusion.models import DiffusionPipeline
from models.models import AIModel

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Setup diffusion pipelines for the system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=2,
            help='Number of pipelines to create (default: 2)'
        )
        parser.add_argument(
            '--device',
            type=str,
            help='Device to use (auto, cuda, cpu)'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Recreate existing pipelines'
        )

    def handle(self, *args, **options):
        count = options['count']
        device = options['device'] or 'auto'
        force = options['force']

        if force:
            self.stdout.write('Removing existing pipelines...')
            DiffusionPipeline.objects.all().delete()

        # Get available models
        models = AIModel.objects.filter(is_active=True)
        if not models.exists():
            raise CommandError('No active models found. Run "python manage.py discover_models" first.')

        # Create pipelines
        created_count = 0
        for i in range(count):
            pipeline_name = f'Pipeline-{i+1}'
            
            if DiffusionPipeline.objects.filter(name=pipeline_name).exists():
                self.stdout.write(
                    self.style.WARNING(f'Pipeline {pipeline_name} already exists')
                )
                continue

            pipeline = DiffusionPipeline.objects.create(
                name=pipeline_name,
                device=device,
                status='idle',
                enable_waifu2x=settings.DREAMFAST['WAI2X_ENABLED']
            )

            self.stdout.write(
                self.style.SUCCESS(f'Created pipeline: {pipeline_name}')
            )
            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} pipelines')
        )

        # Show pipeline status
        pipelines = DiffusionPipeline.objects.all()
        self.stdout.write('\nPipeline Status:')
        for pipeline in pipelines:
            self.stdout.write(f'  {pipeline.name}: {pipeline.status} ({pipeline.device})')
