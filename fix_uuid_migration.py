#!/usr/bin/env python
"""
Fix UUID issues in existing AIModel records
"""
import os
import sys
import django
import uuid

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dreamfast_django.settings')
django.setup()

from django.db import connection
from models.models import AIModel

def fix_uuid_issues():
    """Fix UUID issues in existing records"""
    print("Fixing UUID issues...")
    
    with connection.cursor() as cursor:
        # Get all AIModel records with invalid UUIDs
        cursor.execute("SELECT id, name FROM models_aimodel WHERE id NOT LIKE '%-%-%-%-%'")
        records = cursor.fetchall()
        
        print(f"Found {len(records)} records with invalid UUIDs")
        
        for record_id, name in records:
            new_uuid = str(uuid.uuid4())
            print(f"Updating {name} (ID: {record_id}) -> {new_uuid}")
            
            # Update the record with a new UUID
            cursor.execute(
                "UPDATE models_aimodel SET id = %s WHERE id = %s",
                [new_uuid, record_id]
            )
        
        # Also check for any foreign key references that might be broken
        cursor.execute("""
            SELECT COUNT(*) FROM models_aimodel 
            WHERE id NOT LIKE '%-%-%-%-%' 
            OR id IS NULL
        """)
        remaining_invalid = cursor.fetchone()[0]
        
        if remaining_invalid == 0:
            print("✅ All UUID issues fixed!")
        else:
            print(f"⚠️  {remaining_invalid} records still have invalid UUIDs")
    
    # Test that we can now query the models
    try:
        count = AIModel.objects.count()
        print(f"✅ Successfully queried AIModel: {count} records")
        
        # Try to get the first model
        first_model = AIModel.objects.first()
        if first_model:
            print(f"✅ First model: {first_model.name} (ID: {first_model.id})")
        else:
            print("ℹ️  No models found")
            
    except Exception as e:
        print(f"❌ Error querying models: {e}")

if __name__ == '__main__':
    fix_uuid_issues()
