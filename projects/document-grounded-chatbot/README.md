# Document-Grounded Chatbot

New portfolio implementation. A browser UI sends document text and questions to FastAPI. PostgreSQL stores source documents, Chroma persists semantic embeddings, and LangChain assembles the context prompt for a local Ollama model. Identical submissions use stable IDs so an interrupted indexing request can be retried. The first indexing request may download Chroma's default embedding model.

Start PostgreSQL with `docker compose up -d --wait`, install `requirements.txt`, and run `python -m uvicorn app:app`. Open `http://127.0.0.1:8000`, paste a short document, and ask about it. This is a local single-user demo.

For generation, start Ollama locally, pull a model you can run, set `OLLAMA_MODEL` to its exact name, and restart FastAPI. If the setting is absent, the UI shows retrieved excerpts and labels retrieval-only mode. Answers in generation mode should be checked against the displayed excerpts.
