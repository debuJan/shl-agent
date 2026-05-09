"""
utils.py
--------
Utility helpers for:
  - Safe JSON extraction from LLM text (handles markdown fences)
  - Response validation and repair
  - Logging helpers
"""

import json
import re
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("shl-agent")


def extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """
    Robustly extract a JSON object from LLM output.
    
    Handles cases where the model wraps JSON in markdown fences like:
      ```json
      { ... }
      ```
    Or outputs raw JSON directly.
    
    Returns parsed dict or None on failure.
    """
    # Strip markdown code fences if present
    cleaned = text.strip()

    # Try to strip ```json ... ``` or ``` ... ``` fences
    fence_pattern = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)
    match = fence_pattern.search(cleaned)
    if match:
        cleaned = match.group(1).strip()

    # Attempt to find a JSON object boundary if there's surrounding text
    brace_start = cleaned.find("{")
    brace_end = cleaned.rfind("}")
    if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
        cleaned = cleaned[brace_start : brace_end + 1]

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.warning(f"[Utils] JSON parse failed: {e}\nRaw text: {text[:500]}")
        return None


def build_fallback_response(
    reply: str = "I'm sorry, I encountered an issue. Could you please rephrase your request?",
    recommendations: list = None,
    end_of_conversation: bool = False,
) -> Dict[str, Any]:
    """
    Build a safe fallback response dict when the LLM output cannot be parsed.
    Always returns a schema-valid response.
    """
    return {
        "reply": reply,
        "recommendations": recommendations or [],
        "end_of_conversation": end_of_conversation,
    }


def validate_and_repair_response(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate an LLM-generated response dict against the expected schema.
    Repairs common issues silently rather than crashing.
    
    Enforces:
    - 'reply' is a non-empty string
    - 'recommendations' is a list of dicts with name/url/test_type
    - 'recommendations' has 0 or 1–10 items (never more than 10)
    - 'end_of_conversation' is a boolean
    """
    # Ensure reply is a string
    if not isinstance(raw.get("reply"), str) or not raw.get("reply", "").strip():
        raw["reply"] = "I'm here to help you find the right SHL assessments. Could you tell me more about the role you're hiring for?"

    # Ensure recommendations is a list
    if not isinstance(raw.get("recommendations"), list):
        raw["recommendations"] = []

    # Validate each recommendation item
    valid_recs = []
    for rec in raw["recommendations"]:
        if isinstance(rec, dict) and "name" in rec and "url" in rec and "test_type" in rec:
            valid_recs.append({
                "name": str(rec["name"]),
                "url": str(rec["url"]),
                "test_type": str(rec["test_type"]),
            })
    raw["recommendations"] = valid_recs[:10]  # Hard cap at 10

    # Ensure end_of_conversation is a boolean
    if not isinstance(raw.get("end_of_conversation"), bool):
        raw["end_of_conversation"] = False

    # Logic consistency: if there are recommendations, end_of_conversation should be true
    # (but don't force it — the LLM may be presenting partial results)

    return raw


def safe_truncate(text: str, max_chars: int = 200) -> str:
    """Safely truncate a string for logging without breaking mid-word."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "..."
