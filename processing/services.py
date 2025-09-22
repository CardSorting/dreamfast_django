"""
Processing services - Task management and waifu2x processing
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

logger = logging.getLogger(__name__)


class Waifu2xService:
    """Waifu2x processing service - Adapted from modern_waifu2x_processor.py"""
    
    def __init__(self):
        self.is_available = True
        self.temp_dir = None
        
        # Initialize modern super-resolution models
        self.realesrgan_upsampler = None
        self.gfpgan_enhancer = None
        
        self._initialize_models()
        
        logger.info("✅ Waifu2x service initialized")
    
    def _initialize_models(self):
        """Initialize modern super-resolution models"""
        try:
            from realesrgan import RealESRGANer
            from basicsr.archs.rrdbnet_arch import RRDBNet
            
            # Initialize Real-ESRGAN for general upscaling
            model = RRDBNet(num_in_ch=3, num_out_ch=3, num_feat=64, num_block=23, num_grow_ch=32, scale=4)
            self.realesrgan_upsampler = RealESRGANer(
                scale=4,
                model_path='https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth',
                model=model,
                tile=0,
                tile_pad=10,
                pre_pad=0,
                half=False,
                device='cpu'  # Use CPU for now, can be made configurable
            )
            logger.info("✅ Real-ESRGAN model initialized")
        except ImportError:
            logger.warning("⚠️  Real-ESRGAN not available")
            self.realesrgan_upsampler = None
        except Exception as e:
            logger.warning(f"⚠️  Failed to initialize Real-ESRGAN: {e}")
            self.realesrgan_upsampler = None
        
        try:
            from gfpgan import GFPGANer
            
            # Initialize GFPGAN for face enhancement
            self.gfpgan_enhancer = GFPGANer(
                model_path='https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.3.pth',
                upscale=2,
                arch='clean',
                channel_multiplier=2,
                bg_upsampler=None
            )
            logger.info("✅ GFPGAN model initialized")
        except ImportError:
            logger.warning("⚠️  GFPGAN not available")
            self.gfpgan_enhancer = None
        except Exception as e:
            logger.warning(f"⚠️  Failed to initialize GFPGAN: {e}")
            self.gfpgan_enhancer = None
    
    async def enhance_image(
        self,
        input_image: Image.Image,
        method: str = "modern_ai",
        noise_level: int = 1,
        scale: float = 2.0,
        style: str = "art",
        tta: bool = False,
        timeout: int = 120
    ) -> Tuple[Optional[Image.Image], Dict[str, Any]]:
        """
        Enhance an image using modern waifu2x techniques
        """
        if not settings.DREAMFAST['WAI2X_ENABLED']:
            return input_image, {"method": "fallback", "reason": "waifu2x_disabled"}
        
        start_time = time.time()
        
        try:
            logger.info(f"🎨 Enhancing image with waifu2x ({method}, scale={scale}, noise={noise_level})")
            
            # Convert PIL to numpy array
            import numpy as np
            img_array = np.array(input_image)
            if img_array.dtype != np.uint8:
                img_array = (img_array * 255).astype(np.uint8)
            
            processed_array = img_array.copy()
            
            # Apply advanced denoising if requested
            if method in ["modern_ai", "edge_directed", "texture_synthesis", "hybrid"]:
                processed_array = self._apply_modern_denoising(processed_array, noise_level, style)
            
            # Apply modern upscaling
            if method == "modern_ai":
                processed_array = self._apply_ai_upscaling(processed_array, scale, style)
            elif method == "edge_directed":
                processed_array = self._apply_edge_directed_upscaling(processed_array, scale, style)
            elif method == "texture_synthesis":
                processed_array = self._apply_texture_synthesis_upscaling(processed_array, scale, style)
            elif method == "hybrid":
                processed_array = self._apply_hybrid_upscaling(processed_array, scale, style)
            else:
                processed_array = self._apply_modern_interpolation(processed_array, scale, style)
            
            # Apply TTA if requested
            if tta and scale > 1.0:
                processed_array = self._apply_modern_tta(processed_array, scale, style)
            
            # Convert back to PIL Image
            if len(processed_array.shape) == 3:
                processed_image = Image.fromarray(processed_array)
            else:
                processed_image = Image.fromarray(processed_array, mode='L')
            
            processing_time = time.time() - start_time
            
            logger.info(f"✅ Waifu2x enhancement completed in {processing_time:.3f}s")
            
            return processed_image, {
                "method": "modern_waifu2x",
                "waifu2x_method": method,
                "noise_level": noise_level,
                "scale": scale,
                "style": style,
                "tta": tta,
                "processing_time": processing_time,
                "enhancement_applied": True,
                "ai_models_used": {
                    "realesrgan": self.realesrgan_upsampler is not None,
                    "gfpgan": self.gfpgan_enhancer is not None
                }
            }
            
        except Exception as e:
            logger.error(f"❌ Waifu2x enhancement failed: {e}")
            processing_time = time.time() - start_time
            return input_image, {
                "method": "fallback",
                "reason": f"waifu2x_exception: {str(e)}",
                "processing_time": processing_time,
                "enhancement_applied": False
            }
    
    def _apply_modern_denoising(self, img_array, noise_level: int, style: str):
        """Apply advanced denoising techniques"""
        try:
            import cv2
            
            if style == "face" and self.gfpgan_enhancer:
                return self._apply_gfpgan_denoising(img_array, noise_level)
            elif style == "art":
                return self._apply_advanced_bilateral_denoising(img_array, noise_level)
            else:
                return self._apply_adaptive_nlm_denoising(img_array, noise_level)
        except Exception as e:
            logger.warning(f"⚠️  Modern denoising failed: {e}")
            return img_array
    
    def _apply_gfpgan_denoising(self, img_array, noise_level: int):
        """Apply GFPGAN for face-specific enhancement"""
        try:
            if self.gfpgan_enhancer is None:
                return img_array
            
            _, _, enhanced_img = self.gfpgan_enhancer.enhance(
                img_array,
                has_aligned=False,
                only_center_face=False,
                paste_back=True
            )
            
            return enhanced_img if enhanced_img is not None else img_array
        except Exception as e:
            logger.warning(f"⚠️  GFPGAN denoising failed: {e}")
            return img_array
    
    def _apply_advanced_bilateral_denoising(self, img_array, noise_level: int):
        """Apply advanced bilateral filtering"""
        try:
            import cv2
            
            # Adaptive bilateral filter parameters
            if noise_level == 0:
                d, sigma_color, sigma_space = 9, 75, 75
            elif noise_level == 1:
                d, sigma_color, sigma_space = 9, 50, 50
            elif noise_level == 2:
                d, sigma_color, sigma_space = 9, 25, 25
            else:
                d, sigma_color, sigma_space = 9, 15, 15
            
            if len(img_array.shape) == 3:
                denoised = np.zeros_like(img_array)
                for i in range(img_array.shape[2]):
                    denoised[:, :, i] = cv2.bilateralFilter(img_array[:, :, i], d, sigma_color, sigma_space)
            else:
                denoised = cv2.bilateralFilter(img_array, d, sigma_color, sigma_space)
            
            return denoised
        except Exception as e:
            logger.warning(f"⚠️  Advanced bilateral denoising failed: {e}")
            return img_array
    
    def _apply_adaptive_nlm_denoising(self, img_array, noise_level: int):
        """Apply adaptive non-local means denoising"""
        try:
            import cv2
            
            h_values = {0: 10, 1: 15, 2: 20, 3: 25}
            h = h_values.get(noise_level, 15)
            
            if len(img_array.shape) == 3:
                denoised = cv2.fastNlMeansDenoisingColored(img_array, None, h, h, 7, 21)
            else:
                denoised = cv2.fastNlMeansDenoising(img_array, None, h, 7, 21)
            
            return denoised
        except Exception as e:
            logger.warning(f"⚠️  Adaptive NLM denoising failed: {e}")
            return img_array
    
    def _apply_ai_upscaling(self, img_array, scale: float, style: str):
        """Apply AI-powered upscaling using Real-ESRGAN"""
        try:
            if self.realesrgan_upsampler and scale > 1.0:
                if scale <= 4.0:
                    upscaled, _ = self.realesrgan_upsampler.enhance(img_array, outscale=scale)
                    return upscaled
                else:
                    # Multi-stage upscaling for scales > 4x
                    current_scale = 1.0
                    current_img = img_array
                    
                    while current_scale < scale:
                        stage_scale = min(4.0, scale / current_scale)
                        current_img, _ = self.realesrgan_upsampler.enhance(current_img, outscale=stage_scale)
                        current_scale *= stage_scale
                    
                    # Final resize if needed
                    if current_scale != scale:
                        import cv2
                        target_size = (int(img_array.shape[1] * scale), int(img_array.shape[0] * scale))
                        current_img = cv2.resize(current_img, target_size, interpolation=cv2.INTER_LANCZOS4)
                    
                    return current_img
            else:
                return self._apply_modern_interpolation(img_array, scale, style)
        except Exception as e:
            logger.warning(f"⚠️  AI upscaling failed: {e}")
            return self._apply_modern_interpolation(img_array, scale, style)
    
    def _apply_edge_directed_upscaling(self, img_array, scale: float, style: str):
        """Apply edge-directed interpolation upscaling"""
        try:
            import cv2
            import numpy as np
            
            if scale <= 1.0:
                return img_array
            
            target_size = (int(img_array.shape[1] * scale), int(img_array.shape[0] * scale))
            
            if style == "art":
                upscaled = cv2.resize(img_array, target_size, interpolation=cv2.INTER_LANCZOS4)
            else:
                upscaled = cv2.resize(img_array, target_size, interpolation=cv2.INTER_CUBIC)
            
            # Apply edge sharpening
            kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
            if len(upscaled.shape) == 3:
                for i in range(upscaled.shape[2]):
                    upscaled[:, :, i] = cv2.filter2D(upscaled[:, :, i], -1, kernel)
            else:
                upscaled = cv2.filter2D(upscaled, -1, kernel)
            
            return np.clip(upscaled, 0, 255).astype(np.uint8)
        except Exception as e:
            logger.warning(f"⚠️  Edge-directed upscaling failed: {e}")
            return self._apply_modern_interpolation(img_array, scale, style)
    
    def _apply_texture_synthesis_upscaling(self, img_array, scale: float, style: str):
        """Apply texture synthesis-based upscaling"""
        try:
            import cv2
            
            if scale <= 1.0:
                return img_array
            
            target_size = (int(img_array.shape[1] * scale), int(img_array.shape[0] * scale))
            
            if style == "art":
                upscaled = cv2.resize(img_array, target_size, interpolation=cv2.INTER_LANCZOS4)
            else:
                upscaled = cv2.resize(img_array, target_size, interpolation=cv2.INTER_CUBIC)
            
            return self._enhance_textures(upscaled, style)
        except Exception as e:
            logger.warning(f"⚠️  Texture synthesis upscaling failed: {e}")
            return self._apply_modern_interpolation(img_array, scale, style)
    
    def _enhance_textures(self, img_array, style: str):
        """Enhance textures in the upscaled image"""
        try:
            import cv2
            import numpy as np
            
            img_float = img_array.astype(np.float32) / 255.0
            
            if len(img_float.shape) == 3:
                enhanced = np.zeros_like(img_float)
                for i in range(img_float.shape[2]):
                    blurred = cv2.GaussianBlur(img_float[:, :, i], (0, 0), 2.0)
                    enhanced[:, :, i] = img_float[:, :, i] + 0.5 * (img_float[:, :, i] - blurred)
            else:
                blurred = cv2.GaussianBlur(img_float, (0, 0), 2.0)
                enhanced = img_float + 0.5 * (img_float - blurred)
            
            enhanced = np.clip(enhanced, 0, 1.0) * 255.0
            return enhanced.astype(np.uint8)
        except Exception as e:
            logger.warning(f"⚠️  Texture enhancement failed: {e}")
            return img_array
    
    def _apply_hybrid_upscaling(self, img_array, scale: float, style: str):
        """Apply hybrid upscaling combining multiple techniques"""
        try:
            if scale <= 1.0:
                return img_array
            
            if self.realesrgan_upsampler and scale <= 4.0:
                result = self._apply_ai_upscaling(img_array, scale, style)
            else:
                result = self._apply_edge_directed_upscaling(img_array, scale, style)
            
            return self._apply_hybrid_postprocessing(result, style)
        except Exception as e:
            logger.warning(f"⚠️  Hybrid upscaling failed: {e}")
            return self._apply_modern_interpolation(img_array, scale, style)
    
    def _apply_hybrid_postprocessing(self, img_array, style: str):
        """Apply post-processing enhancements for hybrid method"""
        try:
            import cv2
            
            if len(img_array.shape) == 3:
                lab = cv2.cvtColor(img_array, cv2.COLOR_RGB2LAB)
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                lab[:, :, 0] = clahe.apply(lab[:, :, 0])
                result = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
            else:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                result = clahe.apply(img_array)
            
            return result
        except Exception as e:
            logger.warning(f"⚠️  Hybrid post-processing failed: {e}")
            return img_array
    
    def _apply_modern_interpolation(self, img_array, scale: float, style: str):
        """Apply modern interpolation methods"""
        try:
            import cv2
            
            if scale <= 1.0:
                return img_array
            
            target_size = (int(img_array.shape[1] * scale), int(img_array.shape[0] * scale))
            
            if style == "art":
                return cv2.resize(img_array, target_size, interpolation=cv2.INTER_LANCZOS4)
            elif style == "photo":
                return cv2.resize(img_array, target_size, interpolation=cv2.INTER_CUBIC)
            else:
                return cv2.resize(img_array, target_size, interpolation=cv2.INTER_AREA)
        except Exception as e:
            logger.warning(f"⚠️  Modern interpolation failed: {e}")
            return img_array
    
    def _apply_modern_tta(self, img_array, scale: float, style: str):
        """Apply modern Test Time Augmentation"""
        try:
            import cv2
            import numpy as np
            
            if scale <= 1.0:
                return img_array
            
            base_upscaled = self._apply_ai_upscaling(img_array, scale, style)
            variations = [base_upscaled]
            
            # Horizontal flip variation
            flipped = cv2.flip(img_array, 1)
            flipped_upscaled = self._apply_ai_upscaling(flipped, scale, style)
            variations.append(cv2.flip(flipped_upscaled, 1))
            
            # Average the variations
            if len(variations) > 1:
                tta_result = np.mean(variations, axis=0).astype(np.uint8)
                return tta_result
            else:
                return base_upscaled
        except Exception as e:
            logger.warning(f"⚠️  Modern TTA failed: {e}")
            return self._apply_ai_upscaling(img_array, scale, style)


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
