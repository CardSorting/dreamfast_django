"""
Processing services - Task management
"""
import asyncio
import logging
import time
import secrets
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from PIL import Image

from django.conf import settings
from django.utils import timezone
from celery import shared_task

from models.models import AIModel, ModelConfiguration
from processing.models import ProcessingTask, ProcessingQueue, ProcessingStats
from diffusion.services import DiffusionService
from diffusion.models import DiffusionPipeline, PipelineSession
from processing.waifu2x_service import Waifu2xService

logger = logging.getLogger(__name__)


class ProcessingService:
    """Main processing service for task management"""
    
    def __init__(self):
        self.active_pipelines = {}
        self.waifu2x_service = Waifu2xService()
        
        logger.info("🚀 Processing service initialized")
    
    async def create_task(self, **kwargs) -> ProcessingTask:
        """Create a new processing task"""
        task_id = self._generate_task_id()
        
        task = ProcessingTask.objects.create(
            task_id=task_id,
            user=kwargs.get('user'),
            prompt=kwargs.get('prompt', ''),
            negative_prompt=kwargs.get('negative_prompt', ''),
            width=kwargs.get('width', 512),
            height=kwargs.get('height', 512),
            num_inference_steps=kwargs.get('num_inference_steps', 20),
            guidance_scale=kwargs.get('guidance_scale', 7.0),
            seed=kwargs.get('seed'),
            scheduler=kwargs.get('scheduler', 'DPM++ 2M'),
            model=kwargs.get('model'),
            model_config=kwargs.get('model_config'),
            enable_waifu2x=kwargs.get('enable_waifu2x', True),
            waifu2x_method=kwargs.get('waifu2x_method', 'modern_ai'),
            waifu2x_scale=kwargs.get('waifu2x_scale', 2.0),
            waifu2x_noise_level=kwargs.get('waifu2x_noise_level', 1),
            waifu2x_style=kwargs.get('waifu2x_style', 'art'),
            waifu2x_tta=kwargs.get('waifu2x_tta', False),
        )
        
        # Add to queue
        ProcessingQueue.objects.create(
            task=task,
            priority=kwargs.get('priority', 'normal')
        )
        
        logger.info(f"📝 Created processing task: {task_id}")
        return task
    
    def _generate_task_id(self) -> str:
        """Generate a unique task ID"""
        return f"task_{uuid.uuid4().hex[:12]}"
    
    async def get_available_pipeline(self) -> Optional[DiffusionPipeline]:
        """Get an available pipeline for processing"""
        # Find idle pipelines
        available_pipelines = DiffusionPipeline.objects.filter(
            status='ready',
            is_loaded=True
        ).order_by('last_used_at')
        
        if available_pipelines.exists():
            return available_pipelines.first()
        
        # If no ready pipelines, find idle ones that can be loaded
        idle_pipelines = DiffusionPipeline.objects.filter(
            status='idle'
        ).order_by('last_used_at')
        
        if idle_pipelines.exists():
            return idle_pipelines.first()
        
        return None
    
    async def process_task(self, task: ProcessingTask) -> Dict[str, Any]:
        """Process a task using an available pipeline"""
        pipeline = await self.get_available_pipeline()
        if not pipeline:
            raise Exception("No available pipelines")
        
        # Create session
        session = PipelineSession.objects.create(
            pipeline=pipeline,
            session_id=f"session_{uuid.uuid4().hex[:8]}",
            current_task=task
        )
        
        try:
            # Update task status
            task.status = 'processing'
            task.started_at = timezone.now()
            task.save()
            
            # Get or create diffusion service
            if pipeline.id not in self.active_pipelines:
                self.active_pipelines[pipeline.id] = DiffusionService(pipeline)
            
            diffusion_service = self.active_pipelines[pipeline.id]
            
            # Load model if needed
            if task.model:
                load_result = await diffusion_service.load_model(task.model)
                logger.info(f"📊 Model loading result: {load_result}")
            
            # Generate image
            result = await diffusion_service.generate_image(
                prompt=task.prompt,
                negative_prompt=task.negative_prompt,
                width=task.width,
                height=task.height,
                num_inference_steps=task.num_inference_steps,
                guidance_scale=task.guidance_scale,
                seed=task.seed,
                scheduler=task.scheduler,
                enable_waifu2x=task.enable_waifu2x,
                waifu2x_method=task.waifu2x_method,
                waifu2x_scale=task.waifu2x_scale,
                waifu2x_noise_level=task.waifu2x_noise_level,
                waifu2x_style=task.waifu2x_style,
                waifu2x_tta=task.waifu2x_tta,
            )
            
            # Save image
            output_path = self._save_generated_image(result['image'], task.task_id)
            
            # Update task with results
            task.status = 'completed'
            task.completed_at = timezone.now()
            task.output_image_path = str(output_path)
            task.output_image_url = f"/media/generated/{output_path.name}"
            task.inference_time = result['inference_time']
            task.waifu2x_time = result['waifu2x_time']
            task.total_time = result['total_time']
            task.memory_usage_mb = result['memory_usage_mb']
            task.peak_memory_mb = result['peak_memory_mb']
            task.waifu2x_metadata = result.get('waifu2x_enhancement', {})
            task.save()
            
            # Update session
            session.tasks_completed += 1
            session.total_processing_time += result['total_time']
            session.memory_peak_mb = max(session.memory_peak_mb, result['peak_memory_mb'])
            session.save()
            
            logger.info(f"✅ Task completed successfully: {task.task_id}")
            
            return {
                "success": True,
                "task_id": task.task_id,
                "output_path": str(output_path),
                "output_url": task.output_image_url,
                "stats": {
                    "inference_time": result['inference_time'],
                    "waifu2x_time": result['waifu2x_time'],
                    "total_time": result['total_time'],
                    "memory_usage_mb": result['memory_usage_mb'],
                    "peak_memory_mb": result['peak_memory_mb'],
                },
                "parameters": result['parameters'],
                "waifu2x_info": result.get('waifu2x_enhancement'),
            }
            
        except Exception as e:
            logger.error(f"❌ Task failed: {e}")
            
            # Update task with error
            task.status = 'failed'
            task.completed_at = timezone.now()
            task.error_message = str(e)
            task.save()
            
            # Update session
            session.ended_at = timezone.now()
            session.save()
            
            raise
        finally:
            # End session
            if not session.ended_at:
                session.ended_at = timezone.now()
                session.is_active = False
                session.save()
    
    def _save_generated_image(self, image: Image.Image, task_id: str) -> Path:
        """Save generated image to disk"""
        output_dir = Path(settings.MEDIA_ROOT) / 'generated'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_path = output_dir / f"{task_id}.png"
        image.save(output_path, "PNG", optimize=True, compress_level=6)
        
        return output_path


# Celery tasks
@shared_task(bind=True)
def process_image_generation_task(self, task_id: str):
    """Celery task for image generation"""
    try:
        task = ProcessingTask.objects.get(task_id=task_id)
        service = ProcessingService()
        
        # Run async task
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        result = loop.run_until_complete(service.process_task(task))
        loop.close()
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Celery task failed: {e}")
        raise self.retry(exc=e, countdown=60, max_retries=3)