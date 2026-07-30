# /home/prosper/Desktop/Prosper/callbacks/strip_thinking.py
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
        for msg in messages:
            if msg.get("role") == "assistant":
                # Remove thinking_blocks field entirely
                msg.pop("thinking_blocks", None)
                msg.pop("redacted_thinking", None)
                
                # If content is a list of blocks, extract only text content
                content = msg.get("content")
                if isinstance(content, list):
                    text_parts = []
                    for block in content:
                        if isinstance(block, dict):
                            # Remove thinking blocks from content list
                            if block.get("type") == "thinking":
                                continue
                            if block.get("type") == "redacted_thinking":
                                continue
                            # Keep text content
                            if block.get("type") == "text" and "text" in block:
                                text_parts.append(block["text"])
                    # Convert back to string or join text parts
                    if text_parts:
                        msg["content"] = " ".join(text_parts)
                    else:
                        msg["content"] = ""
        return data
