import httpx

from app.rag.retriever import SearchResult


class InferenceClient:
    def __init__(
        self,
        base_url: str,
        timeout_seconds: float = 120.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    async def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        async with httpx.AsyncClient(
            timeout=self.timeout_seconds
        ) as client:
            response = await client.post(
                f"{self.base_url}/embed",
                json={"texts": texts},
            )

            response.raise_for_status()
            payload = response.json()

        return payload["embeddings"]

    async def generate_answer(
        self,
        question: str,
        results: list[SearchResult],
    ) -> str:
        context_parts = []

        for index, result in enumerate(results, start=1):
            context_parts.append(
                f"[Source {index}: {result.chunk.source}]\n"
                f"{result.chunk.text}"
            )

        context = "\n\n".join(context_parts)

        prompt = (
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            "Give a concise and accurate answer using only the "
            "context. Do not invent information. If the answer is "
            "not in the context, say that you do not know."
        )

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds
        ) as client:
            response = await client.post(
                f"{self.base_url}/generate",
                json={
                    "prompt": prompt,
                    "max_new_tokens": 150,
                    "temperature": 0.0,
                },
            )

            response.raise_for_status()
            payload = response.json()

        return payload["text"]