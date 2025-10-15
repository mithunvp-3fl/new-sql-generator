"""
Quick test script to verify schema export functionality
"""

from app.utils.schema_generator import DatabaseSchemaGenerator
from app.core.config import get_settings
import os

settings = get_settings()

print("Testing Schema Export Functionality")
print("="*60)

# Test 1: Export schema to file
print("\nTest 1: Exporting schema to file...")
try:
    schema_gen = DatabaseSchemaGenerator(settings.database_url)
    schema_gen.connect()

    # Create test file path
    test_file = os.path.join(os.getcwd(), "schemas", "test_schema.json")

    print(f"Database URL: {settings.database_url}")
    print(f"Target file: {test_file}")

    # Save schema
    saved_path = schema_gen.save_schema_to_file(test_file)

    print(f"[SUCCESS] Schema saved successfully!")
    print(f"  Saved to: {saved_path}")
    print(f"  File exists: {os.path.exists(saved_path)}")

    if os.path.exists(saved_path):
        file_size = os.path.getsize(saved_path)
        print(f"  File size: {file_size} bytes")

    # Test 2: Load schema from file
    print("\nTest 2: Loading schema from file...")
    schema_gen2 = DatabaseSchemaGenerator(settings.database_url, schema_file=saved_path)
    loaded_schema = schema_gen2.load_schema_from_file()

    print(f"[SUCCESS] Schema loaded successfully!")
    print(f"  Total tables: {loaded_schema['total_tables']}")
    print(f"  Tables: {', '.join(loaded_schema['tables'].keys())}")

    if 'metadata' in loaded_schema:
        print(f"  Exported at: {loaded_schema['metadata']['exported_at']}")

    # Test 3: Generate context from file
    print("\nTest 3: Generating context from file...")
    context = schema_gen2.generate_schema_context_from_file()
    print(f"[SUCCESS] Context generated successfully!")
    print(f"  Context length: {len(context)} characters")
    print(f"  First 200 chars: {context[:200]}...")

    print("\n" + "="*60)
    print("All tests passed! [SUCCESS]")
    print("="*60)

except Exception as e:
    print(f"\n[ERROR] Error: {e}")
    import traceback
    traceback.print_exc()
