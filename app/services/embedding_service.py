from __future__ import annotations

import math
import os
import time
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

MODEL_ID = "intfloat/e5-small-v2"
FEATURE_EXTRACTION_URL = (
    f"https://router.huggingface.co/hf-inference/models/{MODEL_ID}/pipeline/feature-extraction"
)
REQUEST_TIMEOUT_SECONDS = 60
MAX_RETRIES = 3
BATCH_SIZE = 16


class EmbeddingServiceError(RuntimeError):
    pass


def _hf_token() -> str:
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise EmbeddingServiceError("HF_TOKEN environment variable is required.")
    return token


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def _mean_pool(token_vectors: list[list[float]]) -> list[float]:
    if not token_vectors:
        raise EmbeddingServiceError("Empty embedding returned by Hugging Face API.")
    if isinstance(token_vectors[0], (int, float)):
        return _l2_normalize(token_vectors)
    dimension = len(token_vectors[0])
    count = len(token_vectors)
    pooled = [
        sum(token_vectors[index][dim] for index in range(count)) / count
        for dim in range(dimension)
    ]
    return _l2_normalize(pooled)


def _parse_single_embedding(payload: Any) -> list[float]:
    if not isinstance(payload, list):
        raise EmbeddingServiceError("Unexpected embedding response format.")

    if not payload:
        raise EmbeddingServiceError("Empty embedding returned by Hugging Face API.")

    if isinstance(payload[0], (int, float)):
        return _l2_normalize(payload)

    if isinstance(payload[0], list) and payload[0] and isinstance(payload[0][0], (int, float)):
        return _mean_pool(payload)

    raise EmbeddingServiceError("Unexpected embedding response format.")


def _parse_batch_embeddings(payload: Any, expected_count: int) -> list[list[float]]:
    if not isinstance(payload, list):
        raise EmbeddingServiceError("Unexpected embedding response format.")

    if expected_count == 1:
        return [_parse_single_embedding(payload)]

    if payload and isinstance(payload[0], list):
        if payload[0] and isinstance(payload[0][0], (int, float)):
            return [_parse_single_embedding(item) for item in payload]
        if payload[0] and isinstance(payload[0][0], list):
            return [_parse_single_embedding(item) for item in payload]

    raise EmbeddingServiceError("Unexpected batch embedding response format.")


def _feature_extraction(inputs: str | list[str]) -> Any:
    headers = {"Authorization": f"Bearer {_hf_token()}"}
    last_error: Exception | None = None

    for attempt in range(MAX_RETRIES):
        try:
            response = requests.post(
                FEATURE_EXTRACTION_URL,
                headers=headers,
                json={"inputs": inputs},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            if response.status_code in (503, 504):
                time.sleep(2 * (attempt + 1))
                continue

            if not response.ok:
                raise EmbeddingServiceError(
                    f"Hugging Face embedding request failed ({response.status_code}): {response.text}"
                )

            return response.json()
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(2 * (attempt + 1))

    raise EmbeddingServiceError(
        f"Hugging Face embedding request failed after {MAX_RETRIES} attempts: {last_error}"
    )


def embed_query(text: str) -> list[float]:
    normalized = (text or " ").strip() or " "
    payload = _feature_extraction(f"query: {normalized}")
    return _parse_single_embedding(payload)


def embed_documents(text_list: list[str]) -> list[list[float]]:
    cleaned = [text.strip() for text in text_list if text and text.strip()]
    if not cleaned:
        return []

    embeddings: list[list[float]] = []
    prefixed_inputs = [f"passage: {text}" for text in cleaned]

    for start in range(0, len(prefixed_inputs), BATCH_SIZE):
        batch = prefixed_inputs[start : start + BATCH_SIZE]
        payload = _feature_extraction(batch if len(batch) > 1 else batch[0])
        batch_embeddings = _parse_batch_embeddings(payload, len(batch))
        embeddings.extend(batch_embeddings)

    return embeddings
