import httpx

from config.settings import settings


class LocalAI:
    def __init__(self):
        self._url = settings.local_ai_url.rstrip("/")
        self._model = settings.local_ai_model
        self._timeout = settings.local_ai_timeout

    def generate(self, prompt: str) -> str:
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
        }

        try:
            response = httpx.post(
                f"{self._url}/api/generate",
                json=payload,
                timeout=self._timeout,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Không gọi được local AI: {exc}") from exc

        return response.json().get("response", "").strip()
