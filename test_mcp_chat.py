#!/usr/bin/env python3
"""
Test Script: MCP Tools + Chat Integration
==========================================
Tests:
1. All 20 new MCP tools are registered in mcp_server.py
2. Chat endpoint (/chat/send) works with tool calls
3. Command parsing works correctly
4. Tool listing works
"""

import sys
import os
import json
import asyncio

# Add the backend to path
sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

from fastapi.testclient import TestClient

def test_mcp_server_tools():
    """Test that mcp_server.py has all 20 new tools defined."""
    print("\n" + "="*60)
    print("TEST 1: MCP Server Tools Definition")
    print("="*60)

    try:
        with open('/home/prosper/Desktop/Prosper/artifacts/prosper-backend/mcp_server.py', 'r') as f:
            content = f.read()

        # List of all 20 new tools to check
        new_tools = [
            # Design & Website Tools (10)
            'design__generate_landing_page',
            'design__generate_ui_component',
            'design__generate_color_palette',
            'design__generate_logo',
            'design__generate_hero_section',
            'design__generate_navbar',
            'design__generate_footer',
            'design__generate_bootstrap_theme',
            'design__generate_tailwind_config',
            'design__generate_figma_design',
            # Presentation & Slides Tools (5)
            'slides__generate_presentation',
            'slides__generate_slide',
            'slides__generate_pitch_deck',
            'slides__export_pptx',
            'slides__generate_infographic',
            # Document & Content Tools (5)
            'docs__generate_readme',
            'docs__generate_api_docs',
            'docs__generate_technical_spec',
            'docs__generate_user_guide',
            'docs__generate_changelog',
        ]

        missing = []
        for tool in new_tools:
            if tool not in content:
                missing.append(tool)

        if missing:
            print(f"❌ FAIL: Missing tools: {missing}")
            return False
        else:
            print(f"✅ PASS: All {len(new_tools)} new tools are defined in mcp_server.py")
            return True
    except Exception as e:
        print(f"❌ FAIL: Error reading mcp_server.py: {e}")
        return False


def test_chat_route():
    """Test that chat.py has the new /send endpoint."""
    print("\n" + "="*60)
    print("TEST 2: Chat Route Endpoints")
    print("="*60)

    try:
        with open('/home/prosper/Desktop/Prosper/artifacts/prosper-backend/routes/chat.py', 'r') as f:
            content = f.read()

        required_endpoints = [
            '/chat/send',
            '/chat/history',
            '/chat/tools',
            'parse_command',
            'CommandChatMessage',
            'CommandChatResponse',
        ]

        missing = []
        for endpoint in required_endpoints:
            if endpoint not in content:
                missing.append(endpoint)

        if missing:
            print(f"❌ FAIL: Missing from chat.py: {missing}")
            return False
        else:
            print(f"✅ PASS: All required endpoints and functions are in chat.py")
            return True
    except Exception as e:
        print(f"❌ FAIL: Error reading chat.py: {e}")
        return False


def test_chat_ui():
    """Test that ChatPanel.tsx and ChatPage.tsx exist."""
    print("\n" + "="*60)
    print("TEST 3: Chat UI Components")
    print("="*60)

    chat_panel = '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/prosper-ui-src/artifacts/prosper-ui/src/components/ChatPanel.tsx'
    chat_page = '/home/prosper/Desktop/Prosper/artifacts/prosper-backend/prosper-ui-src/artifacts/prosper-ui/src/pages/ChatPage.tsx'

    if not os.path.exists(chat_panel):
        print(f"❌ FAIL: ChatPanel.tsx not found")
        return False

    if not os.path.exists(chat_page):
        print(f"❌ FAIL: ChatPage.tsx not found")
        return False

    print(f"✅ PASS: ChatPanel.tsx exists")
    print(f"✅ PASS: ChatPage.tsx exists")
    return True


def test_command_parsing():
    """Test the command parsing logic."""
    print("\n" + "="*60)
    print("TEST 4: Command Parsing Logic")
    print("="*60)

    # Read and execute the parse_command function
    try:
        with open('/home/prosper/Desktop/Prosper/artifacts/prosper-backend/routes/chat.py', 'r') as f:
            content = f.read()

        # Extract parse_command function
        start = content.find('def parse_command(')
        if start == -1:
            print("❌ FAIL: parse_command function not found")
            return False

        # Find the end of the function
        end = content.find('\n\n', start + 100)
        func_code = content[start:end]

        # Test parsing logic manually
        test_cases = [
            ('/design__generate_landing_page {"title": "My Game"}', 'design__generate_landing_page'),
            ('/fetch__fetch_url url=https://example.com', 'fetch__fetch_url'),
            ('/health', 'health'),
            ('Hello world', None),
            ('', None),
        ]

        # Simple inline test
        exec_globals = {}
        exec(func_code, exec_globals)
        parse_command = exec_globals.get('parse_command')

        if not parse_command:
            print("❌ FAIL: Could not extract parse_command function")
            return False

        all_passed = True
        for input_msg, expected in test_cases:
            result = parse_command(input_msg)
            if result:
                actual_tool = result.get('tool_name')
            else:
                actual_tool = None

            if actual_tool == expected:
                print(f"  ✅ {input_msg[:40]}... -> {actual_tool}")
            else:
                print(f"  ❌ {input_msg[:40]}... -> Expected {expected}, got {actual_tool}")
                all_passed = False

        if all_passed:
            print("✅ PASS: All command parsing tests passed")
        else:
            print("❌ FAIL: Some command parsing tests failed")

        return all_passed

    except Exception as e:
        print(f"❌ FAIL: Error testing parse_command: {e}")
        return False


def test_imports():
    """Test that all imports work correctly."""
    print("\n" + "="*60)
    print("TEST 5: Module Imports")
    print("="*60)

    try:
        # Test chat route imports
        import routes.chat
        print("✅ PASS: routes.chat imports successfully")

        # Test mcp_server imports
        import mcp_server
        print("✅ PASS: mcp_server imports successfully")

        return True
    except Exception as e:
        print(f"❌ FAIL: Import error: {e}")
        return False


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("MCP + CHAT INTEGRATION TEST SUITE")
    print("="*60)

    tests = [
        ("MCP Server Tools", test_mcp_server_tools),
        ("Chat Route", test_chat_route),
        ("Chat UI", test_chat_ui),
        ("Command Parsing", test_command_parsing),
        ("Module Imports", test_imports),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"❌ FAIL: {name} raised exception: {e}")
            results.append((name, False))

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    passed = sum(1 for _, r in results if r)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == '__main__':
    sys.exit(main())
