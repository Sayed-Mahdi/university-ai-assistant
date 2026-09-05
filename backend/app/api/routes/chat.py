import os
from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException

from app.llm.client import InferenceClient
from app.rag.live_fetcher import fetch_live_clarkson_page
from app.rag.semantic_pipeline import SemanticRAGPipeline
from app.schemas.chat import ChatRequest, ChatResponse, Citation

router = APIRouter(prefix="/chat", tags=["Chat"])

data_directory = Path(
    os.getenv("DATA_DIR", "../data")
).resolve()

inference_url = os.getenv(
    "INFERENCE_URL",
    "http://localhost:8001",
)

inference_client = InferenceClient(
    base_url=inference_url
)

rag_pipeline = SemanticRAGPipeline(
    data_directory=data_directory,
    inference_client=inference_client,
)


def extract_source_url(
    source: str,
    chunk_text: str,
) -> str | None:
    texts_to_search = [chunk_text]

    source_file = data_directory / source

    try:
        if source_file.is_file():
            texts_to_search.append(
                source_file.read_text(encoding="utf-8")
            )
    except OSError:
        pass

    for text in texts_to_search:
        for line in text.splitlines():
            cleaned_line = line.strip()

            if cleaned_line.lower().startswith("source:"):
                url = cleaned_line.split(":", 1)[1].strip()

                if url.startswith(("https://", "http://")):
                    return url

    return None


def get_greeting_response(question: str) -> str | None:
    cleaned_question = (
        question.lower()
        .strip()
        .rstrip("!.,?")
    )

    greetings = {
        "hi",
        "hello",
        "hey",
        "hi there",
        "hello there",
        "hey there",
        "good morning",
        "good afternoon",
        "good evening",
    }

    if cleaned_question in greetings:
        return (
            "Hello! I’m Knight Bot, Clarkson University’s grounded AI "
            "assistant. You can ask me about admissions, application "
            "requirements, tuition, financial aid, housing, or academic "
            "programs."
        )

    return None


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
) -> ChatResponse:
    greeting_response = get_greeting_response(
        request.question
    )

    if greeting_response:
        return ChatResponse(
            question=request.question,
            answer=greeting_response,
            citations=[],
        )

    try:
        retrieval_question = await inference_client.rewrite_question(
            question=request.question,
            history=request.history,
        )

        print(f"RETRIEVAL QUESTION: {retrieval_question}")

        results = await rag_pipeline.retrieve(
            question=retrieval_question,
            top_k=request.top_k,
        )
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=503,
            detail="Embedding service is unavailable",
        ) from error

    if not results:
        return ChatResponse(
            question=request.question,
            answer=(
                "I could not find relevant information in the "
                "university knowledge base."
            ),
            citations=[],
        )

    context_overrides: dict[str, str] = {}

    top_result = results[0]

    top_source_url = extract_source_url(
        source=top_result.chunk.source,
        chunk_text=top_result.chunk.text,
    )

    if top_source_url:
        try:
            live_page = await fetch_live_clarkson_page(
                top_source_url
            )

            context_overrides[
                top_result.chunk.source
            ] = live_page.text
        except (httpx.HTTPError, ValueError):
            # Continue with the stored copy if live fetching fails.
            pass

    try:
        generated_answer = (
            await inference_client.generate_answer(
                question=request.question,
                results=results,
                context_overrides=context_overrides,
            )
        )
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=503,
            detail="GPU inference service is unavailable",
        ) from error

    citations = [
        Citation(
            source=result.chunk.source,
            url=extract_source_url(
                source=result.chunk.source,
                chunk_text=result.chunk.text,
            ),
            chunk_id=result.chunk.chunk_id,
            score=round(result.score, 6),
            text=result.chunk.text,
        )
        for result in results
    ]

    return ChatResponse(
        question=request.question,
        answer=generated_answer,
        citations=citations,
    )


@router.post("/reindex")
async def reindex_documents() -> dict[str, int]:
    try:
        chunk_count = await rag_pipeline.ingest()
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document ingestion failed: {error}",
        ) from error
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=503,
            detail="Embedding service is unavailable",
        ) from error

    return {"indexed_chunks": chunk_count}