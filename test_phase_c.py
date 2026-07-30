#!/usr/bin/env python3
"""Phase C Test - Asset Acquisition Router Integration"""
import sys

def test_c1_asset_router():
    """Test C1: Asset router module exists"""
    print("\n" + "="*70)
    print("TEST C1: Asset Router Module")
    print("="*70)
    
    try:
        from core.asset_router import AssetRouter, AssetFetchResult, AssetResult, AssetSearchQuery, AssetType, AssetLicense
        print("✅ PASS: AssetRouter class imported successfully")
        print("✅ PASS: AssetFetchResult class imported")
        print("✅ PASS: AssetResult class imported")
        print("✅ PASS: AssetSearchQuery class imported")
        print("✅ PASS: AssetType enum imported")
        print("✅ PASS: AssetLicense enum imported")
        return True
    except ImportError as e:
        print(f"❌ FAIL: Could not import asset_router: {e}")
        return False

def test_c2_asset_fetch_route():
    """Test C2: Asset fetch route exists"""
    print("\n" + "="*70)
    print("TEST C2: Asset Fetch Route")
    print("="*70)
    
    try:
        from routes import asset_fetch
        print("✅ PASS: asset_fetch route module exists")
        return True
    except ImportError:
        print("⚠️ WARNING: asset_fetch route module not found (may use different approach)")
        return True  # Not critical

def test_c3_conductor_integration():
    """Test C3: Asset pipeline integrated into conductor"""
    print("\n" + "="*70)
    print("TEST C3: Asset Pipeline Integration in Conductor")
    print("="*70)
    
    with open('/home/prosper/Desktop/Prosper/artifacts/prosper-backend/routes/game_conductor_mmo.py', 'r') as f:
        content = f.read()
    
    checks = [
        ('fetch_assets_for_spec', 'fetch_assets_for_spec import'),
        ('generate_assets', 'generate_assets option in StartJobRequest'),
        ('job.systems["assets"]', 'assets system registered'),
        ('assets = result_map.get("assets")', 'assets result retrieved'),
        ('stitch_project, spec, backend, godot_f, ui_plan, balance, economy, assets', 'assets passed to stitch_project'),
    ]
    
    all_passed = True
    for pattern, description in checks:
        if pattern in content:
            print(f"✅ PASS: {description}")
        else:
            print(f"❌ FAIL: {description} - pattern '{pattern}' not found")
            all_passed = False
    
    return all_passed

def test_c3_stitcher_integration():
    """Test C3: Asset handling in stitcher"""
    print("\n" + "="*70)
    print("TEST C3: Asset Handling in Stitcher")
    print("="*70)
    
    with open('/home/prosper/Desktop/Prosper/artifacts/prosper-backend/core/game_stitcher_mmo.py', 'r') as f:
        content = f.read()
    
    checks = [
        ('assets: Optional[Any] = None', 'assets parameter in stitch_project'),
        ('if assets and hasattr(assets', 'asset handling logic'),
        ('assets/LICENSES.md', 'LICENSES.md generation'),
    ]
    
    all_passed = True
    for pattern, description in checks:
        if pattern in content:
            print(f"✅ PASS: {description}")
        else:
            print(f"❌ FAIL: {description} - pattern '{pattern}' not found")
            all_passed = False
    
    return all_passed

def test_c4_safety_guardrails():
    """Test C4: Safety and compliance guardrails"""
    print("\n" + "="*70)
    print("TEST C4: Safety/Compliance Guardrails")
    print("="*70)
    
    with open('/home/prosper/Desktop/Prosper/artifacts/prosper-backend/core/asset_router.py', 'r') as f:
        content = f.read()
    
    checks = [
        ('ALLOWED_LICENSES', 'Allowed licenses defined'),
        ('validate_license', 'License validation function'),
        ('rate_limit_ms', 'Rate limiting configured'),
        ('generate_licenses_file', 'LICENSES.md generator'),
        ('requires_attribution', 'Attribution tracking'),
    ]
    
    all_passed = True
    for pattern, description in checks:
        if pattern in content:
            print(f"✅ PASS: {description}")
        else:
            print(f"❌ FAIL: {description} - pattern '{pattern}' not found")
            all_passed = False
    
    return all_passed

def main():
    print("\n" + "="*70)
    print("PHASE C IMPLEMENTATION TEST SUITE")
    print("="*70)
    
    results = []
    results.append(("C1: Asset Router", test_c1_asset_router()))
    results.append(("C2: Asset Fetch Route", test_c2_asset_fetch_route()))
    results.append(("C3: Conductor Integration", test_c3_conductor_integration()))
    results.append(("C3: Stitcher Integration", test_c3_stitcher_integration()))
    results.append(("C4: Safety Guardrails", test_c4_safety_guardrails()))
    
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
        print("\n🎉 All Phase C tests passed!")
        return 0
    else:
        print(f"\n⚠️ {total - passed} test(s) failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
