# Local LLM Deployment

New portfolio implementation for running and measuring a compatible Hugging Face causal model with AirLLM and 4-bit weight compression. This code records generation latency and peak PyTorch CUDA allocation. Model loading and tokenization are outside the reported generation latency. The GPU, environment and model used in the original résumé experiment were not benchmarked here.

Set up CUDA-enabled PyTorch for your GPU, then install `requirements.txt` in a dedicated environment. Verify that the model architecture and license are suitable for AirLLM. AirLLM can require disk space for both the original checkpoint and split weights.

```sh
python run.py MODEL_ID "Explain retrieval-augmented generation." --tokens 32 --runs 3
```

Start with a small compatible model as a smoke test before attempting a large checkpoint. Record the model revision, hardware, driver, Python and dependency versions with any measurements. See [AirLLM documentation](https://github.com/cortextorlab/airLLM/blob/main/air_llm/README.md).
