"""Model access for the match and the exhibit's optional audio generation."""

import json
import logging
import os
from pathlib import Path
import re

from dotenv import dotenv_values
import requests


LOGGER = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent
MINIMAX_BASE_URL = "https://api.minimax.cn/v1"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"


def load_provider_config(*keys):
    config = Path.home() / ".config"
    sources = [
        dotenv_values(path, interpolate=False)
        for path in (
            ROOT / ".env", config / "ww2-fleet/providers.env",
            config / "avatar-studio/providers.env", config / "nano-live2d/voice.env",
        )
    ]
    return tuple(next((value.strip() for value in (os.getenv(key), *(source.get(key) for source in sources))
                       if value and value.strip()), "") for key in keys)


def minimax_cn_key():
    return load_provider_config("MINIMAX_API_KEY")[0]


def minimax_post(path, api_key, payload, timeout):
    response = requests.post(
        f"{MINIMAX_BASE_URL}/{path}",
        headers={"Authorization": f"Bearer {api_key}"},
        json=payload, timeout=(10, timeout),
    )
    response.raise_for_status()
    data = response.json()
    status = data.get("base_resp", {}).get("status_code", 0)
    if status:
        raise RuntimeError(f"MiniMax API error {status}")
    return data


def gemini_post(model, api_key, payload, timeout):
    response = requests.post(
        f"{GEMINI_BASE_URL}/{model}:generateContent", params={"key": api_key},
        json=payload, timeout=(10, timeout),
    )
    response.raise_for_status()
    return response.json()


def choice_text(reply):
    return (reply.get("choices") or [{}])[0].get("message", {}).get("content", "")


def call_json_llm(system_prompt, user_message, *, validator, temperature=0.6):
    url, custom_key, model, minimax_key, gemini_key, prefer, legacy_prefer = load_provider_config(
        "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL", "MINIMAX_API_KEY", "GEMINI_API_KEY",
        "FLEET_LLM_PROVIDER", "OUTFIT_PROVIDER",
    )
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}]
    fallback = [("minimax", minimax_key), ("gemini", gemini_key)]
    if (prefer or legacy_prefer).lower() == "gemini":
        fallback.reverse()
    for provider, key in [("openai", custom_key if url else ""), *fallback]:
        if not key:
            continue
        try:
            if provider == "openai":
                response = requests.post(
                    f"{url.rstrip('/')}/chat/completions", headers={"Authorization": f"Bearer {key}"},
                    json={"model": model or "gpt-4o-mini", "temperature": temperature, "messages": messages},
                    timeout=(10, 25),
                )
                response.raise_for_status()
                content = choice_text(response.json())
            elif provider == "minimax":
                content = choice_text(minimax_post("chat/completions", key, {
                    "model": "MiniMax-M3.1-Flash", "reasoning_effort": "low",
                    "temperature": temperature, "messages": messages,
                }, timeout=25))
            else:
                data = gemini_post("gemini-2.0-flash-exp", key, {
                    "contents": [{"parts": [{"text": f"{system_prompt}\n用户说：{user_message}"}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": temperature},
                }, timeout=25)
                content = data["candidates"][0]["content"]["parts"][0]["text"]
            match = re.search(r"\{[\s\S]*\}", content) if isinstance(content, str) else None
            parsed = json.loads(match.group()) if match else None
            if isinstance(parsed, dict) and validator(parsed):
                return parsed, provider
        except Exception as error:
            LOGGER.warning("Fleet model (%s) failed: %s", provider, type(error).__name__)
    return None, "local"
