"""Optional Ollama text polish for passage blurbs."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from twine_endless.world_builder import GameWorld


class OptionalOllamaEnhancer:
    """Calls local Ollama when enabled; otherwise no-op."""

    def __init__(self, endpoint: str, model: str, timeout: int = 120) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout

    def enhance_blurb(self, world: GameWorld, passage_name: str, text: str) -> str:
        prompt = (
            f"Rewrite in 2 sentences, {world.genre['name']} tone, passage '{passage_name}':\n{text}"
        )
        try:
            out = self._generate(prompt)
            return out.strip() or text
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            return text

    def _generate(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }
        req = urllib.request.Request(
            f"{self.endpoint}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data: dict[str, Any] = json.loads(resp.read().decode("utf-8"))
        return str(data.get("response", ""))