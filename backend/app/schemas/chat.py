from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)


class Citation(BaseModel):
    source: str
    url: str | None = None
    chunk_id: str
    score: float
    text: str


class ChatResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation]