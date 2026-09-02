import os
import time

import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForCausalLM, AutoTokenizer


MODEL_ID = os.getenv(
    "MODEL_ID",
    "Qwen/Qwen2.5-3B-Instruct",
)

EMBEDDING_MODEL_ID = os.getenv(
    "EMBEDDING_MODEL_ID",
    "sentence-transformers/all-MiniLM-L6-v2",
)


def main() -> None:
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable")

    print("Loading embedding model")

    embedding_model = SentenceTransformer(
        EMBEDDING_MODEL_ID,
        device="cuda",
    )

    print("Loading tokenizer and Qwen")

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_ID
    )

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        dtype=torch.bfloat16,
        device_map="auto",
        low_cpu_mem_usage=True,
    )

    model.eval()

    embedding_texts = [
        "Clarkson University graduate admissions requirements",
        "Applied Data Science faculty and curriculum",
        "Housing, dining and student support services",
        "Tuition, scholarships and financial aid",
    ]

    messages = [
        {
            "role": "system",
            "content": (
                "You are Knight Bot, a grounded Clarkson "
                "University assistant."
            ),
        },
        {
            "role": "user",
            "content": (
                "Using official university information, summarize "
                "the graduate application requirements."
            ),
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

    print("Running warm-up")

    embedding_model.encode(
        embedding_texts,
        convert_to_tensor=True,
        normalize_embeddings=True,
    )

    with torch.inference_mode():
        model.generate(
            **inputs,
            max_new_tokens=8,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )

    torch.cuda.synchronize()

    print("Starting profiled CUDA range")

    torch.cuda.cudart().cudaProfilerStart()

    torch.cuda.nvtx.range_push("knight_bot_embedding")

    embedding_start = time.perf_counter()

    embeddings = embedding_model.encode(
        embedding_texts,
        convert_to_tensor=True,
        normalize_embeddings=True,
    )

    torch.cuda.synchronize()

    embedding_ms = (
        time.perf_counter() - embedding_start
    ) * 1000

    torch.cuda.nvtx.range_pop()

    torch.cuda.nvtx.range_push("knight_bot_qwen_generate")

    generation_start = time.perf_counter()

    with torch.inference_mode():
        output = model.generate(
            **inputs,
            max_new_tokens=64,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )

    torch.cuda.synchronize()

    generation_seconds = (
        time.perf_counter() - generation_start
    )

    torch.cuda.nvtx.range_pop()

    torch.cuda.cudart().cudaProfilerStop()

    generated_tokens = (
        output.shape[1]
        - inputs["input_ids"].shape[1]
    )

    tokens_per_second = (
        generated_tokens / generation_seconds
    )

    print("Profiling complete")
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"Embedding shape: {tuple(embeddings.shape)}")
    print(f"Embedding latency: {embedding_ms:.2f} ms")
    print(f"Generated tokens: {generated_tokens}")
    print(
        "Generation latency: "
        f"{generation_seconds * 1000:.2f} ms"
    )
    print(
        f"Generation speed: {tokens_per_second:.2f} tokens/s"
    )


if __name__ == "__main__":
    main()