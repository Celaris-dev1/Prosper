"""
Prosper Vision Module — Multimodal Analysis
Integrates Groq Vision (Llama 4 / compound) and Gemini Vision for screenshot analysis and UI feedback.
"""

import os
import base64
import httpx
import json
from typing import Optional

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_VISION_BASE = "https://generativelanguage.googleapis.com/v1beta/openai"

GROQ_API_KEY = os.getenv("GROQ_API_KEY_VISION", "") or os.getenv("GROQ_API_KEY", "")
GROQ_API_KEY_VISION = os.getenv("GROQ_API_KEY_VISION", "")
GROQ_MODEL_VISION = os.getenv("GROQ_MODEL_VISION", "groq/compound")
GROQ_BASE = os.getenv("GROQ_BASE", "https://api.groq.com/openai/v1")


async def analyze_screenshot_groq(image_path: str, prompt: str) -> str:
    """
    Analyze a screenshot using Groq Vision (compound model).

    Args:
        image_path: Path to the image file
        prompt: The question or instruction for the vision model

    Returns:
        The analysis result as a string
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    # Read and encode the image
    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")

    # Determine media type based on file extension
    ext = os.path.splitext(image_path)[1].lower()
    media_type_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    media_type = media_type_map.get(ext, "image/jpeg")

    # For Groq compound model, content must be a string with base64 embedded
    payload = {
        "model": os.getenv("GROQ_MODEL_VISION", "groq/compound"),
        "messages": [
            {
                "role": "user",
                "content": f"Here is an image: data:{media_type};base64,{base64.b64encode(open(image_path, 'rb').read()).decode()}. {prompt}"
            }
        ],
        "max_tokens": 1024,
    }

    api_key = os.getenv("GROQ_API_KEY_VISION", "") or os.getenv("GROQ_API_KEY", "")
    base_url = os.getenv("GROQ_BASE", "https://api.groq.com/openai/v1")

    async with httpx.AsyncClient(timeout=60) as client:
        try:
            resp = await client.post(
                f"{GROQ_BASE}/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY_VISION or GROQ_API_KEY}"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            raise RuntimeError(f"Groq Vision analysis failed: {str(e)}")


async def analyze_screenshot_gemini(image_path: str, prompt: str) -> str:
    """
    Analyze a screenshot using Gemini Vision.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    google_key = os.getenv("GOOGLE_API_KEY", "")
    if not google_key:
        raise RuntimeError("GOOGLE_API_KEY not configured - skipping Gemini Vision")

    # Read and encode the image
    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")

    # Determine media type based on file extension
    ext = os.path.splitext(image_path)[1].lower()
    media_type_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    media_type = media_type_map.get(ext, "image/jpeg")

    # Prepare the request for Gemini Vision
    payload = {
        "model": "gemini-2.0-flash",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{media_type};base64,{image_data}",
                        },
                    },
                    {
                        "type": "text",
                        "text": prompt,
                    },
                ],
            }
        ],
        "max_tokens": 1024,
    }

    async with httpx.AsyncClient(timeout=60) as client:
        try:
            resp = await client.post(
                f"{GEMINI_VISION_BASE}/chat/completions",
                headers={"Authorization": f"Bearer {GOOGLE_API_KEY}"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            raise RuntimeError(f"Vision analysis failed: {str(e)}")


async def analyze_screenshot(image_path: str, prompt: str) -> str:
    """
    Analyze a screenshot using available vision model (Groq first, then Gemini).

    Args:
        image_path: Path to the image file
        prompt: The question or instruction for the vision model

    Returns:
        The analysis result as a string
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    # Try Groq Vision first (no API key needed for compound model)
    groq_key = os.getenv("GROQ_API_KEY_VISION") or os.getenv("GROQ_API_KEY")
    if groq_key:
        try:
            return await analyze_screenshot_groq(image_path, prompt)
        except Exception as e:
            print(f"Groq Vision failed, trying Gemini: {e}")

    # Fallback to Gemini Vision
    return await analyze_screenshot_gemini(image_path, prompt)


async def check_ui_quality(image_path: str) -> dict:
    """
    Analyze UI quality and provide feedback.

    Returns:
        A dictionary with quality metrics and suggestions
    """
    prompt = """Analyze this UI screenshot and provide feedback on:
1. Visual design quality (1-10)
2. Layout and spacing (1-10)
3. Color scheme appropriateness (1-10)
4. Typography and readability (1-10)
5. Overall user experience (1-10)
6. Specific suggestions for improvement

Format your response as a JSON object."""

    analysis = await analyze_screenshot(image_path, prompt)

    # Parse the response (assuming it returns JSON)
    try:
        import json
        # Try to extract JSON from the response
        json_start = analysis.find("{")
        json_end = analysis.rfind("}") + 1
        if json_start != -1 and json_end > json_start:
            json_str = analysis[json_start:json_end]
            return json.loads(json_str)
    except Exception as e:
        print(f"Failed to parse vision response as JSON: {e}")

    return {"raw_analysis": analysis}


async def detect_ui_elements(image_path: str) -> dict:
    """
    Detect and identify UI elements in a screenshot.

    Returns:
        A dictionary with detected elements and their locations
    """
    prompt = """Analyze this screenshot and identify all UI elements. For each element, provide:
1. Element type (button, input, text, image, etc.)
2. Approximate location (top-left, center, etc.)
3. Text content (if applicable)
5. Visual state (active, disabled, hover, etc.)

Format your response as a JSON array of elements."""

    analysis = await analyze_screenshot(image_path, prompt)

    try:
        import json
        json_start = analysis.find("[")
        json_end = analysis.rfind("]") + 1
        if json_start != -1 and json_end > json_start:
            json_str = analysis[json_start:json_end]
            return {"elements": json.loads(json_str)}
    except Exception as e:
        print(f"Failed to parse vision response as JSON: {e}")

    return {"raw_analysis": analysis}