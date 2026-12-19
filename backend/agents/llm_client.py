"""
LLM Client for Multi-Agent Hedge Fund.
Supports Google Gemini REST API and OpenAI Chat Completions via httpx,
with seamless automatic fallback to structured Quantitative Synthesis when no API key is set.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional

import httpx

from config import (
    DEFAULT_LLM_PROVIDER,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)


def resolve_llm_runtime(
    provider_override: Optional[str] = None,
    api_key_override: Optional[str] = None,
) -> Dict[str, str]:
    prov = (provider_override or DEFAULT_LLM_PROVIDER or "quant").strip().lower()
    key = (api_key_override or "").strip()

    if prov == "quant":
        return {"mode": "quant", "provider": "quant", "model": "Pure Python Quant Floor (Zero-AI)", "api_key": ""}

    if prov == "gemini":
        k = key or GEMINI_API_KEY
        if k:
            return {"mode": "llm", "provider": "gemini", "model": GEMINI_MODEL, "api_key": k}
        return {"mode": "quant", "provider": "quant", "model": "Pure Python Quant Floor (Zero-AI)", "api_key": ""}

    if prov == "openai":
        k = key or OPENAI_API_KEY
        if k:
            return {"mode": "llm", "provider": "openai", "model": OPENAI_MODEL, "api_key": k}
        return {"mode": "quant", "provider": "quant", "model": "Pure Python Quant Floor (Zero-AI)", "api_key": ""}

    # Auto mode: use LLM only if a key is provided, else Pure Python Quant Floor
    if key:
        if key.startswith("sk-"):
            return {"mode": "llm", "provider": "openai", "model": OPENAI_MODEL, "api_key": key}
        return {"mode": "llm", "provider": "gemini", "model": GEMINI_MODEL, "api_key": key}
    if GEMINI_API_KEY:
        return {"mode": "llm", "provider": "gemini", "model": GEMINI_MODEL, "api_key": GEMINI_API_KEY}
    if OPENAI_API_KEY:
        return {"mode": "llm", "provider": "openai", "model": OPENAI_MODEL, "api_key": OPENAI_API_KEY}
    return {"mode": "quant", "provider": "quant", "model": "Pure Python Quant Floor (Zero-AI)", "api_key": ""}


def _extract_json(text: str) -> Optional[Dict[str, Any]]:
    text = text.strip()
    # Strip markdown fences
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


async def call_llm_json(
    runtime: Dict[str, str],
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.35,
) -> Optional[Dict[str, Any]]:
    if runtime.get("mode") != "llm" or not runtime.get("api_key"):
        return None

    provider = runtime["provider"]
    api_key = runtime["api_key"]
    model = runtime["model"]

    try:
        async with httpx.AsyncClient(timeout=14.0) as client:
            if provider == "gemini":
                candidate_models = list(dict.fromkeys([model, "gemini-3.1-flash-lite", "gemini-flash-lite-latest"]))
                for cand in candidate_models[:2]:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{cand}:generateContent?key={api_key}"
                    payload = {
                        "systemInstruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        "generationConfig": {
                            "temperature": temperature,
                            "responseMimeType": "application/json",
                        },
                    }
                    try:
                        resp = await client.post(url, json=payload)
                    except Exception:
                        continue
                    if resp.status_code == 200:
                        data = resp.json()
                        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                        text = "".join(p.get("text", "") for p in parts)
                        parsed = _extract_json(text)
                        if parsed is not None:
                            return parsed
                    elif resp.status_code not in (404, 503, 429):
                        break
            elif provider == "openai":
                url = "https://api.openai.com/v1/chat/completions"
                payload = {
                    "model": model,
                    "temperature": temperature,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                }
                resp = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json=payload,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    text = data["choices"][0]["message"]["content"]
                    return _extract_json(text)
    except Exception:
        return None
    return None
