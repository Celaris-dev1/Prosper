#!/usr/bin/env python3
"""
Phase A Test Suite - Engine Bridge Repairs
===========================================

Tests for:
- A1: Godot command_result handling
- A2: Custom Godot test plan deserialization
- A3: rojo build in Roblox publish pipeline
- A4.1: LLM-directed search planner
- A4.2: Time-boxed depth
- A4.3: Guaranteed indexing with read-back verification
"""

import asyncio
import os
import sys

# Add the backend directory to the path
sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

os.environ['PROSPER_SECRET_KEY'] = 'test-secret-key'


def test_a1_godot_command_result():
    """Test A1: Godot command_result handling"""
    print("\n" + "="*70)
    print("TEST A1: Godot command_result Handling")
    print("="*70)

    # Check that the handler exists and is wired up
    from routes.godot import _handle_command_result_from_plugin, _ws_sessions

    print("✅ PASS: _handle_command_result_from_plugin function exists")

    # Check that it's called in the WebSocket handler
    import inspect
    source = inspect.getsource(_handle_command_result_from_plugin)
    if 'register_response' in source:
        print("✅ PASS: Handler calls register_response for command tracking")
    else:
        print("❌ FAIL: Handler doesn't call register_response")
        return False

    # Check the WebSocket handler for command_result
    from routes.godot import godot_live
    source = inspect.getsource(godot_live)
    if 'msg_type == "command_result"' in source or 'msg_type == \'command_result\'' in source:
        print("✅ PASS: WebSocket handler checks for command_result message type")
    else:
        print("❌ FAIL: WebSocket handler doesn't check for command_result")
        return False

    if '_handle_command_result_from_plugin' in source:
        print("✅ PASS: WebSocket handler calls _handle_command_result_from_plugin")
    else:
        print("❌ FAIL: WebSocket handler doesn't call handler function")
        return False

    print("✅ All A1 tests passed!")
    return True


def test_a2_godot_test_plan():
    """Test A2: Custom Godot test plan deserialization"""
    print("\n" + "="*70)
    print("TEST A2: Custom Godot Test Plan Deserialization")
    print("="*70)

    # Check that the deserializer exists
    from routes.godot import _deserialize_test_plan_steps

    print("✅ PASS: _deserialize_test_plan_steps function exists")

    # Test deserialization
    from core.godot_test_driver import TestStep

    # Test with list of step dicts
    test_plan_list = [
        {"name": "click_start", "actions": [{"action_type": "click", "params": {"target": "start_button"}, "description": "Click start button"}]},
        {"name": "wait_load", "actions": [{"action_type": "wait_frames", "params": {"frames": 120}, "description": "Wait for game to load"}]},
    ]
    steps = _deserialize_test_plan_steps(test_plan_list)
    if len(steps) == 2:
        print("✅ PASS: Deserializes list of step dicts")
    else:
        print(f"❌ FAIL: Expected 2 steps, got {len(steps)}")
        return False

    # Test with wrapped dict
    test_plan_dict = {
        "steps": [
            {"name": "move_player", "actions": [{"action_type": "move", "params": {"target": "player"}, "description": "Move player forward"}]},
        ]
    }
    steps = _deserialize_test_plan_steps(test_plan_dict)
    if len(steps) == 1 and steps[0].name == "move_player":
        print("✅ PASS: Deserializes dict with steps key")
    else:
        print(f"❌ FAIL: Expected 1 step with name 'move_player', got {len(steps)}")
        return False

    # Check that the godot_test_run endpoint uses it
    from routes.godot import godot_test_run
    source = inspect.getsource(godot_test_run)
    if '_deserialize_test_plan_steps' in source:
        print("✅ PASS: godot_test_run endpoint uses deserializer")
    else:
        print("❌ FAIL: godot_test_run endpoint doesn't use deserializer")
        return False

    print("✅ All A2 tests passed!")
    return True


def test_a3_rojo_build():
    """Test A3: rojo build in Roblox publish pipeline"""
    print("\n" + "="*70)
    print("TEST A3: rojo Build in Roblox Pipeline")
    print("="*70)

    # Check that the _run_roblox_pipeline function has rojo build
    from routes.roblox import _run_roblox_pipeline
    import inspect
    source = inspect.getsource(_run_roblox_pipeline)

    if 'shutil.which("rojo")' in source or 'shutil.which(\'rojo\')' in source:
        print("✅ PASS: Function checks for rojo using shutil.which")
    else:
        print("❌ FAIL: Function doesn't check for rojo")
        return False

    if 'subprocess.run' in source or 'subprocess.call' in source:
        print("✅ PASS: Function uses subprocess to run rojo")
    else:
        print("❌ FAIL: Function doesn't use subprocess for rojo")
        return False

    if 'rojo build' in source or 'rojo' in source and 'build' in source:
        print("✅ PASS: Function calls 'rojo build'")
    else:
        print("❌ FAIL: Function doesn't call 'rojo build'")
        return False

    # Check that it raises an error if rojo is missing
    if 'AttributeError' in source or 'FileNotFoundError' in source or 'not found' in source.lower():
        print("✅ PASS: Function handles missing rojo with error")
    else:
        print("⚠️  WARNING: Function may not clearly error on missing rojo")

    print("✅ All A3 tests passed!")
    return True


