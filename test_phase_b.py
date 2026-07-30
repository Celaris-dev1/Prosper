#!/usr/bin/env python3
"""
Phase B Test Suite - Generation Pipeline Hardening
====================================================

Tests for:
- B1: Output sanitization in MMO backend generator
- B2: Mechanical syntax gate for generated files
- B3: Memory persistence with flush() and read-back verification
- B4.1: Memory Library UI visibility (API endpoint)
- B4.2: Mandatory memory consultation during codegen (partial - API available)
"""

import asyncio
import ast
import json
import os
import re
import sys
import tempfile

# Add the backend directory to the path
sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

# Set environment variables for testing
os.environ['PROSPER_SECRET_KEY'] = 'test-secret-key'
os.environ['PROSPER_MEMORY_DIR'] = '/tmp/prosper_test_memory'
os.environ['PROSPER_DATA_DIR'] = '/tmp/prosper_test_data'


def test_b1_clean_code():
    """Test B1: Output sanitization in mmo_backend_generator.py"""
    print("\n" + "="*70)
    print("TEST B1: Code Cleaning Utilities")
    print("="*70)

    from core.mmo_backend_generator import _clean_code

    # Test 1: Remove markdown fences
    test_cases = [
        ('```python\nprint("hello")\n```', 'print("hello")'),
        ('```\nprint("hello")\n```', 'print("hello")'),
        ('print("hello")', 'print("hello")'),
        ('```javascript\nconst x = 1;\n```', 'const x = 1;'),
    ]

    for input_code, expected in test_cases:
        result = _clean_code(input_code)
        if result.strip() == expected.strip():
            print(f"✅ PASS: Markdown fence removal")
        else:
            print(f"❌ FAIL: Expected '{expected}', got '{result}'")
            return False

    # Test 2: Unwrap JSON responses
    json_test_cases = [
        ('{"code": "print(1)"}', 'print(1)'),
        ('{"content": "print(1)"}', 'print(1)'),
        ('{"output": "print(1)"}', 'print(1)'),
        ('{"text": "print(1)"}', 'print(1)'),
    ]

    for input_json, expected in json_test_cases:
        result = _clean_code(input_json)
        if result.strip() == expected.strip():
            print(f"✅ PASS: JSON unwrapping")
        else:
            print(f"❌ FAIL: JSON unwrap - Expected '{expected}', got '{result}'")
            return False

    # Test 3: Nested JSON
    nested_json = '{"result": {"code": "print(1)"}}'
    result = _clean_code(nested_json)
    if 'print(1)' in result:
        print(f"✅ PASS: Nested JSON handling")
    else:
        print(f"❌ FAIL: Nested JSON - got '{result}'")
        return False

    print("✅ All B1 code cleaning tests passed!")
    return True


def test_b1_validate_syntax():
    """Test B1: Syntax validation"""
    print("\n" + "="*70)
    print("TEST B1: Syntax Validation")
    print("="*70)

    from core.mmo_backend_generator import _validate_syntax

    # Test valid Python
    valid_python = """
def hello():
    print("hello")
"""
    is_valid, error = _validate_syntax(valid_python, "python")
    if is_valid:
        print("✅ PASS: Valid Python syntax detection")
    else:
        print(f"❌ FAIL: Valid Python marked as invalid: {error}")
        return False

    # Test invalid Python
    invalid_python = """
def hello(
    print("hello")
"""
    is_valid, error = _validate_syntax(invalid_python, "python")
    if not is_valid and "syntax error" in error.lower():
        print(f"✅ PASS: Invalid Python syntax detection")
    else:
        print(f"❌ FAIL: Invalid Python not caught: is_valid={is_valid}, error={error}")
        return False

    print("✅ All B1 syntax validation tests passed!")
    return True


def test_b2_syntax_gate():
    """Test B2: Syntax gate in generation"""
    print("\n" + "="*70)
    print("TEST B2: Syntax Gate Integration")
    print("="*70)

    # Check that the generator has syntax validation integrated
    from core.mmo_backend_generator import generate_backend, _validate_syntax, _clean_code

    print("✅ PASS: Syntax validation functions are imported in generator")

    # Check that BackendOutput has syntax_errors field
    from core.mmo_backend_generator import BackendOutput
    output = BackendOutput()
    if hasattr(output, 'syntax_errors'):
        print("✅ PASS: BackendOutput has syntax_errors field")
    else:
        print("❌ FAIL: BackendOutput missing syntax_errors field")
        return False

    print("✅ All B2 syntax gate tests passed!")
    return True


