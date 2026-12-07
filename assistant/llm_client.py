"""LLM calls for Gemini or Anthropic, with timeout and retries.

Copied and trimmed from enterprise-rag-assistant/app/services/llm_client.py.
Dropped: prompt-caching heuristics, OpenTelemetry. Kept a simple
LLM_MIN_INTERVAL_SECONDS rate guard for free-tier quotas.
"""

import json
import os
import re
import threading
import time
from dataclasses import dataclass
from typing import Any

from assistant.config import (
    LLM_MAX_RETRIES,
    LLM_MODEL,
    LLM_PROVIDER,
    LLM_TIMEOUT_SECONDS,
)


@dataclass
class LLMResult:
    text: str
    prompt_tokens: int
    completion_tokens: int


def _google_client():
    from google import genai
    from google.genai import types

    http_options = types.HttpOptions(
        timeout=LLM_TIMEOUT_SECONDS * 1000,
        retry_options=types.HttpRetryOptions(
            attempts=LLM_MAX_RETRIES + 1,
            initial_delay=1.0,
            max_delay=10.0,
            exp_base=2.0,
            jitter=0.5,
        ),
    )
    import os

    return genai.Client(
        api_key=os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY", ""), http_options=http_options
    )


def _anthropic_client():
    import os

    import anthropic

    return anthropic.Anthropic(
        api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        timeout=float(LLM_TIMEOUT_SECONDS),
        max_retries=LLM_MAX_RETRIES,
    )


_FALLBACK_MODELS = [
    m.strip()
    for m in os.environ.get(
        "LLM_FALLBACK_MODELS", "gemini-3.5-flash-lite,gemini-3.8-flash"
    ).split(",")
    if m.strip()
]
_MIN_INTERVAL = float(os.environ.get("LLM_MIN_INTERVAL_SECONDS", "0") or 0)
_last_call = 0.0
_pace_lock = threading.Lock()


def _pace() -> None:
    """Simple rate guard for free-tier quotas: keep calls at least
    LLM_MIN_INTERVAL_SECONDS apart."""
    global _last_call
    with _pace_lock:
        wait = _MIN_INTERVAL - (time.monotonic() - _last_call)
        if wait > 0:
            time.sleep(wait)
        _last_call = time.monotonic()


def call_llm(system: str, user: str, max_tokens: int = 1024) -> LLMResult:
    _pace()
    provider = LLM_PROVIDER.lower()
    if provider == "google":
        from google.genai import errors

        client = _google_client()
        prompt = f"{system}\n\n{user}"
        # If the main model is overloaded (503) or out of free quota (429),
        # try the fallbacks in order before giving up (which means a hand-off).
        models = [LLM_MODEL] + [m for m in _FALLBACK_MODELS if m != LLM_MODEL]
        for i, model in enumerate(models):
            try:
                response = client.models.generate_content(model=model, contents=prompt)
                break
            except (errors.ServerError, errors.ClientError) as exc:
                busy = getattr(exc, "code", None) in (429, 503)
                if not busy or i == len(models) - 1:
                    raise
        usage = getattr(response, "usage_metadata", None)
        prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
        completion_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
        return LLMResult(
            text=response.text or "",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )
    elif provider == "anthropic":
        client = _anthropic_client()
        msg = client.messages.create(
            model=LLM_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return LLMResult(
            text=msg.content[0].text,
            prompt_tokens=msg.usage.input_tokens,
            completion_tokens=msg.usage.output_tokens,
        )
    else:
        raise ValueError(f"Unknown LLM_PROVIDER: {provider}")


def call_llm_json(system: str, user: str, max_tokens: int = 1024) -> dict[str, Any]:
    result = call_llm(
        system,
        user + "\n\nRespond ONLY with valid JSON. No markdown, no prose.",
        max_tokens,
    )
    cleaned = re.sub(r"^```(?:json)?\s*", "", result.text.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)
