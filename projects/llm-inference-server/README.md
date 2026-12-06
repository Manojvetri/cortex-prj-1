# LLM Inference Server

New portfolio implementation. FastAPI serves an authenticated inference endpoint with a bounded request queue, prompt batching, and a per-process in-memory cache. Run as a single process against a local model for one shared queue. The cache holds prompts and responses in memory and should only be used with data appropriate for that process.

## Run

Install `requirements.txt` for a smoke test. Set `INFERENCE_DEMO=1` and `INFERENCE_API_TOKEN` to a secret of your choosing. Run `python -m uvicorn app:app` from this directory. Send JSON `{"prompt":"Hello"}` to `POST /generate` with `Authorization: Bearer YOUR_TOKEN`. The demo explicitly identifies its echo responses.

For actual inference install `requirements-model.txt`, set `INFERENCE_MODEL` to an accessible Hugging Face causal model ID such as `HuggingFaceTB/SmolLM2-135M-Instruct`, and start the same command. Set up a CUDA-enabled PyTorch build separately for GPU use.

Run `python -m unittest -v` for batching, duplicate requests, caching and model error propagation. No latency claims are made without workload measurements.
