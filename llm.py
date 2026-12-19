"""Thin LLM wrapper. Returns None when no provider is configured, so every
caller has a rule-based fallback and the app works with zero API keys."""
import json
import re
from .. import config


def available() -> bool:
    if config.LLM_PROVIDER == "gemini":
        return bool(config.GEMINI_API_KEY)
    if config.LLM_PROVIDER == "openai":
        return bool(config.OPENAI_API_KEY)
    return False


def complete(prompt: str, system: str = "") -> str | None:
    if not available():
        return None
    try:
        if config.LLM_PROVIDER == "gemini":
            from google import genai
            client = genai.Client(api_key=config.GEMINI_API_KEY)
            full = f"{system}\n\n{prompt}" if system else prompt
            return client.models.generate_content(model=config.GEMINI_MODEL, contents=full).text
        from openai import OpenAI
        client = OpenAI(api_key=config.OPENAI_API_KEY)
        msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        r = client.chat.completions.create(model=config.OPENAI_MODEL, messages=msgs)
        return r.choices[0].message.content
    except Exception as e:  # network/quota errors should never break the app
        print(f"[llm] error: {e}")
        return None


def complete_json(prompt: str, system: str = "") -> dict | None:
    out = complete(prompt + "\n\nReturn ONLY valid JSON, no markdown.", system)
    if not out:
        return None
    m = re.search(r"\{.*\}", out, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None
