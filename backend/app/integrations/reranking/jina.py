
import json
import urllib.error
import urllib.request


class JinaRerankerError(Exception):
    """Raised when the Jina Reranker API request fails."""


class JinaRerankerClient:
    API_URL = "https://api.jina.ai/v1/rerank"

    def __init__(
        self,
        api_key: str,
        model: str = "jina-reranker-v2-base-multilingual",
        timeout: int = 30,
    ):
        if not api_key:
            raise ValueError("Jina API key is required.")

        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def rerank(
        self,
        query: str,
        documents: list[str],
    ) -> list[dict]:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        if not documents:
            return []

        if any(
            not isinstance(doc, str) or not doc.strip()
            for doc in documents
        ):
            raise ValueError("All documents must be non-empty strings.")

        payload = {
            "model": self.model,
            "query": query.strip(),
            "documents": documents,
            "top_n": len(documents),
            "return_documents": False,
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
            error_body = error.read().decode(
                "utf-8",
                errors="replace",
            )
            raise JinaRerankerError(
                f"Jina Reranker API returned HTTP {error.code}: "
                f"{error_body}"
            ) from error

        except urllib.error.URLError as error:
            raise JinaRerankerError(
                f"Could not connect to Jina Reranker API: "
                f"{error.reason}"
            ) from error

        except TimeoutError as error:
            raise JinaRerankerError(
                "Jina Reranker API request timed out."
            ) from error

        try:
            results = result["results"]

            ranked_results = [
                {
                    "index": item["index"],
                    "relevance_score": float(
                        item["relevance_score"]
                    ),
                }
                for item in results
            ]

            ranked_results.sort(
                key=lambda item: item["relevance_score"],
                reverse=True,
            )

        except (KeyError, TypeError, ValueError) as error:
            raise JinaRerankerError(
                "Unexpected response format from Jina Reranker API."
            ) from error

        if any(
            item["index"] < 0 or item["index"] >= len(documents)
            for item in ranked_results
        ):
            raise JinaRerankerError(
                "Jina returned an invalid document index."
            )

        if len(ranked_results) != len(documents):
            raise JinaRerankerError(
                "Number of reranked results does not match input documents."
            )

        return ranked_results
