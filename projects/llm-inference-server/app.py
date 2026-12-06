import asyncio
import logging
import os
from contextlib import asynccontextmanager
from secrets import compare_digest

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from batcher import Batcher, Busy


def model_backend(model_id):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(model_id, padding_side="left")
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(model_id).to(device).eval()

    def generate(prompts):
        inputs = tokenizer(prompts, padding=True, truncation=True, max_length=384, return_tensors="pt")
        inputs = inputs.to(device)
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=32, do_sample=False,
                                    pad_token_id=tokenizer.pad_token_id)
        return tokenizer.batch_decode(output[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)

    return generate


@asynccontextmanager
async def lifespan(app):
    token = os.environ.get("INFERENCE_API_TOKEN")
    if not token:
        raise RuntimeError("Set INFERENCE_API_TOKEN before starting the server")
    model_id = os.environ.get("INFERENCE_MODEL")
    demo = os.environ.get("INFERENCE_DEMO") == "1"
    if not model_id and not demo:
        raise RuntimeError("Set INFERENCE_MODEL or set INFERENCE_DEMO=1")
    generate = await asyncio.to_thread(model_backend, model_id) if model_id else (
        lambda prompts: [f"Demo response: {prompt}" for prompt in prompts]
    )
    app.state.token = token
    app.state.demo = not model_id
    app.state.batcher = Batcher(generate)
    app.state.batcher.start()
    try:
        yield
    finally:
        await app.state.batcher.close()


app = FastAPI(lifespan=lifespan)


class Request(BaseModel):
    prompt: str = Field(min_length=1, max_length=4096)


@app.get("/health")
def health():
    return {"status": "ready", "demo": app.state.demo}


@app.post("/generate")
async def generate(request: Request, authorization: str = Header(default="")):
    expected = f"Bearer {app.state.token}"
    if not compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, "A valid bearer token is required",
                            headers={"WWW-Authenticate": "Bearer"})
    try:
        async with asyncio.timeout(90):
            answer = await app.state.batcher.submit(request.prompt)
    except Busy as exc:
        raise HTTPException(503, "Inference queue is full", headers={"Retry-After": "1"}) from exc
    except TimeoutError as exc:
        raise HTTPException(504, "Inference timed out") from exc
    except Exception as exc:
        logging.getLogger(__name__).error("Inference failed: %s", type(exc).__name__)
        raise HTTPException(502, "Inference backend failed") from exc
    return {"text": answer, "demo": app.state.demo}
