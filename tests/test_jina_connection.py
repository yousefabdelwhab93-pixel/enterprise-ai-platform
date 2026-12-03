
import os
import json
import urllib.request
from pathlib import Path
from dotenv import load_dotenv


load_dotenv(Path.cwd() / ".env")

api_key = os.getenv("JINA_API_KEY")
model = os.getenv("JINA_EMBEDDING_MODEL")

if not api_key or not model:
    raise ValueError("Jina configuration is missing.")

print("API Key configured:", bool(api_key))
print("Model:", model)

payload = {
    "model": model,
    "task": "retrieval.passage",
    "input": ["Enterprise AI Knowledge and Support Platform"],
}

request = urllib.request.Request(
    "https://api.jina.ai/v1/embeddings",
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    },
    method="POST",
)

try:
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read())

    embedding = result["data"][0]["embedding"]

    print("\nJina API Connection: SUCCESS")
    print("Model:", model)
    print("Embedding Dimensions:", len(embedding))
    print("Embedding Generated Successfully")

except Exception as error:
    print("\nJina API Connection: FAILED")
    print(type(error).__name__, str(error))
