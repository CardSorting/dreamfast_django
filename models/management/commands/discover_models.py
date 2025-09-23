"""
Django management command to discover and register AI models
Adapted from the original CLI tool's model discovery functionality
"""

import logging
import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from models.models import AIModel, ModelArchitecture

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Discover and register AI models from the model directory"

    def add_arguments(self, parser):
        parser.add_argument(
            "--model-path",
            type=str,
            help="Path to model directory (overrides settings)",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Force re-discovery of existing models",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be discovered without making changes",
        )

    def handle(self, *args, **options):
        model_path = options.get("model_path") or settings.DREAMFAST["MODEL_BASE_PATH"]
        force = options.get("force", False)
        dry_run = options.get("dry_run", False)

        if not os.path.exists(model_path):
            raise CommandError(f"Model path does not exist: {model_path}")

        self.stdout.write(self.style.SUCCESS(f"Discovering models in: {model_path}"))

        # Ensure model architectures exist
        self._ensure_architectures()

        discovered_models = self._discover_models(Path(model_path))

        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No changes will be made"))
            for model_info in discovered_models:
                self.stdout.write(
                    "  Would discover:"
                    f" {model_info['name']} ({model_info['architecture']})"
                )
            return

        # Register discovered models
        registered_count = 0
        for model_info in discovered_models:
            if self._register_model(model_info, force):
                registered_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Successfully registered {registered_count} models")
        )

    def _ensure_architectures(self):
        """Ensure model architectures exist in the database"""
        architectures = [
            ("sd15", "Stable Diffusion 1.5", "Stable Diffusion 1.5 models"),
            ("sdxl", "Stable Diffusion XL", "Stable Diffusion XL models"),
            ("vpred", "V-prediction", "V-prediction models"),
        ]

        for name, display_name, description in architectures:
            architecture, created = ModelArchitecture.objects.get_or_create(
                name=name,
                defaults={
                    "display_name": display_name,
                    "description": description,
                },
            )
            if created:
                self.stdout.write(f"Created architecture: {display_name}")

    def _discover_models(self, base_path: Path):
        """Discover models in the base path"""
        models = []

        # SD1.5 models
        sd15_dir = base_path / "sd15"
        if sd15_dir.exists():
            models.extend(self._discover_architecture_models(sd15_dir, "sd15"))

        # SDXL models
        sdxl_dir = base_path / "NOOBAIXL"
        if sdxl_dir.exists():
            models.extend(self._discover_architecture_models(sdxl_dir, "sdxl"))

        # V-pred models
        vpred_dir = base_path / "VPRED"
        if vpred_dir.exists():
            models.extend(self._discover_architecture_models(vpred_dir, "vpred"))

        return models

    def _discover_architecture_models(self, model_dir: Path, architecture: str):
        """Discover models in a specific architecture directory"""
        models = []

        for model_file in model_dir.glob("*.safetensors"):
            model_name = model_file.stem
            file_size_gb = model_file.stat().st_size / (1024**3)

            # Check if this is GALFreak (preferred fallback)
            is_fallback = model_name == "GALFreak"

            model_info = {
                "name": model_name,
                "file_path": str(model_file),
                "file_size_gb": file_size_gb,
                "architecture": architecture,
                "is_fallback": is_fallback,
                "recommended_resolutions": self._get_recommended_resolutions(
                    architecture
                ),
                "recommended_cfg": self._get_recommended_cfg(architecture),
                "recommended_steps": self._get_recommended_steps(architecture),
                "recommended_samplers": self._get_recommended_samplers(architecture),
            }

            # Add V-pred specific fields
            if architecture == "vpred":
                model_info.update({
                    "prediction_type": "v_prediction",
                    "default_prompts": {
                        "positive": (
                            "masterpiece,best quality,newest,absurdres,highres,very awa"
                        ),
                        "negative": (
                            "low quality,worst quality,normal quality,text,jpeg"
                            " artifacts,bad anatomy,old,early,copyright"
                            " name,watermark,artist name,signature"
                        ),
                    },
                })

            models.append(model_info)

        return models

    def _get_recommended_resolutions(self, architecture: str):
        """Get recommended resolutions for architecture"""
        if architecture == "sd15":
            return [
                {"label": "1:1 Square", "width": 512, "height": 512},
                {"label": "4:3 Landscape", "width": 683, "height": 512},
                {"label": "3:4 Portrait", "width": 512, "height": 683},
                {"label": "16:9 Wide", "width": 910, "height": 512},
                {"label": "9:16 Tall", "width": 512, "height": 910},
            ]
        elif architecture == "sdxl":
            return [
                {"label": "768x1344", "width": 768, "height": 1344},
                {"label": "832x1216", "width": 832, "height": 1216},
                {"label": "896x1152", "width": 896, "height": 1152},
                {"label": "1024x1024", "width": 1024, "height": 1024},
                {"label": "1024x1536", "width": 1024, "height": 1536},
                {"label": "1152x896", "width": 1152, "height": 896},
                {"label": "1216x832", "width": 1216, "height": 832},
                {"label": "1344x768", "width": 1344, "height": 768},
                {"label": "1536x1024", "width": 1536, "height": 1024},
            ]
        elif architecture == "vpred":
            return [
                {"label": "512x512", "width": 512, "height": 512},
                {"label": "512x768", "width": 512, "height": 768},
                {"label": "768x512", "width": 768, "height": 512},
                {"label": "768x768", "width": 768, "height": 768},
                {"label": "768x1024", "width": 768, "height": 1024},
                {"label": "1024x768", "width": 1024, "height": 768},
                {"label": "1024x1024", "width": 1024, "height": 1024},
            ]
        return []

    def _get_recommended_cfg(self, architecture: str):
        """Get recommended CFG scale for architecture"""
        if architecture == "sd15":
            return {"min": 7, "max": 15, "default": 7}
        elif architecture == "sdxl":
            return {"min": 3, "max": 5.5, "default": 4}
        elif architecture == "vpred":
            return {"min": 5, "max": 7, "default": 6}
        return {"min": 7, "max": 15, "default": 7}

    def _get_recommended_steps(self, architecture: str):
        """Get recommended inference steps for architecture"""
        if architecture == "sd15":
            return {"min": 20, "max": 50, "default": 20}
        elif architecture == "sdxl":
            return {"min": 28, "max": 28, "default": 28}
        elif architecture == "vpred":
            return {"min": 30, "max": 30, "default": 30}
        return {"min": 20, "max": 50, "default": 20}

    def _get_recommended_samplers(self, architecture: str):
        """Get recommended samplers for architecture"""
        if architecture == "sd15":
            return ["Euler a", "Euler", "DPM++ 2M", "DPM++ SDE", "DDIM", "LMS"]
        elif architecture == "sdxl":
            return ["Euler a", "Euler"]
        elif architecture == "vpred":
            return ["Euler a", "Euler", "DPM++ 2M"]
        return ["Euler a", "Euler", "DPM++ 2M"]

    def _register_model(self, model_info: dict, force: bool):
        """Register a model in the database"""
        try:
            architecture = ModelArchitecture.objects.get(
                name=model_info["architecture"]
            )

            # Check if model already exists
            existing_model = AIModel.objects.filter(name=model_info["name"]).first()

            if existing_model and not force:
                self.stdout.write(
                    self.style.WARNING(
                        f'Model {model_info["name"]} already exists (use --force to'
                        " update)"
                    )
                )
                return False

            if existing_model and force:
                # Update existing model
                for key, value in model_info.items():
                    if key != "name":
                        setattr(existing_model, key, value)
                existing_model.save()
                self.stdout.write(f'Updated model: {model_info["name"]}')
                return True
            else:
                # Create new model
                model_info_copy = model_info.copy()
                model_info_copy["architecture"] = architecture
                model = AIModel.objects.create(**model_info_copy)
                self.stdout.write(
                    "Registered model:"
                    f" {model_info['name']} ({model_info['architecture']})"
                )
                return True

        except ModelArchitecture.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'Architecture {model_info["architecture"]} not found')
            )
            return False
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to register model {model_info["name"]}: {e}')
            )
            return False
