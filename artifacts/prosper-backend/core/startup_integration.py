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
    
    # Step 2: Validate license
    skip_license = os.getenv("PROSPER_SKIP_LICENSE") or os.getenv("DEBUG")
    if not skip_license:
        logger.info("🔐 Step 2: Validating license...")
        try:
            from core.license_validator import require_valid_license
            if not require_valid_license():
                return False
        except Exception as e:
            logger.error(f"License validation failed: {e}")
            return False
    else:
        logger.info("⏭️  Step 2: License validation skipped (dev mode)")
    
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
