#!/usr/bin/env python
"""
Test script to verify Django setup
"""
import os
import sys
import django
from django.conf import settings

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dreamfast_django.settings')
django.setup()

from models.models import AIModel, ModelArchitecture

def test_models():
    """Test that models are properly registered"""
    print("🔍 Testing model registration...")
    
    models = AIModel.objects.all()
    print(f"✅ Found {models.count()} registered models:")
    
    for model in models:
        print(f"  - {model.name} ({model.architecture.name}) - {model.file_size_gb:.2f}GB")
    
    architectures = ModelArchitecture.objects.all()
    print(f"\n✅ Found {architectures.count()} architectures:")
    
    for arch in architectures:
        print(f"  - {arch.display_name} ({arch.name})")
    
    return models.count() > 0

def test_model_files():
    """Test that model files exist"""
    print("\n🔍 Testing model files...")
    
    models = AIModel.objects.all()
    missing_files = []
    
    for model in models:
        if os.path.exists(model.file_path):
            print(f"  ✅ {model.name}: {model.file_path}")
        else:
            print(f"  ❌ {model.name}: {model.file_path} (MISSING)")
            missing_files.append(model.name)
    
    if missing_files:
        print(f"\n⚠️  Missing files for: {', '.join(missing_files)}")
        return False
    
    print("\n✅ All model files found!")
    return True

def test_directories():
    """Test that required directories exist"""
    print("\n🔍 Testing directories...")
    
    base_dir = settings.BASE_DIR
    required_dirs = [
        'models',
        'media',
        'media/generated',
        'temp',
        'logs'
    ]
    
    all_exist = True
    for dir_name in required_dirs:
        dir_path = base_dir / dir_name
        if dir_path.exists():
            print(f"  ✅ {dir_name}/")
        else:
            print(f"  ❌ {dir_name}/ (MISSING)")
            all_exist = False
    
    return all_exist

def main():
    """Run all tests"""
    print("🚀 DreamFast Django Setup Test")
    print("=" * 50)
    
    tests = [
        test_models,
        test_model_files,
        test_directories
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test failed with error: {e}")
            results.append(False)
    
    print("\n" + "=" * 50)
    print("📊 Test Results:")
    
    if all(results):
        print("✅ All tests passed! DreamFast Django is ready to use.")
        print("\n🎯 Next steps:")
        print("  1. Start the server: python manage.py runserver")
        print("  2. Visit: http://localhost:8000/api/models/")
        print("  3. Visit: http://localhost:8000/admin/")
        print("  4. Setup pipelines: python manage.py setup_pipeline")
        return 0
    else:
        print("❌ Some tests failed. Please check the issues above.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
