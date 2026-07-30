"""
First Run - Setup Wizard Trigger
Automatically runs setup wizard if .env doesn't exist.
"""

import os
from pathlib import Path
import sys


def should_run_setup_wizard() -> bool:
    """Check if setup wizard should run."""
    env_file = Path(".env")
    
    # Run wizard if .env doesn't exist
    if not env_file.exists():
        return True
    
    # Or if env vars not set properly
    if not os.getenv("DATABASE_URL") and not os.getenv("ENVIRONMENT"):
        return True
    
    return False


def run_first_time_setup():
    """Run setup wizard if needed."""
    if not should_run_setup_wizard():
        return True

    print("\n" + "="*60)
    print("🚀 Prosper - First Time Setup")
    print("="*60 + "\n")
    
    try:
        from core.setup_wizard_interactive import SetupWizard
        
        wizard = SetupWizard()
        success = wizard.run()
        
        if not success:
            print("\n[!] Setup wizard failed or was cancelled.")
            print("[!] Please run 'python -m core.setup_wizard_interactive' to configure Prosper.")
            return False
        
        # Reload environment variables
        try:
            from dotenv import load_dotenv
            load_dotenv(Path(".env"), override=True)
        except ImportError:
            pass
        
        return True
        
    except Exception as e:
        print(f"\n[!] Error during setup: {e}")
        print("[!] Please configure .env manually or install 'rich' for guided setup")
        print("    pip install rich")
        return False


# This gets called from main.py before FastAPI startup
def ensure_configured():
    """Ensure Prosper is configured before starting."""
    if should_run_setup_wizard():
        if not run_first_time_setup():
            print("\n[!] Prosper is not configured. Exiting.")
            sys.exit(1)
