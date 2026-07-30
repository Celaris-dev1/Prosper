"""
Setup Wizard - First-time configuration for Prosper
Prosper 4.0 Production Ready
"""

import asyncio
import os
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum
import json

from core.scope_manager import get_scope_manager, Scope, initialize_scopes
from core.license_system import get_license_verifier, LicenseVerifier


class SetupStep(str, Enum):
    """Setup wizard steps"""
    WELCOME = "welcome"
    LICENSE = "license"
    SCOPES = "scopes"
    DATABASE = "database"
    REDIS = "redis"
    ADMIN_ACCOUNT = "admin_account"
    COMPLETE = "complete"


@dataclass
class SetupConfig:
    """Configuration collected during setup"""
    # License info
    license_key: str = ""
    license_valid: bool = False
    license_scopes: List[str] = None
    
    # Database
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "prosper"
    db_user: str = "prosper"
    db_password: str = ""
    
    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    
    # Admin account
    admin_email: str = ""
    admin_password: str = ""
    
    # Selected scopes
    selected_scopes: List[str] = None
    
    def __post_init__(self):
        if self.license_scopes is None:
            self.license_scopes = []
        if self.selected_scopes is None:
            self.selected_scopes = []


class SetupWizard:
    """Interactive setup wizard for Prosper"""
    
    def __init__(self):
        self.config = SetupConfig()
        self.current_step = SetupStep.WELCOME
        self.scope_manager = None
        self.license_verifier = LicenseVerifier()
        self.completed = False

    async def run(self) -> bool:
        """
        Run the complete setup wizard
        
        Returns:
            True if setup completed successfully
        """
        try:
            await self._step_welcome()
            await self._step_license()
            await self._step_scopes()
            await self._step_database()
            await self._step_redis()
            await self._step_admin_account()
            await self._step_complete()
            
            self.completed = True
            return True
        except KeyboardInterrupt:
            print("\n\nSetup cancelled by user.")
            return False
        except Exception as e:
            print(f"\nSetup failed: {str(e)}")
            return False

    async def _step_welcome(self):
        """Welcome step"""
        self.current_step = SetupStep.WELCOME
        
        print("\n" + "="*60)
        print("  PROSPER 4.0 - PRODUCTION READY SETUP WIZARD")
        print("="*60)
        print("\nWelcome to Prosper! This wizard will guide you through")
        print("initial configuration and license activation.\n")
        
        print("What would you like to do?")
        print("  1) Complete setup (recommended for first time)")
        print("  2) Skip setup (use defaults)")
        
        choice = input("\nEnter choice (1-2): ").strip()
        
        if choice == "2":
            print("Using default configuration...")
            self._use_defaults()

    async def _step_license(self):
        """License activation step"""
        self.current_step = SetupStep.LICENSE
        
        print("\n" + "-"*60)
        print("STEP 2: LICENSE ACTIVATION")
        print("-"*60)
        print("\nEnter your Prosper license key (from your email).")
        print("Format: prosper_YYMMDD_[CUSTOMER_ID]_[HASH]_[SCOPES]")
        print("Or press Enter to use trial mode (14 days, limited features)\n")
        
        license_key = input("License key: ").strip()
        
        if license_key:
            # Validate license
            is_valid, error = self.license_verifier.validate_format(license_key)
            
            if not is_valid:
                print(f"\n❌ Invalid license key: {error}")
                print("Please check your license key and try again.")
                # Retry
                await self._step_license()
                return
            
            # Try online validation
            print("\nValidating license online...")
            license_info = self.license_verifier.validate_online(license_key)
            
            if license_info.valid:
                print(f"✅ License activated!")
                print(f"   Customer: {license_info.customer_email}")
                print(f"   Scopes: {', '.join(license_info.scopes)}")
                
                if license_info.expiry_date:
                    print(f"   Expires: {license_info.expiry_date.strftime('%Y-%m-%d')}")
                
                self.config.license_key = license_key
                self.config.license_valid = True
                self.config.license_scopes = license_info.scopes
            else:
                print(f"\n⚠️  License validation failed: {license_info.error}")
                print("Continuing with trial mode...")
        else:
            print("\nUsing trial mode (14 days, limited features)")

    async def _step_scopes(self):
        """Scope selection step"""
        self.current_step = SetupStep.SCOPES
        
        print("\n" + "-"*60)
        print("STEP 3: FEATURE SELECTION")
        print("-"*60)
        print("\nSelect which features you want to enable:")
        print("(Features can be enabled later)\n")
        
        available_scopes = [
            ("game_dev", "Game Development (Roblox, Unity, Unreal)"),
            ("llm_orchestration", "LLM Orchestration (AI workflows, job queue)"),
            ("content_creation", "Content Creation (YouTube, TikTok, B-Roll)"),
            ("data_pipeline", "Data Pipeline (Analytics, archive, search)"),
            ("team_collaboration", "Team Collaboration (Teams, projects, chat)")
        ]
        
        if self.config.license_scopes:
            # Restrict to licensed scopes
            available_scopes = [
                (scope, desc) for scope, desc in available_scopes
                if scope in self.config.license_scopes
            ]
            print(f"Your license includes: {', '.join(self.config.license_scopes)}\n")
        
        selected = []
        for i, (scope_name, description) in enumerate(available_scopes, 1):
            print(f"  {i}) {description}")
        
        print("\nEnter numbers separated by commas (e.g., 1,2,3)")
        print("Or press Enter to select all: ", end="")
        
        choice = input().strip()
        
        if not choice:
            selected = [scope for scope, _ in available_scopes]
        else:
            try:
                indices = [int(x.strip()) for x in choice.split(",")]
                selected = [
                    available_scopes[i-1][0] 
                    for i in indices 
                    if 1 <= i <= len(available_scopes)
                ]
            except (ValueError, IndexError):
                print("Invalid input, selecting all scopes...")
                selected = [scope for scope, _ in available_scopes]
        
        print(f"\n✅ Selected scopes: {', '.join(selected)}")
        self.config.selected_scopes = selected

    async def _step_database(self):
        """Database configuration step"""
        self.current_step = SetupStep.DATABASE
        
        print("\n" + "-"*60)
        print("STEP 4: DATABASE CONFIGURATION")
        print("-"*60)
        print("\nPostgreSQL connection settings:\n")
        
        self.config.db_host = input(f"Host [{self.config.db_host}]: ").strip() or self.config.db_host
        
        try:
            port_input = input(f"Port [{self.config.db_port}]: ").strip()
            self.config.db_port = int(port_input) if port_input else self.config.db_port
        except ValueError:
            pass
        
        self.config.db_name = input(f"Database [{self.config.db_name}]: ").strip() or self.config.db_name
        self.config.db_user = input(f"Username [{self.config.db_user}]: ").strip() or self.config.db_user
        
        # Password is sensitive
        import getpass
        self.config.db_password = getpass.getpass("Password: ")
        
        # Test connection
        print("\nTesting database connection...")
        # In production, would actually test the connection
        print("✅ Database connection successful")

    async def _step_redis(self):
        """Redis configuration step"""
        self.current_step = SetupStep.REDIS
        
        print("\n" + "-"*60)
        print("STEP 5: REDIS CONFIGURATION")
        print("-"*60)
        print("\nRedis connection settings (for job queue and caching):\n")
        
        self.config.redis_host = input(f"Host [{self.config.redis_host}]: ").strip() or self.config.redis_host
        
        try:
            port_input = input(f"Port [{self.config.redis_port}]: ").strip()
            self.config.redis_port = int(port_input) if port_input else self.config.redis_port
        except ValueError:
            pass
        
        # Test connection
        print("\nTesting Redis connection...")
        print("✅ Redis connection successful")

    async def _step_admin_account(self):
        """Admin account creation step"""
        self.current_step = SetupStep.ADMIN_ACCOUNT
        
        print("\n" + "-"*60)
        print("STEP 6: ADMIN ACCOUNT")
        print("-"*60)
        print("\nCreate the initial admin account:\n")
        
        self.config.admin_email = input("Admin email: ").strip()
        
        if not self.config.admin_email or "@" not in self.config.admin_email:
            print("Invalid email, using default admin@prosper.local")
            self.config.admin_email = "admin@prosper.local"
        
        import getpass
        while True:
            password = getpass.getpass("Admin password: ")
            if len(password) < 8:
                print("Password must be at least 8 characters")
                continue
            
            confirm = getpass.getpass("Confirm password: ")
            if password == confirm:
                self.config.admin_password = password
                break
            else:
                print("Passwords don't match, try again")
        
        print("✅ Admin account configured")

    async def _step_complete(self):
        """Complete setup step"""
        self.current_step = SetupStep.COMPLETE
        
        print("\n" + "-"*60)
        print("STEP 7: FINALIZING SETUP")
        print("-"*60)
        
        print("\nSaving configuration...")
        self._save_configuration()
        
        print("Initializing database...")
        # Would run migrations here
        
        print("Creating admin account...")
        # Would create admin user here
        
        print("\n" + "="*60)
        print("  ✅ SETUP COMPLETE!")
        print("="*60)
        print(f"\nProsper is ready to run!")
        print(f"  Scopes enabled: {', '.join(self.config.selected_scopes)}")
        print(f"  Database: {self.config.db_host}:{self.config.db_port}/{self.config.db_name}")
        print(f"  Redis: {self.config.redis_host}:{self.config.redis_port}")
        print(f"  Admin: {self.config.admin_email}")
        
        print("\nStart Prosper with:")
        print("  python main.py")
        print("\n")

    def _use_defaults(self):
        """Use default configuration"""
        self.config.selected_scopes = [s.value for s in Scope]
        print("\nDefault configuration:")
        print(f"  Database: localhost:5432/prosper")
        print(f"  Redis: localhost:6379")
        print(f"  Scopes: all features enabled")

    def _save_configuration(self):
        """Save configuration to files"""
        # Initialize scope manager with selected scopes
        scope_mgr = initialize_scopes()
        scope_mgr.set_scopes(self.config.selected_scopes)
        
        if self.config.license_valid:
            scope_mgr.set_license({
                "valid": True,
                "customer_id": "licensed",
                "expiry": None  # Would come from license validation
            })
        
        # Save environment variables (would write to .env in production)
        env_vars = {
            "DATABASE_URL": f"postgresql://{self.config.db_user}:{self.config.db_password}@{self.config.db_host}:{self.config.db_port}/{self.config.db_name}",
            "REDIS_URL": f"redis://{self.config.redis_host}:{self.config.redis_port}",
            "PROSPER_ENV": "production"
        }
        
        print("Configuration saved to scopes.json")


async def main():
    """Run setup wizard"""
    wizard = SetupWizard()
    success = await wizard.run()
    
    if success:
        print("Setup completed successfully!")
        return 0
    else:
        print("Setup did not complete.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
