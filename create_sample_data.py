#!/usr/bin/env python
"""
Create sample data for testing the Django-Frontend integration
"""
import os
import sys

import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dreamfast_django.settings")
django.setup()

from django.contrib.auth.models import User

from api.rbac_models import Permission, Role, UserRole
from api.rbac_utils import RBACService
from models.models import AIModel, Category, ModelArchitecture, Review


def create_sample_data():
    """Create sample data for testing"""
    print("Creating sample data...")

    # Create categories
    categories_data = [
        {"name": "Anime", "icon": "anime", "app_count": 0},
        {"name": "Realistic", "icon": "photo", "app_count": 0},
        {"name": "Fantasy", "icon": "magic", "app_count": 0},
        {"name": "Sci-Fi", "icon": "rocket", "app_count": 0},
        {"name": "Portrait", "icon": "user", "app_count": 0},
    ]

    categories = {}
    for cat_data in categories_data:
        category, created = Category.objects.get_or_create(
            name=cat_data["name"], defaults=cat_data
        )
        categories[cat_data["name"]] = category
        print(f"{'Created' if created else 'Found'} category: {category.name}")

    # Create model architectures
    architectures_data = [
        {"name": "sd15", "display_name": "Stable Diffusion 1.5"},
        {"name": "sdxl", "display_name": "Stable Diffusion XL"},
        {"name": "vpred", "display_name": "V-prediction"},
    ]

    architectures = {}
    for arch_data in architectures_data:
        architecture, created = ModelArchitecture.objects.get_or_create(
            name=arch_data["name"], defaults=arch_data
        )
        architectures[arch_data["name"]] = architecture
        print(
            f"{'Created' if created else 'Found'} architecture:"
            f" {architecture.display_name}"
        )

    # Create sample AI models
    models_data = [
        {
            "name": "DreamAni",
            "creator": "DreamApps",
            "category": categories["Anime"],
            "architecture": architectures["sd15"],
            "file_path": "/models/DreamAni.safetensors",
            "file_size_gb": 4.2,
            "description": "High-quality anime style model",
            "long_description": (
                "DreamAni is a specialized model trained for generating high-quality"
                " anime-style images with excellent character consistency and style"
                " adherence."
            ),
            "version": "1.0",
            "model_type": "checkpoint",
            "base_model": "stable-diffusion-1.5",
            "images": ["/images/dreamani-1.jpg", "/images/dreamani-2.jpg"],
            "tags": ["anime", "character", "style"],
            "trained_words": ["dreamani", "anime style"],
            "rating": 4.8,
            "rating_count": 156,
            "favorite_count": 89,
            "comment_count": 23,
            "nsfw": False,
            "is_featured": True,
            "is_trending": True,
            "is_editor_choice": False,
            "is_new_release": True,
            "recommended_resolutions": [
                {"width": 512, "height": 512, "label": "Square"},
                {"width": 768, "height": 512, "label": "Landscape"},
                {"width": 512, "height": 768, "label": "Portrait"},
            ],
            "recommended_cfg": {"min": 5.0, "max": 12.0, "default": 7.0},
            "recommended_steps": {"min": 20, "max": 50, "default": 30},
            "recommended_samplers": ["DPM++ 2M", "Euler a", "DDIM"],
        },
        {
            "name": "DreamDestiny",
            "creator": "DreamApps",
            "category": categories["Realistic"],
            "architecture": architectures["sdxl"],
            "file_path": "/models/DreamDestiny.safetensors",
            "file_size_gb": 6.8,
            "description": "Ultra-realistic portrait model",
            "long_description": (
                "DreamDestiny specializes in generating ultra-realistic portraits with"
                " exceptional detail and lifelike quality."
            ),
            "version": "2.1",
            "model_type": "checkpoint",
            "base_model": "stable-diffusion-xl",
            "images": ["/images/dreamdestiny-1.jpg", "/images/dreamdestiny-2.jpg"],
            "tags": ["realistic", "portrait", "photography"],
            "trained_words": ["dreamdestiny", "realistic", "portrait"],
            "rating": 4.9,
            "rating_count": 234,
            "favorite_count": 167,
            "comment_count": 45,
            "nsfw": False,
            "is_featured": True,
            "is_trending": False,
            "is_editor_choice": True,
            "is_new_release": False,
            "recommended_resolutions": [
                {"width": 1024, "height": 1024, "label": "Square"},
                {"width": 1152, "height": 896, "label": "Landscape"},
                {"width": 896, "height": 1152, "label": "Portrait"},
            ],
            "recommended_cfg": {"min": 6.0, "max": 10.0, "default": 7.5},
            "recommended_steps": {"min": 25, "max": 40, "default": 30},
            "recommended_samplers": ["DPM++ 2M SDE", "Euler a", "Heun"],
        },
        {
            "name": "DreamFur",
            "creator": "DreamApps",
            "category": categories["Fantasy"],
            "architecture": architectures["sd15"],
            "file_path": "/models/DreamFur.safetensors",
            "file_size_gb": 3.9,
            "description": "Fantasy anthropomorphic character model",
            "long_description": (
                "DreamFur excels at creating fantasy anthropomorphic characters with"
                " detailed fur textures and magical elements."
            ),
            "version": "1.5",
            "model_type": "checkpoint",
            "base_model": "stable-diffusion-1.5",
            "images": ["/images/dreamfur-1.jpg", "/images/dreamfur-2.jpg"],
            "tags": ["fantasy", "anthropomorphic", "fur"],
            "trained_words": ["dreamfur", "anthropomorphic", "fantasy"],
            "rating": 4.6,
            "rating_count": 98,
            "favorite_count": 67,
            "comment_count": 18,
            "nsfw": False,
            "is_featured": False,
            "is_trending": True,
            "is_editor_choice": False,
            "is_new_release": False,
            "recommended_resolutions": [
                {"width": 512, "height": 768, "label": "Portrait"},
                {"width": 768, "height": 512, "label": "Landscape"},
            ],
            "recommended_cfg": {"min": 6.0, "max": 11.0, "default": 7.5},
            "recommended_steps": {"min": 25, "max": 45, "default": 35},
            "recommended_samplers": ["DPM++ 2M", "Euler a", "DDIM"],
        },
    ]

    for model_data in models_data:
        model, created = AIModel.objects.get_or_create(
            name=model_data["name"], defaults=model_data
        )
        print(f"{'Created' if created else 'Found'} AI model: {model.name}")

        # Update category app count
        if model.category:
            model.category.app_count = AIModel.objects.filter(
                category=model.category
            ).count()
            model.category.save()

    # Create sample reviews (only if models exist)
    try:
        dreamani_model = AIModel.objects.filter(name="DreamAni").first()
        dreamdestiny_model = AIModel.objects.filter(name="DreamDestiny").first()

        if dreamani_model or dreamdestiny_model:
            reviews_data = []

            if dreamani_model:
                reviews_data.extend([
                    {
                        "model": dreamani_model,
                        "user_name": "AnimeLover123",
                        "user_avatar": "https://example.com/avatar1.jpg",
                        "rating": 5,
                        "title": "Amazing anime model!",
                        "content": (
                            "This model produces incredible anime-style images with"
                            " perfect character consistency. Highly recommended!"
                        ),
                        "date": "2024-01-15",
                        "helpful": 23,
                    },
                    {
                        "model": dreamani_model,
                        "user_name": "ArtEnthusiast",
                        "user_avatar": "https://example.com/avatar2.jpg",
                        "rating": 4,
                        "title": "Great quality, minor issues",
                        "content": (
                            "The model works well for most anime styles, though"
                            " sometimes struggles with certain poses. Overall very"
                            " good."
                        ),
                        "date": "2024-01-10",
                        "helpful": 15,
                    },
                ])

            if dreamdestiny_model:
                reviews_data.append({
                    "model": dreamdestiny_model,
                    "user_name": "PhotoPro",
                    "user_avatar": "https://example.com/avatar3.jpg",
                    "rating": 5,
                    "title": "Incredibly realistic!",
                    "content": (
                        "This is hands down the best realistic portrait model I've"
                        " used. The detail and quality are outstanding."
                    ),
                    "date": "2024-01-12",
                    "helpful": 31,
                })

            for review_data in reviews_data:
                review, created = Review.objects.get_or_create(
                    model=review_data["model"],
                    user_name=review_data["user_name"],
                    title=review_data["title"],
                    defaults=review_data,
                )
                print(f"{'Created' if created else 'Found'} review: {review.title}")
        else:
            print("No models found for creating reviews")

    except Exception as e:
        print(f"Error creating reviews: {e}")

    print("\nSample data creation completed!")
    print(f"Created {Category.objects.count()} categories")
    print(f"Created {AIModel.objects.count()} AI models")
    print(f"Created {Review.objects.count()} reviews")


if __name__ == "__main__":
    create_sample_data()
