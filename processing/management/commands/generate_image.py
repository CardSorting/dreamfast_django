"""
Django management command for image generation
Compatible with the original CLI tool interface
"""
import json
import logging
import asyncio
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.contrib.auth.models import User

from models.models import AIModel
from processing.services import ProcessingService
from processing.models import ProcessingTask

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Generate images using DreamFast pipeline (CLI-compatible)'

    def add_arguments(self, parser):
        # Model selection
        model_group = parser.add_mutually_exclusive_group()
        model_group.add_argument(
            '--model-name',
            help='Name of model to use (from model directory)'
        )
        model_group.add_argument(
            '--model-path',
            help='Full path to the model file'
        )

        # Special commands
        parser.add_argument(
            '--list-models',
            action='store_true',
            help='List all available models and exit'
        )

        # Generation parameters
        parser.add_argument('--prompt', help='Text prompt for generation')
        parser.add_argument('--negative-prompt', help='Negative prompt')
        parser.add_argument('--output', help='Output image path')
        parser.add_argument('--width', type=int, default=512, help='Image width')
        parser.add_argument('--height', type=int, default=512, help='Image height')
        parser.add_argument('--steps', type=int, default=20, help='Inference steps')
        parser.add_argument('--cfg-scale', type=float, default=7.0, help='CFG scale')
        parser.add_argument('--seed', type=int, help='Random seed')
        parser.add_argument('--scheduler', default='DPM++ 2M', help='Sampling scheduler')
        parser.add_argument('--device', help='Device to use (cuda/cpu)')

        # LoRA options
        parser.add_argument(
            '--lora-scale',
            type=float,
            help='LoRA scale for SDXL models (range: -3 to 3)'
        )

        # Waifu2x enhancement options
        parser.add_argument(
            '--enable-waifu2x',
            action='store_true',
            default=True,
            help='Enable waifu2x enhancement'
        )
        parser.add_argument(
            '--disable-waifu2x',
            action='store_true',
            help='Disable waifu2x enhancement'
        )
        parser.add_argument(
            '--waifu2x-method',
            default='modern_ai',
            choices=['modern_ai', 'edge_directed', 'texture_synthesis', 'hybrid'],
            help='Waifu2x processing method'
        )
        parser.add_argument(
            '--waifu2x-noise-level',
            type=int,
            default=1,
            choices=[0, 1, 2, 3],
            help='Waifu2x noise reduction level'
        )
        parser.add_argument(
            '--waifu2x-scale',
            type=float,
            default=2.0,
            help='Waifu2x scale factor'
        )
        parser.add_argument(
            '--waifu2x-style',
            default='art',
            choices=['art', 'photo', 'face'],
            help='Waifu2x style'
        )
        parser.add_argument(
            '--waifu2x-tta',
            action='store_true',
            help='Enable waifu2x TTA'
        )

        # User options
        parser.add_argument(
            '--user',
            type=str,
            help='Username to run as (default: system user)'
        )

    def handle(self, *args, **options):
        try:
            # Handle list models command
            if options['list_models']:
                self._list_models()
                return

            # Validate required arguments for generation
            if not options['prompt']:
                self.stdout.write(
                    self.style.ERROR('Missing required argument: --prompt')
                )
                return

            if not options['output']:
                self.stdout.write(
                    self.style.ERROR('Missing required argument: --output')
                )
                return

            # Get or create user
            user = self._get_user(options.get('user'))

            # Determine model to use
            model = self._get_model(options)

            # Handle waifu2x options
            enable_waifu2x = options['enable_waifu2x'] and not options['disable_waifu2x']

            self.stdout.write(
                self.style.SUCCESS('🎯 Starting DreamFast Pipeline')
            )
            self.stdout.write(f'📝 Prompt: {options["prompt"]}')
            self.stdout.write(f'🎯 Model: {model.name}')
            self.stdout.write(f'📐 Size: {options["width"]}x{options["height"]}')

            # Create and process task
            result = asyncio.run(self._generate_image(
                user=user,
                model=model,
                options=options,
                enable_waifu2x=enable_waifu2x
            ))

            # Save image
            from pathlib import Path
            output_path = Path(options['output'])
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Save with high quality
            result['image'].save(
                output_path,
                format='PNG',
                optimize=True,
                compress_level=6
            )

            self.stdout.write(
                self.style.SUCCESS(f'💾 Image saved to: {output_path}')
            )

            # Prepare final result
            final_result = {
                'success': True,
                'output_path': str(output_path),
                'stats': {
                    'inference_time': result['inference_time'],
                    'waifu2x_time': result.get('waifu2x_time', 0),
                    'total_time': result['total_time'],
                    'memory_usage_mb': result['memory_usage_mb'],
                    'peak_memory_mb': result['peak_memory_mb'],
                },
                'params': result['parameters'],
                'waifu2x_info': result.get('waifu2x_enhancement'),
            }

            self.stdout.write(
                self.style.SUCCESS('🎉 Generation completed successfully!')
            )
            self.stdout.write(f'📊 Total time: {final_result["stats"]["total_time"]:.3f}s')
            self.stdout.write(f'📊 Memory usage: {final_result["stats"]["memory_usage_mb"]:.2f}MB')

            # Output result for JSON integration
            self.stdout.write('RESULT:', json.dumps(final_result))

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'💥 Pipeline failed: {e}')
            )
            error = {
                'success': False,
                'error': str(e),
            }
            self.stdout.write('RESULT:', json.dumps(error))

    def _list_models(self):
        """List available models"""
        models = AIModel.objects.filter(is_active=True)
        
        models_data = {}
        for model in models:
            models_data[model.name] = {
                'name': model.name,
                'path': model.file_path,
                'size_gb': model.file_size_gb,
                'architecture': model.architecture.name,
                'is_fallback': model.is_fallback,
                'recommended_resolutions': model.recommended_resolutions,
                'recommended_cfg': model.recommended_cfg,
                'recommended_steps': model.recommended_steps,
                'recommended_samplers': model.recommended_samplers,
            }
            
            if model.architecture.name == 'vpred':
                models_data[model.name]['prediction_type'] = model.prediction_type
                models_data[model.name]['default_prompts'] = model.default_prompts

        result = {
            'success': True,
            'command': 'list_models',
            'models': {
                'available_models': models_data,
                'model_count': len(models_data),
                'model_directory': settings.DREAMFAST['MODEL_BASE_PATH'],
                'architectures': ['sd15', 'sdxl', 'vpred']
            }
        }
        
        self.stdout.write('RESULT:', json.dumps(result))

    def _get_user(self, username):
        """Get or create user"""
        if username:
            try:
                return User.objects.get(username=username)
            except User.DoesNotExist:
                raise CommandError(f'User not found: {username}')
        else:
            # Use system user or create one
            user, created = User.objects.get_or_create(
                username='system',
                defaults={
                    'email': 'system@dreamfast.ai',
                    'is_active': True,
                }
            )
            return user

    def _get_model(self, options):
        """Get model based on options"""
        if options['model_name']:
            try:
                return AIModel.objects.get(name=options['model_name'], is_active=True)
            except AIModel.DoesNotExist:
                raise CommandError(f'Model not found: {options["model_name"]}')
        elif options['model_path']:
            try:
                return AIModel.objects.get(file_path=options['model_path'], is_active=True)
            except AIModel.DoesNotExist:
                raise CommandError(f'Model not found: {options["model_path"]}')
        else:
            # Use fallback model
            model = AIModel.objects.filter(is_fallback=True, is_active=True).first()
            if not model:
                model = AIModel.objects.filter(is_active=True).first()
            if not model:
                raise CommandError('No models available')
            return model

    async def _generate_image(self, user, model, options, enable_waifu2x):
        """Generate image using the processing service"""
        service = ProcessingService()
        
        # Create task
        task = await service.create_task(
            user=user,
            prompt=options['prompt'],
            negative_prompt=options.get('negative_prompt', ''),
            width=options['width'],
            height=options['height'],
            num_inference_steps=options['steps'],
            guidance_scale=options['cfg_scale'],
            seed=options.get('seed'),
            scheduler=options['scheduler'],
            model=model,
            enable_waifu2x=enable_waifu2x,
            waifu2x_method=options['waifu2x_method'],
            waifu2x_scale=options['waifu2x_scale'],
            waifu2x_noise_level=options['waifu2x_noise_level'],
            waifu2x_style=options['waifu2x_style'],
            waifu2x_tta=options['waifu2x_tta'],
        )
        
        # Process task
        result = await service.process_task(task)
        return result
