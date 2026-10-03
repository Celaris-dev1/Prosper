"""
Startup Integration
Order of operations on application startup.
"""

import os
import sys
import logging

logger = logging.getLogger(__name__)


def startup_sequence():
    """Run startup sequence in proper order."""
    
    logger.info("\n" + "="*60)
    logger.info("🚀 PROSPER STARTUP SEQUENCE")
    logger.info("="*60 + "\n")
    
    # Step 1: Run setup wizard if needed
    logger.info("📋 Step 1: Checking configuration...")
    try:
        from core.first_run import run_first_time_setup
        if not run_first_time_setup():
            logger.error("Failed setup wizard")
            return False
    except Exception as e:
        logger.warning(f"Setup wizard check failed: {e}")
    
    # Step 2: licence state. The server must still start without a licence (the setup wizard and activation are served from it), so this
    # step reports and never exits: enforcement is the licence gate (core/license_gate.py), which denies every API call without a valid licence.
    from core.release import license_bypass_active, is_release
    if license_bypass_active():
        logger.info("⏭️  Step 2: licence check skipped (developer build)")
    else:
        try:
            from core.license_verifier import check_license
            info = check_license()
            logger.info(f"🔐 Step 2: licensed ({info.tier})")
        except Exception as e:
            logger.warning(f"🔐 Step 2: no valid licence ({e}); the app will serve only the setup wizard until it is activated" + (" [release build]" if is_release() else ""))

    # Step 3: Initialize stabilization features
    logger.info("⚙️  Step 3: Initializing stabilization features...")
    try:
        from core.startup import init_stabilization_features
        init_stabilization_features()
    except Exception as e:
        logger.warning(f"Stabilization init warning: {e}")
    
    # Step 4: Log ready
    logger.info("\n" + "="*60)
    logger.info("✅ PROSPER IS READY")
    logger.info("="*60)
    logger.info("")
    logger.info("📍 Access: http://localhost:8000")
    logger.info("📚 Docs: http://localhost:8000/docs")
    logger.info("")
    
    return True
