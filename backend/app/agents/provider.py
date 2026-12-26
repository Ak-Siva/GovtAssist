"""Optional local-only Ollama response generation.

The public deployment deliberately uses deterministic, source-grounded responses.
Ollama is available only when explicitly enabled in a local development environment.
"""
from ipaddress import ip_address
from urllib.parse import urlsplit

import httpx

from app.config import settings


def _is_loopback_url(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        if parsed.scheme != "http" or not parsed.hostname:
            return False
        if parsed.hostname.lower() == "localhost":
            return True
        return ip_address(parsed.hostname).is_loopback
    except ValueError:
        return False


def generate_local_response(prompt: str) -> str | None:
    if settings.app_env.strip().lower() == "production" or settings.llm_provider.lower() != "ollama":
        return None
    if not _is_loopback_url(settings.ollama_base_url):
        return None

    endpoint = settings.ollama_base_url.rstrip("/") + "/api/chat"
    try:
        response = httpx.post(
            endpoint,
            json={
                "model": settings.ollama_model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {"temperature": 0.2},
            },
            timeout=settings.ollama_timeout_seconds,
            trust_env=False,
        )
        response.raise_for_status()
        content = response.json().get("message", {}).get("content", "")
        if not isinstance(content, str):
            return None
        content = content.strip()
        if "</think>" in content:
            content = content.rsplit("</think>", 1)[-1].strip()
        return content[:5000] or None
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return None
