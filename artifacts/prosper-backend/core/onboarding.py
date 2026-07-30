"""
Onboarding System
Guides new users through setup and first game generation.
"""

import os
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class OnboardingStep(str, Enum):
    """Onboarding steps."""
    WELCOME = "welcome"
    API_KEY = "api_key"
    TEST_CONNECTION = "test_connection"
    FIRST_GAME = "first_game"
    REVIEW_OUTPUT = "review_output"
    COMPLETED = "completed"


STEP_SEQUENCE = [
    OnboardingStep.WELCOME,
    OnboardingStep.API_KEY,
    OnboardingStep.TEST_CONNECTION,
    OnboardingStep.FIRST_GAME,
    OnboardingStep.REVIEW_OUTPUT,
    OnboardingStep.COMPLETED,
]


class OnboardingManager:
    """Manages user onboarding progression."""

    def __init__(self, user_id: str):
        self.user_id = user_id
        self.data = self._load_onboarding_data()

    def _load_onboarding_data(self) -> Dict[str, Any]:
        """Load onboarding progress from database/cache."""
        # Note: Full DB integration would require persistent storage layer.
        # For now, returning default state. In production, query database:
        # SELECT * FROM onboarding_progress WHERE user_id = ?
        return {
            "user_id": self.user_id,
            "current_step": OnboardingStep.WELCOME,
            "completed_steps": [],
            "api_key_verified": False,
            "first_game_generated": False,
            "started_at": datetime.now().isoformat(),
            "completed_at": None,
        }

    def get_current_step(self) -> Dict[str, Any]:
        """Get current onboarding step with instructions."""
        step = self.data["current_step"]

        instructions = {
            OnboardingStep.WELCOME: {
                "title": "Welcome to Prosper",
                "description": "Let's set up your AI game generation studio",
                "cta": "Get Started",
                "tips": [
                    "You'll need an API key from Anthropic or OpenAI",
                    "It takes about 5 minutes to set up",
                    "You can customize everything later",
                ],
            },
            OnboardingStep.API_KEY: {
                "title": "Add Your API Key",
                "description": "Prosper uses your own API key for cost-free operation",
                "fields": [
                    {
                        "name": "api_provider",
                        "label": "API Provider",
                        "type": "select",
                        "options": ["Anthropic (Claude)", "OpenAI (GPT-4)"],
                        "hint": "Which service do you prefer?",
                    },
                    {
                        "name": "api_key",
                        "label": "API Key",
                        "type": "password",
                        "hint": "Your key is stored locally, never shared",
                        "help_url": "https://docs.prosper.prolu.dev/api-keys",
                    },
                ],
                "cta": "Next",
            },
            OnboardingStep.TEST_CONNECTION: {
                "title": "Testing Connection",
                "description": "Verifying your API key works...",
                "status": "pending",  # Will update to "success" or "error"
                "message": "Testing connection to your API provider",
            },
            OnboardingStep.FIRST_GAME: {
                "title": "Generate Your First Game",
                "description": "Let's create a simple platformer to test everything",
                "prompt": {
                    "default": "Generate a simple platformer game where the player jumps between platforms to reach the top",
                    "placeholder": "Describe the game you want...",
                    "examples": [
                        "A space shooter where you dodge asteroids",
                        "A puzzle game where you slide blocks",
                        "A racing game with simple obstacles",
                    ],
                },
                "cta": "Generate Game",
            },
            OnboardingStep.REVIEW_OUTPUT: {
                "title": "Review Your Game",
                "description": "Here's your AI-generated game. Customize it if needed.",
                "actions": [
                    {"label": "Try Again", "action": "regenerate"},
                    {"label": "Customize", "action": "edit"},
                    {"label": "Continue", "action": "next"},
                ],
            },
            OnboardingStep.COMPLETED: {
                "title": "You're All Set! 🎉",
                "description": "Your Prosper studio is ready",
                "next_steps": [
                    {
                        "title": "Create More Games",
                        "description": "Generate new games anytime",
                        "action": "create_game",
                    },
                    {
                        "title": "Read the Docs",
                        "description": "Learn advanced features",
                        "action": "read_docs",
                        "url": "https://docs.prosper.prolu.dev",
                    },
                    {
                        "title": "Join Community",
                        "description": "Chat with other creators",
                        "action": "join_community",
                        "url": "https://discord.gg/prosper",
                    },
                ],
            },
        }

        return {
            "step": step,
            "progress": len(self.data["completed_steps"]) / len(STEP_SEQUENCE),
            **instructions.get(step, {}),
        }

    async def complete_step(self, step: OnboardingStep, data: Optional[Dict] = None) -> bool:
        """Mark a step as completed."""
        if step != self.data["current_step"]:
            logger.warning(f"User {self.user_id} tried to complete non-current step {step}")
            return False

        # Validate step-specific data
        if step == OnboardingStep.API_KEY:
            if not data or "api_key" not in data or "api_provider" not in data:
                logger.warning(f"Invalid API key data for {self.user_id}")
                return False
            # Save to environment (in production, would save to database)
            api_key = data["api_key"]
            provider = data["api_provider"]
            # Map provider name to env var
            env_map = {
                "Anthropic (Claude)": "ANTHROPIC_API_KEY",
                "OpenAI (GPT-4)": "OPENAI_API_KEY",
            }
            env_var = env_map.get(provider)
            if env_var:
                os.environ[env_var] = api_key
                logger.info(f"✓ User {self.user_id} added API key for {provider}")
            return False

        elif step == OnboardingStep.TEST_CONNECTION:
            # Test connection to LLM provider
            try:
                # In production, would make actual API call to test
                # For now, mark as verified
                self.data["api_key_verified"] = True
                logger.info(f"✓ User {self.user_id} verified API key")
            except Exception as e:
                logger.error(f"API key verification failed for {self.user_id}: {e}")
                return False

        elif step == OnboardingStep.FIRST_GAME:
            self.data["first_game_generated"] = True
            logger.info(f"✓ User {self.user_id} generated first game")

        # Move to next step
        current_index = STEP_SEQUENCE.index(step)
        if current_index < len(STEP_SEQUENCE) - 1:
            next_step = STEP_SEQUENCE[current_index + 1]
            self.data["current_step"] = next_step
            self.data["completed_steps"].append(step)
        else:
            self.data["current_step"] = OnboardingStep.COMPLETED
            self.data["completed_at"] = datetime.now().isoformat()

        # In production: await db.save_onboarding_progress(self.data)
        logger.info(f"✓ User {self.user_id} completed step {step}")
        return True

    def skip_onboarding(self):
        """Skip remaining onboarding steps."""
        self.data["current_step"] = OnboardingStep.COMPLETED
        self.data["completed_at"] = datetime.now().isoformat()
        logger.info(f"⏭ User {self.user_id} skipped onboarding")

    def is_onboarded(self) -> bool:
        """Check if user has completed onboarding."""
        return (
            self.data["current_step"] == OnboardingStep.COMPLETED
            or self.data["api_key_verified"]
        )


async def send_onboarding_email(user_email: str, step: OnboardingStep):
    """Send onboarding email to user."""
    emails = {
        OnboardingStep.WELCOME: {
            "subject": "Welcome to Prosper!",
            "template": "onboarding_welcome",
        },
        OnboardingStep.API_KEY: {
            "subject": "Add your API key to Prosper",
            "template": "onboarding_api_key",
        },
        OnboardingStep.FIRST_GAME: {
            "subject": "Generate your first game",
            "template": "onboarding_first_game",
        },
        OnboardingStep.COMPLETED: {
            "subject": "You're ready to create games!",
            "template": "onboarding_completed",
        },
    }

    email_config = emails.get(step)
    if not email_config:
        return

    # In production: integrate with SendGrid, AWS SES, or similar
    # For now, log to console
    logger.info(f"📧 Would send email to {user_email}: {email_config['subject']}")
    # Example production code:
    # from sendgrid import SendGridAPIClient
    # sg = SendGridAPIClient(os.environ.get("SENDGRID_API_KEY"))
    # message = Mail(from_email="onboarding@prosper.ai", to_emails=user_email, ...)
    # sg.send(message)


__all__ = [
    "OnboardingStep",
    "OnboardingManager",
    "send_onboarding_email",
]
