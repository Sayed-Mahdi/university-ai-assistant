import os
from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException

from app.llm.client import InferenceClient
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


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
) -> ChatResponse:
    try:
        results = await rag_pipeline.retrieve(
            question=request.question,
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

    try:
        generated_answer = (
            await inference_client.generate_answer(
                question=request.question,
                results=results,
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