
import json
import urllib.request
import urllib.error


class InceptionLLMClient:

    BASE_URL = "https://api.inceptionlabs.ai/v1/chat/completions"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: int = 60,
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def generate(
        self,
        messages: list[dict],
        temperature: float = 0.1,
        max_tokens: int = 1000,
    ) -> str:

        if not self.api_key:
            raise ValueError("INCEPTION_API_KEY is not configured")

        if not self.model:
            raise ValueError("INCEPTION_MODEL is not configured")

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        request = urllib.request.Request(
            self.BASE_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.timeout,
            ) as response:
                result = json.loads(response.read().decode("utf-8"))

            return result["choices"][0]["message"]["content"]

        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Inception API HTTP error {exc.code}: {error_body}"
            ) from exc

        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError(
                f"Could not connect to Inception API: {exc}"
            ) from exc

        except (KeyError, IndexError, json.JSONDecodeError) as exc:
            raise RuntimeError(
                "Invalid response received from Inception API"
            ) from exc
