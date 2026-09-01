from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    chunk_id: str
    text: str
    source: str
    position: int


def chunk_text(
    text: str,
    source: str,
    chunk_size: int = 200,
    overlap: int = 40,
) -> list[TextChunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    words = text.split()

    if not words:
        return []

    chunks: list[TextChunk] = []
    start = 0
    position = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk_words = words[start:end]
        chunk_content = " ".join(chunk_words)

        chunks.append(
            TextChunk(
                chunk_id=f"{source}-{position}",
                text=chunk_content,
                source=source,
                position=position,
            )
        )

        if end == len(words):
            break

        start = end - overlap
        position += 1

    return chunks