import json
import math
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"
OLLAMA_EMBED_URL = f"{OLLAMA_BASE_URL}/api/embed"
MODEL = "phi4-mini"
EMBEDDING_MODEL = "nomic-embed-text"
REQUEST_TIMEOUT = 120


def _post_ollama(url: str, payload: dict[str, object]) -> dict[str, object]:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Ollama returned HTTP {error.code}: {detail}"
        ) from error
    except URLError as error:
        raise RuntimeError(
            f"Could not connect to Ollama at {OLLAMA_BASE_URL}: {error.reason}"
        ) from error

    if not isinstance(result, dict):
        raise RuntimeError("Ollama returned an invalid response.")
    if "error" in result:
        raise RuntimeError(f"Ollama reported an error: {result['error']}")
    return result


def generate_text(prompt: str) -> str:
    result = _post_ollama(
        OLLAMA_GENERATE_URL,
        {
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": 80,
                "temperature": 0,
            },
        },
    )
    generated_text = result.get("response")
    if not isinstance(generated_text, str):
        raise RuntimeError("Ollama response did not contain generated text.")
    return generated_text


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    result = _post_ollama(
        OLLAMA_EMBED_URL,
        {
            "model": EMBEDDING_MODEL,
            "input": texts,
        },
    )
    embeddings = result.get("embeddings")
    if not isinstance(embeddings, list) or len(embeddings) != len(texts):
        raise RuntimeError("Ollama returned an invalid number of embeddings.")

    vectors = []
    for embedding in embeddings:
        if (
            not isinstance(embedding, list)
            or not embedding
            or any(
                not isinstance(value, (int, float)) or not math.isfinite(value)
                for value in embedding
            )
        ):
            raise RuntimeError("Ollama returned an invalid embedding vector.")
        vectors.append([float(value) for value in embedding])

    if len({len(vector) for vector in vectors}) != 1:
        raise RuntimeError("Ollama returned embeddings with inconsistent sizes.")
    return vectors
