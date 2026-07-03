"""The generation core: a brain dump in, a validated Menu out.

Kept free of any Reflex/State coupling so it can be exercised in isolation
(``python -m reflex_untangle_your_problem.generate "some text"``). Talks to
NVIDIA NIM over HTTP and validates the response against the Pydantic schema.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

from .schema import Menu

# Load NIM credentials from .env.local (co-located with the project root).
load_dotenv(Path(__file__).resolve().parent.parent / ".env.local")

CEREBRAS_URL = "https://api.cerebras.ai/v1/chat/completions"
CEREBRAS_MODEL = "gemma-4-31b"
# NIM inference is fast, but the shared endpoint can queue a request for tens of
# seconds before the first byte arrives — give it a generous read window so a warm
# demo never trips a false timeout (the loading UI covers the wait).
REQUEST_TIMEOUT = httpx.Timeout(90.0, connect=10.0)
# The free endpoint returns 503 "Worker request limit reached" under load. Those are
# transient — a short backoff usually lands a free slot on the next try.
MAX_ATTEMPTS = 3
RETRY_BACKOFF_S = (1.5, 3.0)

SYSTEM_PROMPT = """You are a master delegator and executive assistant.
Parse the user's brain dump and return a JSON object with exactly this structure:

{
  "items": [
    {
      "dishName": "3-5 encouraging words",
      "quantity": "specific count e.g. '2 x emails' or '1 x call'",
      "sourceTrigger": "EXACT verbatim substring from the input text",
      "expertAdvice": "a short actionable tip from someone who has done this before"
    }
  ],
  "signals": {
    "mood": "one of: anxious, overwhelmed, motivated, neutral",
    "energy": "one of: low, medium, high",
    "domain": "one of: work, personal, mixed",
    "language": "ISO 639-1 code of the input language, e.g. en"
  }
}

Rules:
- Extract 3-7 items. Each item must map to a distinct, concrete task.
- sourceTrigger must be an EXACT copy of a substring from the input. Do not paraphrase.
- Keep dishName encouraging and concise (3-5 words).
- quantity must be specific (number + unit).
- Return ONLY the JSON object above. No markdown, no extra text."""


def resolve_api_key() -> str:
    """The API key for Cerebras."""
    return os.environ.get("CEREBRAS_API_KEY") or ""


async def untangle(text: str) -> Menu:
    """Deconstruct a brain dump into a validated Menu via NVIDIA NIM."""
    key = resolve_api_key()
    if not key:
        raise RuntimeError("CEREBRAS_API_KEY not configured")

    payload = {
        "model": CEREBRAS_MODEL,
        "temperature": 0.0,
        "max_tokens": 2048,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Brain dump:\n{text}"},
        ],
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
    }

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        res = None
        for attempt in range(MAX_ATTEMPTS):
            try:
                res = await client.post(CEREBRAS_URL, headers=headers, json=payload)
            except httpx.TimeoutException:
                if attempt == MAX_ATTEMPTS - 1:
                    raise RuntimeError("API request timed out. The endpoint is busy — please try again.")
                await asyncio.sleep(RETRY_BACKOFF_S[attempt])
                continue
            # 503 = shared endpoint at capacity; retry into a free slot.
            if res.status_code == 503 and attempt < MAX_ATTEMPTS - 1:
                await asyncio.sleep(RETRY_BACKOFF_S[attempt])
                continue
            break

    assert res is not None  # loop always assigns or raises
    if res.status_code != 200:
        raise RuntimeError(f"CEREBRAS API {res.status_code}: {res.text[:200]}")

    data = res.json()
    content = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
    if not content:
        raise RuntimeError("Empty content from API")
    
    # Strip markdown if present
    if content.strip().startswith("```json"):
        content = content.strip()[7:].strip()
        if content.endswith("```"):
            content = content[:-3].strip()

    return Menu.model_validate(json.loads(content))


if __name__ == "__main__":  # pragma: no cover — isolation harness
    import asyncio
    import sys

    prompt = " ".join(sys.argv[1:]) or (
        "quarterly report is due friday and I still need to reconcile the budget "
        "numbers, review Tom's PR, and there's a contractor invoice sitting in my inbox"
    )
    menu = asyncio.run(untangle(prompt))
    print(menu.model_dump_json(indent=2))
