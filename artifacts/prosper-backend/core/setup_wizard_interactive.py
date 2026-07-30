"""
Prosper Setup Wizard - Interactive CLI UI
Beautiful terminal-based setup wizard matching Prosper's aesthetic.
"""

import os
import sys
import secrets
from pathlib import Path
from typing import Optional, Dict, Any, List
import json
from enum import Enum

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.prompt import Prompt, Confirm
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.table import Table
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

from core.setup_config import (
    PROSPER_VARIABLES,
    VarCategory,
    get_required_vars,
    get_vars_by_category,
    get_all_categories,
)

if HAS_RICH:
    console = Console()
else:
    console = None


class SetupWizard:
    """Interactive setup wizard for Prosper."""

    def __init__(self):
        self.config: Dict[str, str] = {}
        self.env_file = Path(".env")
        self.has_console = HAS_RICH

    def log(self, *args, **kwargs):
        """Log with console or fallback."""
        if self.has_console:
            console.print(*args, **kwargs)
        else:
            print(*args)

    def prompt(self, message: str, default: Optional[str] = None) -> str:
        """Prompt user with fallback."""
        if self.has_console:
            return Prompt.ask(message, default=default or "")
        else:
            prompt_text = f"{message}"
            if default:
                prompt_text += f" [{default}]"
            prompt_text += ": "
            response = input(prompt_text)
            return response or default or ""

    def confirm(self, message: str, default: bool = False) -> bool:
        """Confirm with user."""
        if self.has_console:
            return Confirm.ask(message, default=default)
        else:
            response = input(f"{message} [{'y' if default else 'n'}]: ").lower()
            return response == 'y' if response else default

    def print_header(self, title: str):
        """Print section header."""
        if self.has_console:
            console.print(Panel(
                f"[bold cyan]{title}[/bold cyan]",
                style="bold cyan"
            ))
        else:
            self.log(f"\n{'='*60}\n  {title}\n{'='*60}\n")

    def print_welcome(self):
        """Print welcome screen."""
        self.print_header("🚀 Welcome to Prosper Setup Wizard")
        
        self.log("""
Prosper is an AI orchestration platform for game generation, content creation, and automation.

[bold cyan]What you'll set up:[/bold cyan]
• Core settings (host, port, environment)
• Database connection (PostgreSQL or SQLite)
• LLM providers (Claude, GPT-4, etc.)
• Task queue & Redis
• Security & API keys
• Third-party integrations

[bold yellow]Estimated time: 5-10 minutes[/bold yellow]
        """)

    def setup_core(self):
        """Setup core settings."""
        self.print_header("⚙️ Core Settings")
        
        self.config["ENVIRONMENT"] = self.prompt(
            "Environment",
            default="development"
        )
        self.config["HOST"] = self.prompt("Host", default="0.0.0.0")
        self.config["PORT"] = self.prompt("Port", default="8000")

    def setup_database(self):
        """Setup database."""
        self.print_header("🗄️ Database Configuration")
        
        self.log("Prosper needs a database to store projects and licenses.\n")
        
        db_type = self.prompt("Database type (postgres/sqlite)", default="sqlite").lower()

        if db_type == "postgres":
            host = self.prompt("Host", default="localhost")
            port = self.prompt("Port", default="5432")
            user = self.prompt("Username", default="prosper")
            password = self.prompt("Password")
            database = self.prompt("Database name", default="prosper")
            
            url = f"postgresql://{user}:{password}@{host}:{port}/{database}"
            self.config["DATABASE_URL"] = url
            self.config["DB_POOL_SIZE"] = self.prompt("Pool size", default="20")
        else:
            self.config["DATABASE_URL"] = "sqlite:///prosper.db"
            self.log("✓ Using SQLite (dev mode)")

    def setup_llm(self):
        """Setup LLM providers."""
        self.print_header("🤖 AI Model Providers")
        
        self.log("Prosper uses your own API keys (BYOK - Bring Your Own Key).\n")

        if self.confirm("Set up Anthropic (Claude)?"):
            self.config["ANTHROPIC_API_KEY"] = self.prompt("Anthropic API Key", default="")

        if self.confirm("Set up OpenAI (GPT-4)?"):
            self.config["OPENAI_API_KEY"] = self.prompt("OpenAI API Key", default="")

        if self.confirm("Set up Google (Gemini)?"):
            self.config["GOOGLE_API_KEY"] = self.prompt("Google API Key", default="")

    def setup_queue(self):
        """Setup task queue."""
        self.print_header("⚡ Task Queue")
        
        if self.confirm("Do you have Redis running?", default=True):
            self.config["CELERY_BROKER_URL"] = self.prompt(
                "Redis broker",
                default="redis://localhost:6379/0"
            )
            self.config["CELERY_RESULT_BACKEND"] = self.prompt(
                "Redis backend",
                default="redis://localhost:6379/1"
            )
        else:
            self.log("Redis not configured. Async tasks will be disabled.")

    def setup_security(self):
        """Setup security."""
        self.print_header("🔐 Security")
        
        self.config["PROSPER_SECRET_KEY"] = self.prompt(
            "Secret key",
            default=secrets.token_hex(32)
        )
        self.config["CORS_ORIGINS"] = self.prompt(
            "CORS origins",
            default="http://localhost:3000"
        )

    def setup_integrations(self):
        """Setup integrations."""
        self.print_header("🔗 Integrations (Optional)")
        
        if self.confirm("Set up Stripe?"):
            self.config["STRIPE_SECRET_KEY"] = self.prompt("Stripe API Key", default="")

        if self.confirm("Set up Paystack?"):
            self.config["PAYSTACK_SECRET_KEY"] = self.prompt("Paystack API Key", default="")

        if self.confirm("Set up GitHub?"):
            self.config["GITHUB_TOKEN"] = self.prompt("GitHub Token", default="")

    def review_config(self):
        """Review configuration."""
        self.print_header("📋 Review Configuration")
        
        if self.has_console:
            table = Table(title="Configuration")
            table.add_column("Variable", style="cyan")
            table.add_column("Value", style="green")
            
            for key, value in sorted(self.config.items()):
                display = "[REDACTED]" if any(x in key.lower() for x in ["key", "token", "password"]) else value
                table.add_row(key, display)
            
            console.print(table)
        else:
            for key, value in sorted(self.config.items()):
                self.log(f"{key}: {value}")

        return self.confirm("Save this configuration?", default=True)

    def save_config(self):
        """Save configuration to .env file."""
        self.print_header("💾 Saving")

        env_content = "# Prosper Configuration\n\n"
        
        for key, value in sorted(self.config.items()):
            if value:
                safe_value = str(value).replace('"', '\\"')
                env_content += f'{key}="{safe_value}"\n'

        try:
            self.env_file.write_text(env_content)
            self.log(f"✓ Configuration saved to .env")
            return True
        except Exception as e:
            self.log(f"✗ Failed to save: {e}")
            return False

    def print_complete(self):
        """Print completion screen."""
        self.print_header("🎉 Setup Complete!")
        
        self.log("""
[green]Prosper is configured and ready![/green]

[cyan]Next steps:[/cyan]
1. Start: python -m uvicorn main:app --reload
2. Redis: redis-server
3. Celery: celery -A core.task_queue worker -l info
4. Visit: http://localhost:8000

[cyan]Docs:[/cyan] https://docs.prosper.prolu.dev
[cyan]Discord:[/cyan] https://discord.gg/prosper

[bold cyan]Happy creating! 🚀[/bold cyan]
        """)

    def run(self):
        """Run the setup wizard."""
        try:
            self.print_welcome()

            if not self.confirm("Continue with setup?", default=True):
                self.log("Setup cancelled.")
                return False

            self.setup_core()
            self.setup_database()
            self.setup_llm()
            self.setup_queue()
            self.setup_security()
            self.setup_integrations()

            if not self.review_config():
                return False

            if not self.save_config():
                return False

            self.print_complete()
            return True

        except KeyboardInterrupt:
            self.log("\nSetup cancelled.")
            return False
        except Exception as e:
            self.log(f"Error: {e}")
            return False


def run_setup_wizard():
    """Run wizard if .env doesn't exist."""
    env_file = Path(".env")
    
    if env_file.exists():
        if HAS_RICH:
            console.print(Panel(".env already exists"))
        if not input(".env exists. Reconfigure? [y/n]: ").lower() == 'y':
            return True

    wizard = SetupWizard()
    return wizard.run()


if __name__ == "__main__":
    success = run_setup_wizard()
    sys.exit(0 if success else 1)