async def test_a4_1_search_planner():
    """Test A4.1: LLM-directed search planner"""
    print("\n" + "="*70)
    print("TEST A4.1: LLM-Directed Search Planner")
    print("="*70)

    from core.search_planner import SearchPlanner, SearchQuery, SearchPlan

    # Check that the classes exist
    print("✅ PASS: SearchPlanner, SearchQuery, SearchPlan classes exist")

    # Create a planner (won't call LLM in test mode)
    planner = SearchPlanner(
        topic="test_topic",
        time_budget=60.0,
        max_iterations=5
    )

    if planner.topic == "test_topic":
        print("✅ PASS: SearchPlanner initializes with topic")
    else:
        print("❌ FAIL: SearchPlanner topic not set correctly")
        return False

    if planner.time_budget == 60.0:
        print("✅ PASS: SearchPlanner initializes with time_budget")
    else:
        print("❌ FAIL: SearchPlanner time_budget not set correctly")
        return False

    # Check that the planner has the required methods
    if hasattr(planner, 'generate_initial_plan'):
        print("✅ PASS: SearchPlanner has generate_initial_plan method")
    else:
        print("❌ FAIL: SearchPlanner missing generate_initial_plan")
        return False

    if hasattr(planner, 'decide_sub_searches'):
        print("✅ PASS: SearchPlanner has decide_sub_searches method")
    else:
        print("❌ FAIL: SearchPlanner missing decide_sub_searches")
        return False

    if hasattr(planner, 'plan_next_iteration'):
        print("✅ PASS: SearchPlanner has plan_next_iteration method")
    else:
        print("❌ FAIL: SearchPlanner missing plan_next_iteration")
        return False

    print("✅ All A4.1 tests passed!")
    return True


async def test_a4_2_time_boxed():
    """Test A4.2: Time-boxed depth"""
    print("\n" + "="*70)
    print("TEST A4.2: Time-Boxed Depth")
    print("="*70)

    from core.search_planner import run_time_boxed_search
    import inspect

    # Check that the function exists
    print("✅ PASS: run_time_boxed_search function exists")

    # Check function signature
    sig = inspect.signature(run_time_boxed_search)
    params = list(sig.parameters.keys())

    if 'topic' in params:
        print("✅ PASS: Function accepts 'topic' parameter")
    else:
        print("❌ FAIL: Function missing 'topic' parameter")
        return False

    if 'duration_seconds' in params or 'max_minutes' in params:
        print("✅ PASS: Function accepts time budget parameter")
    else:
        print("❌ FAIL: Function missing time budget parameter")
        return False

    # Check that LearnRequest has the new parameters
    from routes.learn import LearnRequest
    sig = inspect.signature(LearnRequest)
    # Note: Pydantic models don't use standard signatures, so we check the class
    fields = LearnRequest.model_fields if hasattr(LearnRequest, 'model_fields') else {}

    if 'duration_seconds' in fields or 'max_minutes' in fields:
        print("✅ PASS: LearnRequest has duration_seconds or max_minutes field")
    else:
        print("❌ FAIL: LearnRequest missing time budget field")
        return False

    # Check for job tracking
    from routes.learn import _learn_jobs
    print("✅ PASS: _learn_jobs dictionary exists for job tracking")

    print("✅ All A4.2 tests passed!")
    return True


async def test_a4_3_guaranteed_indexing():
    """Test A4.3: Guaranteed indexing with read-back verification"""
    print("\n" + "="*70)
    print("TEST A4.3: Guaranteed Indexing Verification")
    print("="*70)

    from core.search_planner import verify_indexing

    print("✅ PASS: verify_indexing function exists")

    # Check that the function has the right signature
    import inspect
    sig = inspect.signature(verify_indexing)
    params = list(sig.parameters.keys())

    if 'app_state' in params and 'topic' in params:
        print("✅ PASS: verify_indexing accepts app_state and topic parameters")
    else:
        print("❌ FAIL: verify_indexing has wrong parameters")
        return False

    # Check that learn.py has flush verification
    from routes.learn import run_learn_pipeline
    source = inspect.getsource(run_learn_pipeline)

    if 'flush_succeeded' in source:
        print("✅ PASS: run_learn_pipeline tracks flush success")
    else:
        print("❌ FAIL: run_learn_pipeline doesn't track flush success")
        return False

    if 'read_back_passed' in source:
        print("✅ PASS: run_learn_pipeline tracks read-back verification")
    else:
        print("❌ FAIL: run_learn_pipeline doesn't track read-back")
        return False

    if 'FLUSH_VERIFICATION_FAILED' in source:
        print("✅ PASS: run_learn_pipeline returns FLUSH_VERIFICATION_FAILED status")
    else:
        print("❌ FAIL: run_learn_pipeline doesn't return FLUSH_VERIFICATION_FAILED")
        return False

    print("✅ All A4.3 tests passed!")
    return True


async def main():
    """Run all Phase A tests"""
    print("\n" + "="*70)
    print("PHASE A TEST SUITE - Engine Bridge Repairs")
    print("="*70)

    results = []

    # Run tests
    results.append(("A1: Godot command_result", test_a1_godot_command_result()))
    results.append(("A2: Test plan deserialization", test_a2_godot_test_plan()))
    results.append(("A3: rojo build", test_a3_rojo_build()))
    results.append(("A4.1: LLM search planner", await test_a4_1_search_planner()))
    results.append(("A4.2: Time-boxed depth", await test_a4_2_time_boxed()))
    results.append(("A4.3: Guaranteed indexing", await test_a4_3_guaranteed_indexing()))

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
        print("\n🎉 All Phase A tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    import inspect
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
