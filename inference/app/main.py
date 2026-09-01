import os
import time
from contextlib import asynccontextmanager

import torch
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = os.getenv(
    "MODEL_ID",
    "Qwen/Qwen2.5-3B-Instruct",
)

tokenizer = None
model = None


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    max_new_tokens: int = Field(default=150, ge=1, le=500)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)


class GenerateResponse(BaseModel):
    text: str
    model: str
    latency_ms: float
    generated_tokens: int
    device: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    global tokenizer, model

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU is not available")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        dtype=torch.bfloat16,
        device_map="auto",
        low_cpu_mem_usage=True,
    )

    model.eval()

    yield

    del model
    del tokenizer
    torch.cuda.empty_cache()


app = FastAPI(
    title="University AI GPU Inference",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health() -> dict[str, object]:
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "model": MODEL_ID,
        "cuda_available": torch.cuda.is_available(),
        "cuda_version": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0),
        "gpu_memory_gb": round(
            torch.cuda.get_device_properties(0).total_memory
            / (1024**3),
            2,
        ),
    }


@app.post("/generate", response_model=GenerateResponse)
async def generate(
    request: GenerateRequest,
) -> GenerateResponse:
    if model is None or tokenizer is None:
        raise HTTPException(
            status_code=503,
            detail="Model is not loaded",
        )

    messages = [
        {
            "role": "system",
            "content": (
                "You are a university assistant. "
                "Answer only from the supplied context. "
                "If the context does not contain the answer, "
                "say that you do not know."
            ),
        },
        {
            "role": "user",
            "content": request.prompt,
        },
    ]

    formatted_prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    inputs = tokenizer(
        formatted_prompt,
        return_tensors="pt",
    ).to(model.device)

    start_time = time.perf_counter()

    with torch.inference_mode():
        output = model.generate(
            **inputs,
            max_new_tokens=request.max_new_tokens,
            do_sample=request.temperature > 0,
            temperature=max(request.temperature, 0.01),
            pad_token_id=tokenizer.eos_token_id,
        )

    torch.cuda.synchronize()
    latency_ms = (
        time.perf_counter() - start_time
    ) * 1000

    generated_ids = output[0][
        inputs["input_ids"].shape[1]:
    ]

    generated_text = tokenizer.decode(
        generated_ids,
        skip_special_tokens=True,
    ).strip()

    return GenerateResponse(
        text=generated_text,
        model=MODEL_ID,
        latency_ms=round(latency_ms, 2),
        generated_tokens=len(generated_ids),
        device=str(model.device),
    )