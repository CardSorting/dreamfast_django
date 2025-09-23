"""
Diffusion pipeline services - Adapted from original CLI tool
"""

import asyncio
import gc
import logging
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image
from diffusers.pipelines.stable_diffusion.pipeline_stable_diffusion import (
    StableDiffusionPipeline,
)
from diffusers.pipelines.stable_diffusion_xl.pipeline_stable_diffusion_xl import (
    StableDiffusionXLPipeline,
)
from diffusers.schedulers.scheduling_ddim import DDIMScheduler
from diffusers.schedulers.scheduling_dpmsolver_multistep import (
    DPMSolverMultistepScheduler,
)
from diffusers.schedulers.scheduling_euler_ancestral_discrete import (
    EulerAncestralDiscreteScheduler,
)
from diffusers.schedulers.scheduling_euler_discrete import EulerDiscreteScheduler
from diffusers.schedulers.scheduling_lms_discrete import LMSDiscreteScheduler
import psutil
import torch

from django.conf import settings
from django.utils import timezone

from diffusion.models import DiffusionPipeline, ModelPerformanceLog, PipelineSession
from models.models import AIModel, LoRAAdapter
from processing.waifu2x_service import Waifu2xService

logger = logging.getLogger(__name__)


class DiffusionService:
    """Main diffusion pipeline service - Django adaptation of ProductionDiffusionPipeline"""

    def __init__(self, pipeline_instance: DiffusionPipeline):
        self.pipeline_instance = pipeline_instance
        self.device = self._get_device()
        self.torch_device = torch.device(self.device)

        # Pipeline components
        self.pipe = None
        self.is_loaded = False
        self.loaded_model_path = None
        self.current_architecture = None
        self.lora_loaded = False

        # Performance tracking
        self.stats = {
            "model_loading_time": 0.0,
            "inference_time": 0.0,
            "waifu2x_time": 0.0,
            "total_time": 0.0,
            "memory_usage_mb": 0.0,
            "peak_memory_mb": 0.0,
        }

        # Initialize waifu2x service
        self.waifu2x_service = Waifu2xService()

        logger.info(
            f"🚀 Initialized Diffusion Service for pipeline: {pipeline_instance.name}"
        )
        logger.info(f"📱 Device: {self.device}")

    def _get_device(self) -> str:
        """Determine the best device to use"""
        config_device = settings.DREAMFAST["DEFAULT_DEVICE"]

        if config_device == "auto":
            if torch.cuda.is_available() and settings.DREAMFAST["ENABLE_GPU"]:
                return "cuda"
            else:
                return "cpu"
        else:
            return config_device

    def get_memory_usage(self) -> float:
        """Get current memory usage in MB"""
        if torch.cuda.is_available() and self.device == "cuda":
            return torch.cuda.memory_allocated() / (1024 * 1024)
        else:
            process = psutil.Process()
            return process.memory_info().rss / (1024 * 1024)

    async def load_model(self, model: AIModel) -> Dict[str, Any]:
        """Load a model into the pipeline"""
        if self.is_loaded and self.loaded_model_path == str(model.file_path):
            return {"status": "already_loaded", "loading_time": 0}

        start_time = time.time()
        initial_memory = self.get_memory_usage()

        try:
            logger.info(
                f"🔄 Loading {model.architecture.name.upper()} model: {model.name}"
            )

            # Update pipeline instance
            self.pipeline_instance.current_model = model
            self.pipeline_instance.current_architecture = model.architecture.name
            self.pipeline_instance.status = "loading"
            self.pipeline_instance.save()

            # Determine pipeline class based on architecture
            if model.architecture.name == "sdxl":
                pipeline_class = StableDiffusionXLPipeline
                logger.info("🎯 Using SDXL pipeline")
            elif model.architecture.name == "vpred":
                pipeline_class = StableDiffusionPipeline
                logger.info("🎯 Using V-pred pipeline (SD with v-prediction)")
            else:
                pipeline_class = StableDiffusionPipeline
                logger.info("🎯 Using SD1.5 pipeline")

            # Load model
            model_path = Path(model.file_path)
            if model_path.suffix == ".safetensors":
                logger.info("📦 Loading from SafeTensors file...")

                if model.architecture.name == "sdxl":
                    self.pipe = pipeline_class.from_single_file(
                        str(model_path),
                        torch_dtype=(
                            torch.float16 if self.device == "cuda" else torch.float32
                        ),
                        use_safetensors=True,
                    )
                else:
                    self.pipe = pipeline_class.from_single_file(
                        str(model_path),
                        torch_dtype=(
                            torch.float16 if self.device == "cuda" else torch.float32
                        ),
                        safety_checker=None,
                        requires_safety_checker=False,
                        use_safetensors=True,
                        load_safety_checker=False,
                    )
            else:
                logger.info("📦 Loading from pretrained model...")

                if model.architecture.name == "sdxl":
                    self.pipe = pipeline_class.from_pretrained(
                        str(model_path),
                        torch_dtype=(
                            torch.float16 if self.device == "cuda" else torch.float32
                        ),
                        use_safetensors=True,
                    )
                else:
                    self.pipe = pipeline_class.from_pretrained(
                        str(model_path),
                        torch_dtype=(
                            torch.float16 if self.device == "cuda" else torch.float32
                        ),
                        safety_checker=None,
                        requires_safety_checker=False,
                        use_safetensors=True,
                    )

            # Move to device
            logger.info(f"📱 Moving pipeline to {self.device}...")
            self.pipe = self.pipe.to(self.torch_device)

            # Apply optimizations
            logger.info("⚡ Applying performance optimizations...")
            self._apply_optimizations()

            # Set default scheduler
            self._set_default_scheduler(model)

            loading_time = time.time() - start_time
            final_memory = self.get_memory_usage()
            memory_used = final_memory - initial_memory

            # Update pipeline instance
            self.is_loaded = True
            self.loaded_model_path = str(model_path)
            self.current_architecture = model.architecture.name

            self.pipeline_instance.status = "ready"
            self.pipeline_instance.is_loaded = True
            self.pipeline_instance.loaded_model_path = str(model_path)
            self.pipeline_instance.memory_usage_mb = memory_used
            self.pipeline_instance.peak_memory_mb = final_memory
            self.pipeline_instance.save()

            # Log performance
            ModelPerformanceLog.objects.create(
                pipeline=self.pipeline_instance,
                model=model,
                operation_type="load",
                duration_seconds=loading_time,
                memory_usage_mb=memory_used,
                peak_memory_mb=final_memory,
                operation_details={
                    "device": self.device,
                    "architecture": model.architecture.name,
                    "optimizations": self._get_applied_optimizations(),
                },
            )

            logger.info(f"✅ Model loaded successfully in {loading_time:.3f}s")
            logger.info(f"📊 Memory usage: {memory_used:.2f}MB")

            return {
                "status": "loaded",
                "loading_time": loading_time,
                "memory_usage_mb": memory_used,
                "peak_memory_mb": final_memory,
                "model_size_gb": model_path.stat().st_size / (1024**3),
                "device": self.device,
                "optimizations_applied": self._get_applied_optimizations(),
            }

        except Exception as e:
            logger.error(f"❌ Failed to load model: {e}")
            self.pipeline_instance.status = "error"
            self.pipeline_instance.last_error = str(e)
            self.pipeline_instance.error_count += 1
            self.pipeline_instance.save()
            raise

    def _apply_optimizations(self):
        """Apply performance optimizations to the pipeline"""
        optimizations = []

        # Enable memory efficient attention
        if (
            hasattr(self.pipe, "enable_attention_slicing")
            and settings.DREAMFAST["ENABLE_ATTENTION_SLICING"]
        ):
            self.pipe.enable_attention_slicing()
            optimizations.append("attention_slicing")
            logger.info("✅ Enabled attention slicing")

        # Try to enable xformers
        if (
            hasattr(self.pipe, "enable_xformers_memory_efficient_attention")
            and settings.DREAMFAST["ENABLE_XFORMERS"]
        ):
            try:
                self.pipe.enable_xformers_memory_efficient_attention()
                optimizations.append("xformers_memory_efficient_attention")
                logger.info("✅ Enabled xformers memory efficient attention")
            except Exception as e:
                logger.warning(f"⚠️  xformers not available: {e}")

        # Enable CPU offload for limited VRAM
        if self.device == "cuda" and settings.DREAMFAST["ENABLE_CPU_OFFLOAD"]:
            try:
                total_memory = torch.cuda.get_device_properties(0).total_memory / (
                    1024**3
                )
                if total_memory < settings.DREAMFAST["GPU_MEMORY_LIMIT_GB"]:
                    self.pipe.enable_model_cpu_offload()
                    optimizations.append("cpu_offload")
                    logger.info("✅ Enabled model CPU offload for limited VRAM")
            except Exception as e:
                logger.warning(f"⚠️  Could not enable CPU offload: {e}")

        return optimizations

    def _set_default_scheduler(self, model: AIModel):
        """Set default scheduler based on model architecture"""
        if self.pipe:
            if model.architecture.name == "vpred":
                # For V-pred models, use Euler Ancestral with v-prediction
                config = self.pipe.scheduler.config.copy()
                config.prediction_type = "v_prediction"
                scheduler = EulerAncestralDiscreteScheduler.from_config(config)
                self.pipe.scheduler = scheduler
                logger.info(
                    "✅ Set Euler Ancestral scheduler with v-prediction for V-pred"
                    " model"
                )
            else:
                # For other models, use DPM++ 2M for better quality
                self.pipe.scheduler = DPMSolverMultistepScheduler.from_config(
                    self.pipe.scheduler.config
                )
                logger.info("✅ Set DPM++ 2M scheduler as default")

    def _get_applied_optimizations(self) -> List[str]:
        """Get list of applied optimizations"""
        optimizations = []
        if hasattr(self.pipe, "enable_attention_slicing"):
            optimizations.append("attention_slicing")
        if hasattr(self.pipe, "enable_xformers_memory_efficient_attention"):
            optimizations.append("xformers_memory_efficient_attention")
        return optimizations

    def get_scheduler(self, scheduler_name: str):
        """Get scheduler by name"""
        if not self.pipe:
            raise ValueError("Pipeline not loaded")

        config = self.pipe.scheduler.config.copy()

        # For V-pred models, ensure prediction_type is set correctly
        if self.current_architecture == "vpred":
            config.prediction_type = "v_prediction"

        if scheduler_name == "DPM++ 2M":
            scheduler = DPMSolverMultistepScheduler.from_config(config)
        elif scheduler_name == "Euler a":
            scheduler = EulerAncestralDiscreteScheduler.from_config(config)
        elif scheduler_name == "Euler":
            scheduler = EulerDiscreteScheduler.from_config(config)
        elif scheduler_name == "DDIM":
            scheduler = DDIMScheduler.from_config(config)
        elif scheduler_name == "LMS":
            scheduler = LMSDiscreteScheduler.from_config(config)
        else:
            scheduler = self.pipe.scheduler

        # Ensure V-prediction is set for V-pred models
        if self.current_architecture == "vpred":
            try:
                if hasattr(scheduler, "config") and hasattr(
                    scheduler.config, "prediction_type"
                ):
                    scheduler.config.prediction_type = "v_prediction"
            except (AttributeError, TypeError):
                pass

        return scheduler

    async def generate_image(self, **kwargs) -> Dict[str, Any]:
        """Generate an image using the loaded pipeline"""
        if not self.is_loaded:
            raise ValueError("Pipeline not loaded")

        start_time = time.time()
        initial_memory = self.get_memory_usage()

        # Update pipeline status
        self.pipeline_instance.status = "processing"
        self.pipeline_instance.save()

        try:
            logger.info("🎨 Starting image generation...")

            # Extract parameters
            prompt = kwargs.get("prompt", "")
            negative_prompt = kwargs.get("negative_prompt", "")
            width = kwargs.get("width", 512)
            height = kwargs.get("height", 512)
            num_inference_steps = kwargs.get("num_inference_steps", 20)
            guidance_scale = kwargs.get("guidance_scale", 7.0)
            seed = kwargs.get("seed")
            scheduler_name = kwargs.get("scheduler", "DPM++ 2M")
            enable_waifu2x = kwargs.get("enable_waifu2x", True)

            # Apply V-pred model defaults if needed
            if (
                self.current_architecture == "vpred"
                and self.pipeline_instance.current_model
            ):
                model = self.pipeline_instance.current_model
                default_prompts = model.default_prompts or {}

                if not prompt.strip():
                    prompt = default_prompts.get(
                        "positive",
                        "masterpiece,best quality,newest,absurdres,highres,very awa",
                    )

                if not negative_prompt.strip():
                    negative_prompt = default_prompts.get(
                        "negative",
                        "low quality,worst quality,normal quality,text,jpeg"
                        " artifacts,bad anatomy,old,early,copyright"
                        " name,watermark,artist name,signature",
                    )

                if num_inference_steps == 20:
                    num_inference_steps = 30
                if guidance_scale == 7.0:
                    guidance_scale = 6.0
                if scheduler_name == "DPM++ 2M":
                    scheduler_name = "Euler a"

            # Set scheduler
            original_scheduler = self.pipe.scheduler
            self.pipe.scheduler = self.get_scheduler(scheduler_name)

            # Set seed
            generator = None
            if seed is not None:
                generator = torch.Generator(device=self.torch_device).manual_seed(seed)
            else:
                seed = int(torch.randint(0, 2**32, (1,)).item())
                generator = torch.Generator(device=self.torch_device).manual_seed(seed)

            # Validate dimensions
            width = max(64, (width // 8) * 8)
            height = max(64, (height // 8) * 8)

            # Generate image
            logger.info("🚀 Running inference...")
            with torch.inference_mode():
                result = self.pipe(
                    prompt=prompt,
                    negative_prompt=negative_prompt,
                    width=width,
                    height=height,
                    num_inference_steps=num_inference_steps,
                    guidance_scale=guidance_scale,
                    generator=generator,
                    return_dict=True,
                    output_type="pil",
                )

            # Extract image
            if hasattr(result, "images") and result.images:
                image = result.images[0]
            elif isinstance(result, (list, tuple)) and len(result) > 0:
                image = result[0]
            else:
                raise ValueError("Unexpected result format from pipeline")

            # Ensure image is PIL Image
            if not isinstance(image, Image.Image):
                raise ValueError(f"Expected PIL Image, got {type(image)}")

            # Restore original scheduler
            self.pipe.scheduler = original_scheduler

            # Performance stats for inference
            inference_time = time.time() - start_time
            final_memory = self.get_memory_usage()

            logger.info("✅ Image generated successfully!")
            logger.info(f"⏱️  Inference time: {inference_time:.3f}s")

            # Apply waifu2x enhancement if enabled
            waifu2x_metadata = None
            if enable_waifu2x and settings.DREAMFAST["WAI2X_ENABLED"]:
                logger.info("✨ Applying waifu2x enhancement...")
                enhanced_image, waifu2x_metadata = (
                    await self.waifu2x_service.enhance_image(
                        image,
                        method=kwargs.get("waifu2x_method", "modern_ai"),
                        scale=kwargs.get("waifu2x_scale", 2.0),
                        noise_level=kwargs.get("waifu2x_noise_level", 1),
                        style=kwargs.get("waifu2x_style", "art"),
                        tta=kwargs.get("waifu2x_tta", False),
                    )
                )

                if waifu2x_metadata and waifu2x_metadata.get(
                    "enhancement_applied", False
                ):
                    image = enhanced_image
                    logger.info("✅ Waifu2x enhancement applied successfully")

            # Final performance stats
            total_time = time.time() - start_time

            # Update pipeline instance
            self.pipeline_instance.status = "ready"
            self.pipeline_instance.total_generations += 1
            self.pipeline_instance.total_processing_time += total_time
            self.pipeline_instance.last_used_at = timezone.now()
            self.pipeline_instance.save()

            return {
                "image": image,
                "inference_time": inference_time,
                "waifu2x_time": (
                    waifu2x_metadata.get("processing_time", 0)
                    if waifu2x_metadata
                    else 0
                ),
                "total_time": total_time,
                "memory_usage_mb": self.get_memory_usage(),
                "peak_memory_mb": final_memory,
                "seed_used": seed,
                "actual_dimensions": {"width": width, "height": height},
                "waifu2x_enhancement": waifu2x_metadata,
                "parameters": {
                    "prompt": prompt,
                    "negative_prompt": negative_prompt,
                    "width": width,
                    "height": height,
                    "steps": num_inference_steps,
                    "guidance_scale": guidance_scale,
                    "scheduler": scheduler_name,
                    "seed": seed,
                    "enable_waifu2x": enable_waifu2x,
                },
            }

        except Exception as e:
            logger.error(f"❌ Failed to generate image: {e}")
            self.pipeline_instance.status = "error"
            self.pipeline_instance.last_error = str(e)
            self.pipeline_instance.error_count += 1
            self.pipeline_instance.save()
            raise
        finally:
            # Cleanup GPU memory
            if self.device == "cuda":
                torch.cuda.empty_cache()
            gc.collect()

    def cleanup(self):
        """Clean up resources"""
        logger.info("🧹 Cleaning up diffusion service resources...")

        if self.pipe:
            del self.pipe
            self.pipe = None

        self.pipeline_instance.status = "idle"
        self.pipeline_instance.is_loaded = False
        self.pipeline_instance.loaded_model_path = ""
        self.pipeline_instance.save()

        if self.device == "cuda":
            torch.cuda.empty_cache()

        gc.collect()
        self.is_loaded = False
        self.loaded_model_path = None
        logger.info("✅ Cleanup completed")
