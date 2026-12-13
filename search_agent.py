# search_agent.py
import math
import re

from db import get_products
from model_loader import embed_texts
from ocr import extract_text

MIN_SIMILARITY = 0.55
RESULT_LIMIT = 5


def find_product_matches(query: str, history=None, limit: int = RESULT_LIMIT):
    if not query.strip() or limit <= 0:
        return []

    products = get_products()
    if not products:
        return []

    contextual_query = _contextualize_query(query, history or [])
    product_texts = [
        f"{product['name']}\n{product['description'] or ''}"
        for product in products
    ]
    vectors = embed_texts([contextual_query, *product_texts])
    query_vector = vectors[0]
    ranked_products = []
    for product, product_vector in zip(products, vectors[1:]):
        similarity = _cosine_similarity(query_vector, product_vector)
        if similarity >= MIN_SIMILARITY:
            ranked_products.append((similarity, product))

    ranked_products.sort(key=lambda match: match[0], reverse=True)
    return [product for _, product in ranked_products[:limit]]


def search_product(query: str, history=None) -> str:
    """
    query can be either a plain text string or "image:path/to/image.png".
    Formats matching database rows directly so the response cannot add products.
    """
    # Split image path if the user prefixed with "image:"
    if ":" in query:
        img_path = query.split(":")[1].strip()
        text = extract_text(img_path)
        # Combine original query and extracted OCR text if they differ
        raw_query = query.split(":", 1)[0].strip()
        text = (raw_query + " " + text).strip()
    else:
        text = query.strip()

    history = history or []
    products = find_product_matches(text, history)
    if not products:
        return "No matching products found in the product database."

    lines = ["Matching products in the database:"]
    for index, product in enumerate(products, start=1):
        lines.append(f"{index}. {product['name']} (ID: {product['id']})")
        if product["description"]:
            lines.append(f"   Description: {product['description']}")
        price = product["price"]
        if isinstance(price, (int, float)):
            lines.append(f"   Price: ${price:.2f} USD")
        else:
            lines.append("   Price: Not listed")

    return "\n".join(lines)


def _contextualize_query(query: str, history: list[dict[str, str]]) -> str:
    if not re.search(
        r"\b(it|that|those|them|same|cheaper|more|another|one|these|there)\b",
        query,
        re.IGNORECASE,
    ):
        return query

    user_history = [
        message for message in history if message.get("role") == "user"
    ]
    recent_history = user_history[-6:]
    if not recent_history:
        return query

    context = "\n".join(
        f"{message['role']}: {message['content']}"
        for message in recent_history
    )
    return f"Recent conversation:\n{context}\nCurrent request: {query}"


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise RuntimeError("Ollama returned embeddings with inconsistent sizes.")

    dot_product = sum(
        left_value * right_value
        for left_value, right_value in zip(left, right)
    )
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        raise RuntimeError("Ollama returned an empty embedding vector.")
    return dot_product / (left_norm * right_norm)