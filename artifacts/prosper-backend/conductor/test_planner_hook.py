"""
Test Planner Hook — CC2-V2
===========================
Generates test files at decompose time, not after build.
This prevents the builder LLM from seeing test files in its prompt context.
"""
from typing import List, Dict, Any
from dataclasses import dataclass
import json
import os
from pathlib import Path
from .models import GameSystemUnit
from .verification_record import VerificationRecord


@dataclass
class TestPlan:
    """Test plan for a single unit."""
    unit_id: str
    test_file_path: str
    test_content: str
    language: str
    framework: str


def generate_test_plan_for_unit(unit: GameSystemUnit) -> TestPlan:
    """
    Generate a test plan for a unit based on its spec (not implementation).
    This runs immediately after decomposition, before any build call.
    """
    # Determine language and framework from platform
    language, framework = determine_test_stack(unit.platform)

    # Generate test file path
    test_file_path = generate_test_file_path(unit, language)

    # Generate test content based on unit spec
    test_content = generate_test_content(unit, language, framework)

    return TestPlan(
        unit_id=unit.id,
        test_file_path=test_file_path,
        test_content=test_content,
        language=language,
        framework=framework
    )


def determine_test_stack(platform: str) -> tuple[str, str]:
    """Determine testing language and framework based on platform."""
    platform_map = {
        "godot+gdscript": ("gdscript", "gut"),
        "roblox+lua": ("luau", "testez"),
        "phaser+js": ("javascript", "vitest"),
        "pygame": ("python", "pytest"),
        "unity+csharp": ("csharp", "nunit"),
        "generic": ("python", "pytest")
    }
    return platform_map.get(platform, ("python", "pytest"))


def generate_test_file_path(unit: GameSystemUnit, language: str) -> str:
    """Generate appropriate test file path based on unit and language."""
    extensions = {
        "python": "test.py",
        "gdscript": "test.gd",
        "luau": "test.spec.lua",
        "javascript": "test.js",
        "csharp": "Tests.cs"
    }
    ext = extensions.get(language, "test.py")

    # Generate path based on unit type
    if unit.platform_layer == "backend":
        return f"tests/{unit.id}_test.{ext}"
    else:
        return f"client/tests/{unit.id}_test.{ext}"


def generate_test_content(unit: GameSystemUnit, language: str, framework: str) -> str:
    """
    Generate test content based on unit spec, not implementation.
    This creates tests that verify the unit's intended behavior.
    """
    # Base test template
    templates = {
        "python": generate_python_test,
        "gdscript": generate_gdscript_test,
        "luau": generate_luau_test,
        "javascript": generate_javascript_test,
        "csharp": generate_csharp_test
    }

    generator = templates.get(language, generate_python_test)
    return generator(unit, framework)


