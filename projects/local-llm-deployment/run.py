import argparse
import json
import statistics
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", help="Compatible Hugging Face model ID or local snapshot")
    parser.add_argument("prompt")
    parser.add_argument("--tokens", type=int, default=32)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.tokens <= 256 or not 1 <= args.runs <= 20:
        parser.error("tokens must be 1–256 and runs must be 1–20")

    import torch
    from airllm import AutoModel

    if not torch.cuda.is_available():
        parser.error("CUDA-enabled PyTorch and an NVIDIA GPU are required")

    model = AutoModel.from_pretrained(args.model, compression="4bit")
    inputs = model.tokenizer(args.prompt, return_tensors="pt", truncation=True, max_length=256)
    prompt = inputs["input_ids"].to("cuda")
    latencies = []
    memory = []
    for _ in range(args.runs):
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        start = time.perf_counter()
        with torch.inference_mode():
            result = model.generate(prompt, max_new_tokens=args.tokens, do_sample=False, use_cache=True)
        torch.cuda.synchronize()
        latencies.append(round(time.perf_counter() - start, 4))
        memory.append(round(torch.cuda.max_memory_allocated() / 1024**2, 1))
        decoded = model.tokenizer.decode(result[0, prompt.shape[1]:], skip_special_tokens=True)

    print(json.dumps({
        "model": args.model,
        "gpu": torch.cuda.get_device_name(),
        "generation_seconds": latencies,
        "median_generation_seconds": statistics.median(latencies),
        "peak_torch_cuda_mib": max(memory),
        "generated_text": decoded,
    }, indent=2))


if __name__ == "__main__":
    main()
