"""
LLM Client wrapper for vLLM/OpenAI-compatible inference.

Provides a unified interface for calling local LLMs with structured output support.
"""

import json
import logging
import time
from typing import Any

from openai import OpenAI

from .config import config

logger = logging.getLogger("graph_extraction.llm")

# Global client instance (lazy initialized)
_client: OpenAI | None = None


def get_client() -> OpenAI:
    """Get or create the OpenAI-compatible client."""
    global _client
    if _client is None:
        _client = OpenAI(
            base_url=config.llm_base_url,
            api_key="not-needed",  # vLLM doesn't require API key locally
        )
    return _client


def call_llm(
    prompt: str,
    temperature: float | None = None,
    max_tokens: int | None = None,
    guided_json: dict | None = None,
) -> str:
    """Call the LLM with JSON object output mode.

    Args:
        prompt: The user prompt to send
        temperature: Override default temperature
        max_tokens: Override default max tokens
        guided_json: Optional JSON Schema for structured output (vLLM guided decoding)

    Returns:
        The LLM response text

    Raises:
        RuntimeError: If LLM call fails
    """
    client = get_client()
    start_time = time.perf_counter()

    effective_temp = temperature if temperature is not None else config.llm_temperature
    effective_max_tokens = max_tokens or config.llm_max_tokens

    # Log request (truncated for readability)
    prompt_preview = prompt[:500] + "..." if len(prompt) > 500 else prompt
    logger.debug(f"LLM request: model={config.llm_model}, temp={effective_temp}, prompt={prompt_preview}")
    if guided_json:
        logger.debug(f"LLM guided_json schema: {list(guided_json.get('properties', {}).keys())}")

    try:
        # Build kwargs - EXACTLY like Phase 4's extract_v2.py which achieved 91.7%
        # Key lessons:
        # - temperature=0 for deterministic output
        # - NO max_tokens (Qwen3 uses thinking tokens that count against limit)
        # - response_format instead of guided_json (more reliable)
        kwargs = {
            "model": config.llm_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": effective_temp,
            "response_format": {"type": "json_object"},
        }

        if effective_max_tokens is not None:
            kwargs["max_tokens"] = effective_max_tokens

        # Add guided_json for structured output enforcement via vLLM
        if guided_json:
            kwargs["extra_body"] = {"guided_json": guided_json}

        response = client.chat.completions.create(**kwargs)
        response_text = response.choices[0].message.content or ""

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Log response (truncated)
        response_preview = response_text[:500] + "..." if len(response_text) > 500 else response_text
        logger.debug(f"LLM response: {response_preview}")
        logger.info(f"LLM call completed in {elapsed_ms:.0f}ms")

        return response_text
    except Exception as e:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.error(f"LLM call failed after {elapsed_ms:.0f}ms: {e}")
        raise RuntimeError(f"LLM call failed: {e}") from e


def call_llm_json(
    prompt: str,
    temperature: float | None = None,
) -> dict[str, Any]:
    """Call the LLM and parse response as JSON.

    Args:
        prompt: The user prompt to send
        temperature: Override default temperature

    Returns:
        Parsed JSON response as dict

    Raises:
        RuntimeError: If LLM call fails
        json.JSONDecodeError: If response is not valid JSON
    """
    response_text = call_llm(prompt, temperature)
    try:
        return json.loads(response_text)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM response as JSON: {e}")
        logger.debug(f"Raw response was: {response_text}")
        raise