def generate_python_test(unit: GameSystemUnit, framework: str) -> str:
    """Generate Python test using pytest."""
    test_code = f"""
# Auto-generated test for {unit.id} - DO NOT EDIT
# Generated from spec at decompose time

import pytest
from {unit.id.replace('-', '_')} import {unit.title.replace(' ', '_')}


class Test{unit.title.replace(' ', '')}:
"""

    # Add basic functionality tests based on unit description
    if "combat" in unit.id or "damage" in unit.description.lower():
        test_code += """
    def test_damage_calculation(self):
        # Test that damage calculation produces expected results
        result = calculate_damage(attacker_stats={{'power': 10}}, defender_stats={{'defense': 5}})
        assert isinstance(result, (int, float))
        assert result >= 0, "Damage should not be negative"

    def test_damage_with_critical_hit(self):
        # Test critical hit calculation
        result = calculate_damage(attacker_stats={{'power': 10, 'crit_chance': 1.0}}, defender_stats={{'defense': 5}})
        assert result > 5, "Critical hit should deal more than base damage"
"""

    elif "inventory" in unit.id or "item" in unit.description.lower():
        test_code += """
    def test_item_addition(self):
        # Test adding items to inventory
        inventory = Inventory()
        initial_count = len(inventory.items)

        inventory.add_item({"id": "health_potion", "quantity": 1})
        assert len(inventory.items) == initial_count + 1

    def test_item_removal(self):
        # Test removing items from inventory
        inventory = Inventory()
        inventory.add_item({"id": "health_potion", "quantity": 2})

        removed = inventory.remove_item("health_potion", 1)
        assert removed == 1
        assert inventory.get_item_quantity("health_potion") == 1
"""

    elif "economy" in unit.id or "currency" in unit.description.lower():
        test_code += """
    def test_currency_transaction(self):
        # Test currency transactions
        economy = EconomySystem()
        economy.add_currency("player1", "gold", 100)

        result = economy.transfer_currency("player1", "player2", "gold", 50)
        assert result is True
        assert economy.get_currency("player1", "gold") == 50
        assert economy.get_currency("player2", "gold") == 50

    def test_insufficient_funds(self):
        # Test handling insufficient funds
        economy = EconomySystem()
        economy.add_currency("player1", "gold", 30)

        result = economy.transfer_currency("player1", "player2", "gold", 50)
        assert result is False
        assert economy.get_currency("player1", "gold") == 30
"""

    else:
        # Generic functionality test
        test_code += """
    def test_basic_functionality(self):
        # Test basic unit functionality
        system = {unit.title.replace(' ', '')}System()
        result = system.initialize()
        assert result is True, "System should initialize successfully"

    def test_error_handling(self):
        # Test error handling
        system = {unit.title.replace(' ', '')}System()

        # Test with invalid input
        with pytest.raises(ValueError):
            system.process_invalid_input(None)
"""

    test_code += """

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
"""

    return test_code


def generate_gdscript_test(unit: GameSystemUnit, framework: str) -> str:
    """Generate GDScript test using GUT framework."""
    test_code = f"""
# Auto-generated GUT test for {unit.id}
# Generated from spec at decompose time

extends "res://addons/gut/test.gd"

func test_{unit.id.replace('-', '_')}():
"""

    if "player" in unit.id or "movement" in unit.description.lower():
        test_code += """	# Test player movement system
	var player = Player.new()
	add_child(player)

	# Test initial position
	assert_eq(player.position, Vector2(0, 0))

	# Test movement
	player.move(Vector2(10, 5))
	assert_eq(player.position, Vector2(10, 5))

	# Test velocity calculation
	player.set_velocity(Vector2(100, 50))
	yield(player, "physics_frame")
	assert_ge(player.position.x, 100)
"""

    elif "combat" in unit.id or "damage" in unit.description.lower():
        test_code += """	# Test combat system
	var combat = CombatSystem.new()
	add_child(combat)

	var attacker = {"power": 10, "crit_chance": 0.2}
	var defender = {"defense": 5, "health": 100}

	var damage = combat.calculate_damage(attacker, defender)
	assert_ge(damage, 0, "Damage should not be negative")
	assert_le(damage, 15, "Damage should be within expected range")
"""

    else:
        test_code += """	# Test basic system initialization
	var system = {unit.title.replace(' ', '')}System.new()
	add_child(system)

	var initialized = system.initialize()
	assert_true(initialized, "System should initialize successfully")
"""

    test_code += """
	pass
"""

    return test_code


