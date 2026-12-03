
import json
import urllib.error
import urllib.request


class JinaEmbeddingError(Exception):
    """Raised when the Jina Embeddings API request fails."""


class JinaEmbeddingClient:

    API_URL = "https://api.jina.ai/v1/embeddings"

    def __init__(
        self,
        api_key: str,
        model: str = "jina-embeddings-v3",
        timeout: int = 30,
    ):
        if not api_key:
            raise ValueError("Jina API key is required.")

        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def _embed(
        self,
        texts: list[str],
        task: str,
    ) -> list[list[float]]:

        if not texts:
            return []

        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("All input texts must be non-empty strings.")

        payload = {
            "model": self.model,
            "task": task,
            "input": texts,
        }

        request = urllib.request.Request(
            self.API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.timeout,
            ) as response:
                result = json.loads(response.read())

        except urllib.error.HTTPError as error:
            error_body = error.read().decode("utf-8", errors="replace")
            raise JinaEmbeddingError(
                f"Jina API returned HTTP {error.code}: {error_body}"
            ) from error

        except urllib.error.URLError as error:
            raise JinaEmbeddingError(
                f"Could not connect to Jina API: {error.reason}"
            ) from error

        except TimeoutError as error:
            raise JinaEmbeddingError(
                "Jina API request timed out."
            ) from error

        try:
            data = result["data"]

            # Preserve the original input order.
            data = sorted(data, key=lambda item: item["index"])

            embeddings = [
                item["embedding"]
                for item in data
            ]

        except (KeyError, TypeError) as error:
            raise JinaEmbeddingError(
                "Unexpected response format from Jina API."
            ) from error

        if len(embeddings) != len(texts):
            raise JinaEmbeddingError(
                "Number of returned embeddings does not match input texts."
            )

        return embeddings

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for document passages."""
        return self._embed(
            texts=texts,
            task="retrieval.passage",
        )

    def embed_query(self, text: str) -> list[float]:
        """Generate an embedding for a user search query."""
        embeddings = self._embed(
            texts=[text],
            task="retrieval.query",
        )

        return embeddings[0]


    def embed_texts_for_similarity(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """Generate embeddings optimized for semantic text similarity."""
        return self._embed(
            texts=texts,
            task="text-matching",
        )
