"""Генерация живого приветствия Джарвиса через Claude API."""
import os
import requests

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")


def generate_jarvis_response(system_prompt: str) -> str:
    if not ANTHROPIC_API_KEY:
        return "Добрый день, сэр. Системы в норме, но ключ нейросети не настроен."

    try:
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-haiku-4-5-20251001",
                "max_tokens": 200,
                "system": system_prompt,
                "messages": [{"role": "user", "content": "Сформируй приветствие."}],
            },
            timeout=15,
        )
        if r.status_code == 200:
            data = r.json()
            return data["content"][0]["text"].strip()
    except Exception:
        pass

    return "Добро пожаловать, сэр. Системы к работе готовы."
  