def generate_luau_test(unit: GameSystemUnit, framework: str) -> str:
    """Generate Luau test using TestEZ framework."""
    test_code = f"""
-- Auto-generated TestEZ test for {unit.id}
-- Generated from spec at decompose time

local TestEZ = require(script.Parent.Parent.TestEZ)
local test = TestEZ.TestSuite.new("{unit.title} Tests")
"""

    if "datastore" in unit.id or "persistence" in unit.description.lower():
        test_code += """
-- Test DataStore operations
local function testDataStoreOperations()
    local dataStore = require(script.Parent.DataStoreService)

    -- Test set and get
    dataStore:setAsync("test_key", "test_value")
    local value = dataStore:getAsync("test_key")

    test:expect(value).to.equal("test_value")

    -- Test update
    dataStore:setAsync("test_key", "updated_value")
    local updatedValue = dataStore:getAsync("test_key")
    test:expect(updatedValue).to.equal("updated_value")

    -- Test removal
    dataStore:removeAsync("test_key")
    local removedValue = dataStore:getAsync("test_key")
    test:expect(removedValue).to.equal(nil)
end
"""

    elif "remote" in unit.id or "network" in unit.description.lower():
        test_code += """
-- Test RemoteEvent functionality
local function testRemoteEvent()
    local ReplicatedStorage = game:GetService("ReplicatedStorage")
    local remoteEvent = Instance.new("RemoteEvent")
    remoteEvent.Name = "TestEvent"
    remoteEvent.Parent = ReplicatedStorage

    local fired = false
    local connection = remoteEvent.OnServerEvent:Connect(function(player, message)
        fired = true
        test:expect(message).to.equal("test_message")
    end)

    -- Simulate client firing event
    remoteEvent:FireServer("test_message")

    test:expect(fired).to.equal(true)
    connection:Disconnect()
end
"""

    else:
        test_code += """
-- Test basic system functionality
local function testBasicFunctionality()
    local system = require(script.Parent.{unit.title.replace(' ', '')}System)

    local success, result = pcall(function()
        return system.initialize()
    end)

    test:expect(success).to.equal(true)
    test:expect(result).to.equal(true)
end
"""

    test_code += """
return test
"""

    return test_code


def generate_javascript_test(unit: GameSystemUnit, framework: str) -> str:
    """Generate JavaScript test using Vitest."""
    test_code = f"""
// Auto-generated Vitest test for {unit.id}
// Generated from spec at decompose time

import {{ describe, it, expect }} from 'vitest'
import {{ {unit.title.replace(' ', '')}System }} from './{unit.id}'

describe('{unit.title} System', () => {{
"""

    if "phaser" in unit.platform and ("physics" in unit.description.lower() or "collision" in unit.description.lower()):
        test_code += """
  it('should handle physics collisions correctly', () => {
    const system = new {unit.title.replace(' ', '')}System()

    const sprite1 = {{ x: 100, y: 100, width: 50, height: 50 }}
    const sprite2 = {{ x: 120, y: 120, width: 50, height: 50 }}

    const collision = system.checkCollision(sprite1, sprite2)
    expect(collision).toBe(true)
  })

  it('should handle non-colliding objects', () => {
    const system = new {unit.title.replace(' ', '')}System()

    const sprite1 = {{ x: 0, y: 0, width: 50, height: 50 }}
    const sprite2 = {{ x: 200, y: 200, width: 50, height: 50 }}

    const collision = system.checkCollision(sprite1, sprite2)
    expect(collision).toBe(false)
  })
"""

    elif "inventory" in unit.id or "item" in unit.description.lower():
        test_code += """
  it('should add items to inventory', () => {
    const inventory = new {unit.title.replace(' ', '')}System()

    inventory.addItem('health_potion', 3)
    expect(inventory.getItemCount('health_potion')).toBe(3)
  })

  it('should remove items from inventory', () => {
    const inventory = new {unit.title.replace(' ', '')}System()
    inventory.addItem('health_potion', 5)

    inventory.removeItem('health_potion', 2)
    expect(inventory.getItemCount('health_potion')).toBe(3)
  })
"""

    else:
        test_code += """
  it('should initialize correctly', () => {
    const system = new {unit.title.replace(' ', '')}System()
    const result = system.initialize()
    expect(result).toBe(true)
  })

  it('should handle error conditions gracefully', () => {
    const system = new {unit.title.replace(' ', '')}System()

    expect(() => system.handleInvalidInput(null)).toThrow()
  })
"""

    test_code += """})
"""

    return test_code


