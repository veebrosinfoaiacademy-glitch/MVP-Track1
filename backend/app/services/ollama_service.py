from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.config import get_settings


class OllamaError(RuntimeError):
    pass


class OllamaUnavailableError(OllamaError):
    pass


class OllamaModelError(OllamaError):
    pass


@dataclass
class OllamaStatus:
    ollama: str
    llm_model: str
    embedding_model: str


class OllamaService:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = str(settings.ollama_base_url).rstrip("/")
        self.llm_model = settings.ollama_model
        self.embedding_model = settings.ollama_embedding_model
        self.timeout = httpx.Timeout(60.0, connect=5.0)

    def _post(self, path: str, payload: dict) -> dict:
        try:
            response = httpx.post(f"{self.base_url}{path}", json=payload, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except httpx.ConnectError as exc:
            raise OllamaUnavailableError("Ollama is not running or is unreachable.") from exc
        except httpx.TimeoutException as exc:
            raise OllamaUnavailableError("Ollama request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            raise OllamaModelError(f"Ollama returned HTTP {exc.response.status_code}: {exc.response.text}") from exc
        except ValueError as exc:
            raise OllamaError("Ollama returned an invalid JSON response.") from exc

    def list_models(self) -> set[str]:
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=httpx.Timeout(10.0, connect=3.0))
            response.raise_for_status()
            payload = response.json()
        except httpx.ConnectError as exc:
            raise OllamaUnavailableError("Ollama is not running or is unreachable.") from exc
        except httpx.TimeoutException as exc:
            raise OllamaUnavailableError("Ollama request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            raise OllamaError(f"Ollama status check failed with HTTP {exc.response.status_code}.") from exc
        except ValueError as exc:
            raise OllamaError("Ollama returned an invalid model list.") from exc

        return {model.get("name", "") for model in payload.get("models", []) if model.get("name")}

    def ensure_model(self, model_name: str) -> None:
        models = self.list_models()
        if model_name not in models:
            raise OllamaModelError(f"Configured Ollama model '{model_name}' is not available.")

    def embedding(self, text: str) -> list[float]:
        if not text.strip():
            raise OllamaError("Cannot embed empty text.")
        payload = self._post("/api/embeddings", {"model": self.embedding_model, "prompt": text})
        embedding = payload.get("embedding")
        if not isinstance(embedding, list) or not embedding or not all(isinstance(value, (int, float)) for value in embedding):
            raise OllamaError("Ollama returned an invalid embedding.")
        return [float(value) for value in embedding]

    def generate(self, prompt: str) -> str:
        self.ensure_model(self.llm_model)
        payload = self._post(
            "/api/generate",
            {
                "model": self.llm_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1},
            },
        )
        answer = payload.get("response")
        if not isinstance(answer, str):
            raise OllamaError("Ollama returned an invalid generation response.")
        return answer.strip()

    def status(self) -> OllamaStatus:
        models = self.list_models()
        return OllamaStatus(
            ollama="available",
            llm_model="available" if self.llm_model in models else "missing",
            embedding_model="available" if self.embedding_model in models else "missing",
        )
