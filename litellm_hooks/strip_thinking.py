import json
from litellm.integrations.custom_logger import CustomLogger
from litellm.proxy.proxy_server import UserAPIKeyAuth, DualCache
from typing import Any, Optional, Literal

class StripThinkingBlocks(CustomLogger):
    def __init__(self):
        super().__init__()

    async def async_pre_call_hook(
        self,
        user_api_key_dict: UserAPIKeyAuth,
        cache: DualCache,
        data: dict,
        call_type: Literal[
            "completion",
            "text_completion",
            "embeddings",
            "image_generation",
            "moderation",
            "audio_transcription",
        ],
    ) -> Optional[dict]:
        """Strip thinking_blocks from assistant messages before Groq sees them."""
        messages = data.get("messages", [])
        if not messages:
            return data

        for msg in messages:
            if msg.get("role") == "assistant":
                # Remove thinking_blocks field entirely
                msg.pop("thinking_blocks", None)
                msg.pop("redacted_thinking", None)

                # Handle content if it's a list of blocks
                content = msg.get("content")
                if isinstance(content, list):
                    text_parts = []
                    for block in content:
                        if isinstance(block, dict):
                            # Skip thinking/redacted_thinking blocks
                            if block.get("type") in ["thinking", "redacted_thinking"]:
                                continue
                            # Keep text content
                            if block.get("type") == "text" and "text" in block:
                                text_parts.append(block["text"])
                    msg["content"] = " ".join(text_parts) if text_parts else ""

                # Also handle content that might be a string containing JSON
                elif isinstance(content, str):
                    # Clean any thinking markers in the text
                    content = content.replace("thought", "").replace("thinking", "")
                    msg["content"] = content

        return data
