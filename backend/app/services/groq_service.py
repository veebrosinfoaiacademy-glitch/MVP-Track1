from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.config import get_settings


class GroqError(RuntimeError):
    pass


class GroqUnavailableError(GroqError):
    pass


class GroqModelError(GroqError):
    pass


@dataclass
class GroqStatus:
    ollama: str
    llm_model: str
    embedding_model: str


class GroqService:
    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.groq_api_key.strip()
        self.base_url = str(settings.groq_base_url).rstrip("/")
        self.llm_model = settings.groq_model
        self.timeout = httpx.Timeout(60.0, connect=5.0)

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise GroqUnavailableError("GROQ_API_KEY is not configured.")
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, **kwargs) -> dict:
        try:
            response = httpx.request(
                method,
                f"{self.base_url}{path}",
                headers=self._headers(),
                timeout=self.timeout,
                **kwargs,
            )
            response.raise_for_status()
            return response.json()
        except httpx.ConnectError as exc:
            raise GroqUnavailableError("Groq API is unreachable.") from exc
        except httpx.TimeoutException as exc:
            raise GroqUnavailableError("Groq API request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text
            raise GroqModelError(f"Groq returned HTTP {exc.response.status_code}: {detail}") from exc
        except ValueError as exc:
            raise GroqError("Groq returned an invalid JSON response.") from exc

    def list_models(self) -> set[str]:
        payload = self._request("GET", "/models")
        return {model.get("id", "") for model in payload.get("data", []) if model.get("id")}

    def generate(self, prompt: str) -> str:
        payload = self._request(
            "POST",
            "/chat/completions",
            json={
                "model": self.llm_model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a precise deal and document intelligence assistant.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.1,
            },
        )
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise GroqError("Groq returned no completion choices.")
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise GroqError("Groq returned an invalid completion response.")
        return content.strip()

    def status(self) -> GroqStatus:
        models = self.list_models()
        return GroqStatus(
            ollama="groq available",
            llm_model="available" if self.llm_model in models else "missing",
            embedding_model="ollama required",
        )
