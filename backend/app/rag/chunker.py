from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    chunk_id: str
    text: str
    source: str
    position: int


def extract_document_title(
    text: str,
    source: str,
) -> str:
    for line in text.splitlines():
        cleaned_line = line.strip()

        if cleaned_line.startswith("# "):
            return cleaned_line[2:].strip()

    filename = source.rsplit("/", 1)[-1]

    return (
        filename
        .removesuffix(".md")
        .removesuffix(".txt")
        .replace("-", " ")
        .replace("_", " ")
        .title()
    )

def clean_scraped_text(text: str) -> str:
    cleaned_lines: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()

        if stripped.startswith("Source:"):
            continue

        if stripped.startswith("Retrieved:"):
            continue

        if stripped.startswith("University:"):
            continue

        if stripped.lower() == "home":
            continue

        if stripped == ">":
            continue

        if stripped == "-":
            continue

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()


def chunk_text(
    text: str,
    source: str,
    chunk_size: int = 200,
    overlap: int = 40,
) -> list[TextChunk]:
    if chunk_size <= 0:
        raise ValueError(
            "chunk_size must be greater than zero"
        )

    if overlap < 0:
        raise ValueError(
            "overlap cannot be negative"
        )

    if overlap >= chunk_size:
        raise ValueError(
            "overlap must be smaller than chunk_size"
        )

    cleaned_text = clean_scraped_text(text)
    words = cleaned_text.split()    

    if not words:
        return []
    document_title = extract_document_title(
        text=text,
        source=source,
    )

    context_prefix = (
        f"Document title: {document_title}. "
        f"Document source: {source}. "
    )

    chunks: list[TextChunk] = []
    start = 0
    position = 0

    while start < len(words):
        end = min(
            start + chunk_size,
            len(words),
        )

        chunk_words = words[start:end]
        chunk_content = " ".join(chunk_words)

        contextual_content = (
            f"{context_prefix}"
            f"{chunk_content}"
        )

        chunks.append(
            TextChunk(
                chunk_id=f"{source}-{position}",
                text=contextual_content,
                source=source,
                position=position,
            )
        )

        if end == len(words):
            break

        start = end - overlap
        position += 1

    return chunks
