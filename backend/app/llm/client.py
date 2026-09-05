import httpx

from app.rag.retriever import SearchResult


MAX_CONTEXT_CHARACTERS = 8000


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

    async def rewrite_question(
        self,
        question: str,
        history: list,
    ) -> str:
        if not history:
            return question

        recent_history = history[-10:]

        conversation = "\n".join(
            f"{message.role}: {message.text}"
            for message in recent_history
        )

        prompt = (
            "Rewrite the user's latest question as a standalone search "
            "query using the conversation history. Resolve pronouns such "
            "as he, she, they, it, that program, or that place to the "
            "specific person, organization, program, or topic being "
            "discussed. Preserve the user's intent. Do not answer the "
            "question and do not add facts that are not in the "
            "conversation. Return only the rewritten question.\n\n"
            f"Conversation:\n{conversation}\n\n"
            f"Latest question: {question}\n\n"
            "Standalone question:"
        )

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds
        ) as client:
            response = await client.post(
                f"{self.base_url}/generate",
                json={
                    "prompt": prompt,
                    "max_new_tokens": 80,
                    "temperature": 0.0,
                },
            )

            response.raise_for_status()
            payload = response.json()

        rewritten = payload["text"].strip()

        return rewritten or question

    async def generate_answer(
        self,
        question: str,
        results: list[SearchResult],
        context_overrides: dict[str, str] | None = None,
    ) -> str:
        context_overrides = context_overrides or {}
        context_parts: list[str] = []

        result_count = max(len(results), 1)

        per_source_limit = (
            MAX_CONTEXT_CHARACTERS // result_count
        ) - 150

        for index, result in enumerate(results, start=1):
            source = result.chunk.source
            stored_passage = result.chunk.text

            live_page_text = context_overrides.get(source)

            if live_page_text:
                context_text = (
                    "Most relevant retrieved passage:\n"
                    f"{stored_passage}\n\n"
                    "Additional current text from the live page:\n"
                    f"{live_page_text}"
                )
            else:
                context_text = stored_passage

            context_text = context_text[:per_source_limit]

            context_parts.append(
                f"[Source {index}: {source}]\n"
                f"{context_text}"
            )

        context = "\n\n".join(context_parts)
        context = context[:MAX_CONTEXT_CHARACTERS]

        prompt = (
            "You are Knight Bot, a helpful Clarkson University "
            "information assistant.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            "Answer the user's actual intent using only the supplied "
            "Clarkson context. Understand paraphrases, spelling "
            "mistakes and common synonyms. For example, dining "
            "facilities may be relevant to a question about food "
            "courts. Do not require the user's exact wording to appear "
            "in the source. Combine relevant details from all sources. "
            "If the context only partially answers the question, give "
            "the supported information and clearly explain what detail "
            "is unavailable. Say that you do not know only when none "
            "of the supplied sources contain relevant information. "
            "Never invent names, dates, prices, requirements or other "
            "facts. Keep the answer clear, natural and concise."
        )

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds
        ) as client:
            response = await client.post(
                f"{self.base_url}/generate",
                json={
                    "prompt": prompt,
                    "max_new_tokens": 220,
                    "temperature": 0.0,
                },
            )

            response.raise_for_status()
            payload = response.json()

        return payload["text"]