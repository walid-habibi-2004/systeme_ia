from __future__ import annotations

import re


def split_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> list[str]:
    """
    Stable text chunking without external LangChain dependency.

    Strategy:
    1) Normalize whitespace
    2) Split into sentence-like units
    3) Build fixed-size overlapping chunks
    """
    if not text or not text.strip():
        return []

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    normalized = re.sub(r"\s+", " ", text).strip()
    units = re.split(r"(?<=[.!?])\s+", normalized)
    units = [u.strip() for u in units if u.strip()]

    chunks: list[str] = []
    current = ""

    for unit in units:
        candidate = f"{current} {unit}".strip() if current else unit
        if len(candidate) <= chunk_size:
            current = candidate
            continue

        if current:
            chunks.append(current)

        # If one unit is larger than chunk_size, split it hard.
        if len(unit) > chunk_size:
            step = chunk_size - chunk_overlap
            for start in range(0, len(unit), step):
                piece = unit[start : start + chunk_size].strip()
                if piece:
                    chunks.append(piece)
            current = ""
        else:
            current = unit

    if current:
        chunks.append(current)

    # Ensure overlap for normal chunks when possible.
    if len(chunks) <= 1 or chunk_overlap <= 0:
        return chunks

    overlapped: list[str] = [chunks[0]]
    for idx in range(1, len(chunks)):
        prev_tail = chunks[idx - 1][-chunk_overlap:].strip()
        merged = f"{prev_tail} {chunks[idx]}".strip() if prev_tail else chunks[idx]
        overlapped.append(merged[:chunk_size].strip())

    return overlapped