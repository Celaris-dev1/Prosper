#!/usr/bin/env python3
"""
Phase A Simple Test - Verify Code Changes Are In Place
======================================================

This test verifies that the Phase A code changes are present in the files
without needing to import and run the full modules.
"""

import os
import re
import sys


def test_a1_godot_command_result():
    """Test A1: Godot command_result handling is in place"""
    print("\n" + "="*70)
    print("TEST A1: Godot command_result Handling")
    print("="*70)

    godot_path = '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/routes/godot.py'
    with open(godot_path, 'r') as f:
        content = f.read()

    # Check for command_result handler
    if 'elif msg_type == "command_result"' in content or "elif msg_type == 'command_result'" in content:
        print("✅ PASS: WebSocket handler checks for command_result")
    else:
        print("❌ FAIL: WebSocket handler doesn't check for command_result")
        return False

    if 'await _handle_command_result_from_plugin(msg)' in content:
        print("✅ PASS: WebSocket handler calls _handle_command_result_from_plugin")
    else:
        print("❌ FAIL: WebSocket handler doesn't call handler")
        return False

    if 'async def _handle_command_result_from_plugin' in content:
        print("✅ PASS: _handle_command_result_from_plugin function exists")
    else:
        print("❌ FAIL: Handler function doesn't exist")
        return False

    if 'register_response(cmd_id, msg)' in content:
        print("✅ PASS: Handler registers command response")
    else:
        print("❌ FAIL: Handler doesn't register response")
        return False

    print("✅ All A1 checks passed!")
    return True


def test_a2_godot_test_plan():
    """Test A2: Custom Godot test plan deserialization is in place"""
    print("\n" + "="*70)
    print("TEST A2: Custom Godot Test Plan Deserialization")
    print("="*70)

    godot_path = '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/routes/godot.py'
    with open(godot_path, 'r') as f:
        content = f.read()

    # Check for deserializer function
    if 'def _deserialize_test_plan_steps' in content:
        print("✅ PASS: _deserialize_test_plan_steps function exists")
    else:
        print("❌ FAIL: Deserializer function doesn't exist")
        return False

    # Check that it's used in godot_test_run
    if '_deserialize_test_plan_steps(req.test_plan)' in content:
        print("✅ PASS: godot_test_run uses deserializer")
    else:
        print("❌ FAIL: godot_test_run doesn't use deserializer")
        return False

    # Check that it handles both list and dict
    if 'isinstance(test_plan, list)' in content:
        print("✅ PASS: Deserializer handles list input")
    else:
        print("❌ FAIL: Deserializer doesn't handle list")
        return False

    if 'test_plan.get("steps"' in content:
        print("✅ PASS: Deserializer handles dict with steps key")
    else:
        print("❌ FAIL: Deserializer doesn't handle dict")
        return False

    # Check that old stub is gone
    if 'steps=[] # simplified; full deserialization omitted for brevity' in content:
        print("❌ FAIL: Old stub still present")
        return False
    else:
        print("✅ PASS: Old stub removed")

    print("✅ All A2 checks passed!")
    return True


def test_a3_rojo_build():
    """Test A3: rojo build is wired into Roblox pipeline"""
    print("\n" + "="*70)
    print("TEST A3: rojo Build in Roblox Pipeline")
    print("="*70)

    roblox_path = '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/routes/roblox.py'
    with open(roblox_path, 'r') as f:
        content = f.read()

    # Check for rojo detection
    if 'shutil.which("rojo")' in content or 'shutil.which(\'rojo\')' in content:
        print("✅ PASS: Code checks for rojo using shutil.which")
    else:
        print("❌ FAIL: Code doesn't check for rojo")
        return False

    # Check for subprocess call
    if 'subprocess.run' in content or 'subprocess.call' in content:
        print("✅ PASS: Code uses subprocess")
    else:
        print("❌ FAIL: Code doesn't use subprocess")
        return False

    # Check for rojo build command
    if 'rojo build' in content or ('rojo' in content and 'build' in content):
        print("✅ PASS: Code calls rojo build")
    else:
        print("❌ FAIL: Code doesn't call rojo build")
        return False

    # Check for error handling
    if 'FileNotFoundError' in content or 'not found' in content.lower():
        print("✅ PASS: Code handles missing rojo")
    else:
        print("⚠️  WARNING: Code may not clearly error on missing rojo")

    print("✅ All A3 checks passed!")
    return True