def generate_csharp_test(unit: GameSystemUnit, framework: str) -> str:
    """Generate C# test using NUnit."""
    test_code = f"""
// Auto-generated NUnit test for {unit.id}
// Generated from spec at decompose time

using NUnit.Framework;
using UnityEngine;

[TestFixture]
public class {unit.title.replace(' ', '')}SystemTests
{{
"""

    if "unity" in unit.platform and ("physics" in unit.description.lower() or "rigidbody" in unit.description.lower()):
        test_code += """
    [Test]
    public void TestPhysicsCollisionDetection()
    {
        // Create test objects
        GameObject obj1 = new GameObject("TestObject1");
        GameObject obj2 = new GameObject("TestObject2");

        Rigidbody rb1 = obj1.AddComponent<Rigidbody>();
        Rigidbody rb2 = obj2.AddComponent<Rigidbody>();

        obj1.transform.position = new Vector3(0, 0, 0);
        obj2.transform.position = new Vector3(1, 0, 0);

        // Test collision detection
        bool collisionDetected = Physics.CheckSphere(
            obj1.transform.position,
            1f,
            LayerMask.GetMask("Default")
        );

        Assert.IsTrue(collisionDetected);

        Object.Destroy(obj1);
        Object.Destroy(obj2);
    }
"""

    elif "ai" in unit.id or "behavior" in unit.description.lower():
        test_code += """
    [Test]
    public void TestAIBehaviorTree()
    {
        // Create AI system
        var aiSystem = new {unit.title.replace(' ', '')}System();

        // Test behavior tree execution
        var behaviorResult = aiSystem.ExecuteBehaviorTree("patrol");

        Assert.IsNotNull(behaviorResult);
        Assert.AreEqual(BehaviorStatus.Success, behaviorResult.Status);
    }
"""

    else:
        test_code += """
    [Test]
    public void TestSystemInitialization()
    {
        // Test basic system initialization
        var system = new {unit.title.replace(' ', '')}System();

        bool initialized = system.Initialize();
        Assert.IsTrue(initialized);
    }

    [Test]
    public void TestErrorHandling()
    {
        // Test error handling
        var system = new {unit.title.replace(' ', '')}System();

        Assert.Throws<System.ArgumentException>(() => system.ProcessInvalidInput(null));
    }
"""

    test_code += """}
"""

    return test_code


def hook_into_game_decomposer():
    """
    Hook the test planner into the GameDecomposer.
    This ensures tests are generated at decompose time.
    """
    # Import here to avoid circular imports
    from .decomposer import GameDecomposer

    original_decompose = GameDecomposer.decompose

    async def decomposed_with_tests(self, *args, **kwargs):
        # First, get the original decomposition result — (systems, frontend_plan).
        result = await original_decompose(self, *args, **kwargs)
        systems, frontend_plan = result if isinstance(result, tuple) else (result, {})

        # Generate test plans for each system
        test_plans = []
        for system in systems:
            test_plan = generate_test_plan_for_unit(system)
            test_plans.append(test_plan)

            # Store test plan reference in the system
            system.test_plan = test_plan

        return systems, frontend_plan

    # Monkey patch the decompose method
    GameDecomposer.decompose = decomposed_with_tests


def write_test_files(test_plans: List[TestPlan], output_dir: str = "generated_tests") -> Dict[str, str]:
    """
    Write test files to disk.
    Returns mapping of unit_id to test file path.
    """
    os.makedirs(output_dir, exist_ok=True)

    test_file_map = {}

    for plan in test_plans:
        full_path = os.path.join(output_dir, plan.test_file_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        with open(full_path, 'w') as f:
            f.write(plan.test_content)

        test_file_map[plan.unit_id] = full_path

    return test_file_map


def ensure_builder_never_sees_tests():
    """
    Verify that test files are not included in builder prompts.
    This is a critical security check for the redesign.
    """
    # This would be implemented in the prompt assembly code
    # For now, we document the requirement
    pass


# Initialize the hook when this module is imported
hook_into_game_decomposer()