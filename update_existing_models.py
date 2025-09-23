#!/usr/bin/env python
"""
Update existing AI models with frontend-compatible data
"""
import os
import sys

import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dreamfast_django.settings")
django.setup()

from models.models import AIModel, Category


def update_existing_models():
    """Update existing models with frontend-compatible data"""
    print("Updating existing AI models...")

    # Get or create categories
    anime_cat, _ = Category.objects.get_or_create(
        name="Anime", defaults={"icon": "anime", "app_count": 0}
    )
    realistic_cat, _ = Category.objects.get_or_create(
        name="Realistic", defaults={"icon": "photo", "app_count": 0}
    )
    fantasy_cat, _ = Category.objects.get_or_create(
        name="Fantasy", defaults={"icon": "magic", "app_count": 0}
    )

    # Update existing models
    model_updates = [
        {
            "name": "DreamAni",
            "creator": "DreamApps",
            "category": anime_cat,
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
            "is_featured": True,
            "is_trending": True,
            "is_editor_choice": False,
            "is_new_release": True,
        },
        {
            "name": "DreamDestiny",
            "creator": "DreamApps",
            "category": realistic_cat,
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
            "is_featured": True,
            "is_trending": False,
            "is_editor_choice": True,
            "is_new_release": False,
        },
        {
            "name": "DreamFur",
            "creator": "DreamApps",
            "category": fantasy_cat,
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
            "is_featured": False,
            "is_trending": True,
            "is_editor_choice": False,
            "is_new_release": False,
        },
        {
            "name": "GALFreak",
            "creator": "GAL",
            "category": realistic_cat,
            "description": "High-quality realistic model",
            "long_description": (
                "GALFreak is a versatile realistic model capable of generating"
                " high-quality images across various styles."
            ),
            "version": "1.0",
            "model_type": "checkpoint",
            "base_model": "stable-diffusion-1.5",
            "images": ["/images/gal-1.jpg"],
            "tags": ["realistic", "versatile"],
            "trained_words": ["gal", "realistic"],
            "rating": 4.5,
            "rating_count": 89,
            "favorite_count": 45,
            "comment_count": 12,
            "is_featured": True,
            "is_trending": False,
            "is_editor_choice": False,
            "is_new_release": False,
        },
    ]

    for update_data in model_updates:
        try:
            model = AIModel.objects.get(name=update_data["name"])
            # Update fields that exist, excluding the name field
            update_fields = {}
            for key, value in update_data.items():
                if key != "name" and hasattr(model, key):
                    update_fields[key] = value
                elif key != "name":
                    print(f"⚠️  Field {key} doesn't exist on model {model.name}")

            if update_fields:
                AIModel.objects.filter(id=model.id).update(**update_fields)
                print(
                    f"✅ Updated {model.name} with fields: {list(update_fields.keys())}"
                )
            else:
                print(f"⚠️  No fields to update for {model.name}")

        except AIModel.DoesNotExist:
            print(f"⚠️  Model {update_data['name']} not found")

    # Update category app counts
    for category in [anime_cat, realistic_cat, fantasy_cat]:
        category.app_count = AIModel.objects.filter(category=category).count()
        category.save()
        print(f"✅ Updated {category.name} category count: {category.app_count}")

    print("\nModel updates completed!")


if __name__ == "__main__":
    update_existing_models()