def test_a4_1_search_planner():
    """Test A4.1: LLM-directed search planner exists"""
    print("\n" + "="*70)
    print("TEST A4.1: LLM-Directed Search Planner")
    print("="*70)

    planner_path = '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/core/search_planner.py'

    if not os.path.exists(planner_path):
        print("❌ FAIL: search_planner.py doesn't exist")
        return False

    with open(planner_path, 'r') as f:
        content = f.read()

    # Check for required classes
    if 'class SearchPlanner:' in content:
        print("✅ PASS: SearchPlanner class exists")
    else:
        print("❌ FAIL: SearchPlanner class doesn't exist")
        return False

    if 'class SearchQuery:' in content:
        print("✅ PASS: SearchQuery class exists")
    else:
        print("❌ FAIL: SearchQuery class doesn't exist")
        return False

    if 'class SearchPlan:' in content:
        print("✅ PASS: SearchPlan class exists")
    else:
        print("❌ FAIL: SearchPlan class doesn't exist")
        return False

    # Check for required methods
    if 'def generate_initial_plan' in content:
        print("✅ PASS: generate_initial_plan method exists")
    else:
        print("❌ FAIL: generate_initial_plan method doesn't exist")
        return False

    if 'def decide_sub_searches' in content:
        print("✅ PASS: decide_sub_searches method exists")
    else:
        print("❌ FAIL: decide_sub_searches method doesn't exist")
        return False

    if 'def plan_next_iteration' in content:
        print("✅ PASS: plan_next_iteration method exists")
    else:
        print("❌ FAIL: plan_next_iteration method doesn't exist")
        return False

    # Check for time-boxed search function
    if 'async def run_time_boxed_search' in content:
        print("✅ PASS: run_time_boxed_search function exists")
    else:
        print("❌ FAIL: run_time_boxed_search function doesn't exist")
        return False

    # Check for verification function
    if 'async def verify_indexing' in content:
        print("✅ PASS: verify_indexing function exists")
    else:
        print("❌ FAIL: verify_indexing function doesn't exist")
        return False

    print("✅ All A4.1 checks passed!")
    return True


def test_a4_2_time_boxed():
    """Test A4.2: Time-boxed parameters in LearnRequest"""
    print("\n" + "="*70)
    print("TEST A4.2: Time-Boxed Depth Parameters")
    print("="*70)

    learn_path = '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/routes/learn.py'
    with open(learn_path, 'r') as f:
        content = f.read()

    # Check for duration_seconds parameter
    if 'duration_seconds' in content:
        print("✅ PASS: duration_seconds parameter added")
    else:
        print("❌ FAIL: duration_seconds parameter not found")
        return False

    # Check for max_minutes parameter
    if 'max_minutes' in content:
        print("✅ PASS: max_minutes parameter added")
    else:
        print("❌ FAIL: max_minutes parameter not found")
        return False

    # Check for use_llm_planner parameter
    if 'use_llm_planner' in content:
        print("✅ PASS: use_llm_planner parameter added")
    else:
        print("❌ FAIL: use_llm_planner parameter not found")
        return False

    # Check for job tracking
    if '_learn_jobs' in content:
        print("✅ PASS: Job tracking dictionary exists")
    else:
        print("❌ FAIL: Job tracking not found")
        return False

    # Check for status endpoint
    if '/jobs/{job_id}/status' in content or 'jobs/{job_id}/status' in content:
        print("✅ PASS: Job status endpoint exists")
    else:
        print("❌ FAIL: Job status endpoint not found")
        return False

    print("✅ All A4.2 checks passed!")
    return True


def test_a4_3_guaranteed_indexing():
    """Test A4.3: Guaranteed indexing with read-back verification"""
    print("\n" + "="*70)
    print("TEST A4.3: Guaranteed Indexing Verification")
    print("="*70)

    learn_path = '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/routes/learn.py'
    with open(learn_path, 'r') as f:
        content = f.read()

    # Check for flush tracking
    if 'flush_succeeded' in content:
        print("✅ PASS: flush_succeeded tracking added")
    else:
        print("❌ FAIL: flush_succeeded tracking not found")
        return False

    # Check for read-back tracking
    if 'read_back_passed' in content:
        print("✅ PASS: read_back_passed tracking added")
    else:
        print("❌ FAIL: read_back_passed tracking not found")
        return False

    # Check for FLUSH_VERIFICATION_FAILED status
    if 'FLUSH_VERIFICATION_FAILED' in content:
        print("✅ PASS: FLUSH_VERIFICATION_FAILED status added")
    else:
        print("❌ FAIL: FLUSH_VERIFICATION_FAILED status not found")
        return False

    # Check for read-back check
    if 'read_back_check' in content or 'read_back_result' in content:
        print("✅ PASS: Read-back verification implemented")
    else:
        print("❌ FAIL: Read-back verification not found")
        return False

    print("✅ All A4.3 checks passed!")
    return True


def main():
    """Run all Phase A tests"""
    print("\n" + "="*70)
    print("PHASE A CODE VERIFICATION TEST SUITE")
    print("="*70)

    results = []

    # Run tests
    results.append(("A1: Godot command_result", test_a1_godot_command_result()))
    results.append(("A2: Test plan deserialization", test_a2_godot_test_plan()))
    results.append(("A3: rojo build", test_a3_rojo_build()))
    results.append(("A4.1: LLM search planner", test_a4_1_search_planner()))
    results.append(("A4.2: Time-boxed depth", test_a4_2_time_boxed()))
    results.append(("A4.3: Guaranteed indexing", test_a4_3_guaranteed_indexing()))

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
        print("\n🎉 All Phase A code changes verified!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