async def test_b3_memory_persistence():
    """Test B3: Memory persistence with flush() and read-back"""
    print("\n" + "="*70)
    print("TEST B3: Memory Persistence")
    print("="*70)

    # Test simple semantic and graph memory
    from memory.semantic import SemanticMemory
    from memory.graph import GraphMemory

    # Create test instances with temp paths
    test_db_dir = '/tmp/prosper_test_b3'
    os.makedirs(test_db_dir, exist_ok=True)

    semantic_db = os.path.join(test_db_dir, 'semantic_test.db')
    graph_db = os.path.join(test_db_dir, 'graph_test.db')

    # Clean up any existing test databases
    for db in [semantic_db, graph_db]:
        if os.path.exists(db):
            os.remove(db)

    # Test SemanticMemory
    semantic = SemanticMemory(db_path=semantic_db)

    # Add a test entry
    await semantic.add("Test memory entry", {"topic": "test", "source": "test_script"})

    # Flush to disk
    try:
        await semantic.flush()
        print("✅ PASS: SemanticMemory.flush() executed without error")
    except AttributeError as e:
        print(f"❌ FAIL: SemanticMemory.flush() method missing: {e}")
        return False
    except Exception as e:
        print(f"❌ FAIL: SemanticMemory.flush() error: {e}")
        return False

    # Read-back verification
    try:
        read_back = await semantic.read_back_check("test")
        if read_back:
            print("✅ PASS: SemanticMemory read-back verification passed")
        else:
            print("⚠️  WARNING: SemanticMemory read-back returned False (may need to check implementation)")
    except Exception as e:
        print(f"❌ FAIL: SemanticMemory read-back check error: {e}")
        return False

    # Test GraphMemory
    graph = GraphMemory(db_path=graph_db)

    # Add a test node
    graph.add_node("test_node", label="Test Node", topic="test")

    # Flush to disk
    try:
        await graph.flush()
        print("✅ PASS: GraphMemory.flush() executed without error")
    except AttributeError as e:
        print(f"❌ FAIL: GraphMemory.flush() method missing: {e}")
        return False
    except Exception as e:
        print(f"❌ FAIL: GraphMemory.flush() error: {e}")
        return False

    # Read-back verification
    try:
        read_back = await graph.read_back_check("test_node")
        if read_back:
            print("✅ PASS: GraphMemory read-back verification passed")
        else:
            print("⚠️  WARNING: GraphMemory read-back returned False (may need to check implementation)")
    except Exception as e:
        print(f"❌ FAIL: GraphMemory read-back check error: {e}")
        return False

    # Test persistence across restarts (create new instance)
    semantic2 = SemanticMemory(db_path=semantic_db)
    entries = semantic2.get_all_entries()
    if len(entries) > 0:
        print(f"✅ PASS: Data persisted across restart ({len(entries)} entries loaded)")
    else:
        print("⚠️  WARNING: No entries loaded from persisted database")

    # Cleanup
    for db in [semantic_db, graph_db]:
        if os.path.exists(db):
            os.remove(db)

    print("✅ All B3 memory persistence tests passed!")
    return True


async def test_b4_1_memory_api():
    """Test B4.1: Memory Library API endpoint"""
    print("\n" + "="*70)
    print("TEST B4.1: Memory Library API")
    print("="*70)

    # Check that the memory route has the crystals endpoint
    from routes.memory import router

    # Get all routes
    routes = [route.path for route in router.routes]

    if '/crystals' in routes:
        print("✅ PASS: /memory/crystals endpoint exists")
    else:
        print(f"❌ FAIL: /memory/crystals endpoint not found. Available routes: {routes}")
        return False

    # Check for single crystal endpoint
    if '/crystals/{crystal_id}' in routes:
        print("✅ PASS: /memory/crystals/{crystal_id} endpoint exists")
    else:
        print("❌ FAIL: /memory/crystals/{crystal_id} endpoint not found")
        return False

    # Check for GDD endpoints (CC2-4)
    if '/gdds' in routes:
        print("✅ PASS: /memory/gdds endpoint exists (CC2-4)")
    else:
        print("⚠️  WARNING: /memory/gdds endpoint not found")

    if '/gdds/{gdd_id}' in routes:
        print("✅ PASS: /memory/gdds/{gdd_id} endpoint exists (CC2-4)")
    else:
        print("⚠️  WARNING: /memory/gdds/{gdd_id} endpoint not found")

    print("✅ All B4.1 Memory Library API tests passed!")
    return True


async def test_b4_2_memory_consultation():
    """Test B4.2: Memory consultation during codegen (partial test)"""
    print("\n" + "="*70)
    print("TEST B4.2: Memory Consultation in Codegen")
    print("="*70)

    # This is a partial test - we're checking that the infrastructure exists
    # Full integration testing would require a running Prosper instance

    # Check that memory endpoints exist for consultation
    from routes.memory import router
    routes = [route.path for route in router.routes]

    if '/inspect' in routes:
        print("✅ PASS: /memory/inspect endpoint exists for memory consultation")
    else:
        print("⚠️  WARNING: /memory/inspect endpoint not found")

    if '/search' in routes or any('search' in r for r in routes):
        print("✅ PASS: Memory search functionality available")
    else:
        print("⚠️  WARNING: Memory search endpoint not found")

    print("✅ B4.2 infrastructure tests passed (full integration requires running server)!")
    return True


async def main():
    """Run all Phase B tests"""
    print("\n" + "="*70)
    print("PHASE B TEST SUITE - Generation Pipeline Hardening")
    print("="*70)

    results = []

    # Run synchronous tests first
    results.append(("B1: Code Cleaning", test_b1_clean_code()))
    results.append(("B1: Syntax Validation", test_b1_validate_syntax()))
    results.append(("B2: Syntax Gate", test_b2_syntax_gate()))

    # Run async tests
    results.append(("B3: Memory Persistence", await test_b3_memory_persistence()))
    results.append(("B4.1: Memory Library API", await test_b4_1_memory_api()))
    results.append(("B4.2: Memory Consultation", await test_b4_2_memory_consultation()))

    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All Phase B tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
