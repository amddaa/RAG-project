# Local RAG Demo

A minimal, offline-friendly RAG application using a local FAISS index and Ollama for grounded generation.

## Repository contents
- `kg_texts_sources.faiss` – FAISS index (IndexFlatL2, 384-dim embeddings from `sentence-transformers/all-MiniLM-L6-v2`).
- `kg_texts_sources.npz` – mapping of chunk texts and their source file paths (`texts`, `sources`).
- `kg_texts_sources.ipynb` – notebook that created the index and mapping.
- `app.py` – Streamlit UI entrypoint.
- `rag/` – retrieval, LLM client, prompts, and HTML rendering helpers.
- `templates/proposal.html` – simple HTML template for demo proposals.

## Prerequisites
- Python 3.11+
- [Ollama](https://ollama.com/) installed and running locally (`ollama serve`).
- FAISS index file available locally (default: `kg_texts_sources.faiss` in the project root).

## Setup
```bash
# macOS/Linux
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Windows PowerShell
python -m venv .venv   # make sure the `.venv` directory argument is present
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Ollama setup
```bash
# Install Ollama (see https://ollama.com/download)
ollama serve

# Pull the default model
ollama pull llama3.1:8b
```

If you want to try another model, set `OLLAMA_MODEL`, e.g. `export OLLAMA_MODEL=llama3.2:3b`.

## Running the app
```bash
# Activate your environment first
streamlit run app.py
```
Open the Streamlit URL shown in the terminal.

### Environment configuration
- `FAISS_INDEX_PATH` (optional): path to the FAISS index file. Default: `kg_texts_sources.faiss` in the repo root.
- `OLLAMA_MODEL` (optional): Ollama model name. Default: `llama3.1:8b`.
- `OLLAMA_URL` (optional): override Ollama HTTP endpoint (defaults to `http://localhost:11434/api/generate`).

The app fails fast with a clear error if the FAISS index or NPZ mapping file is missing.

## How it works
1. **Retrieval**: the `Retriever` loads `kg_texts_sources.faiss` (IndexFlatL2 built with `sentence-transformers/all-MiniLM-L6-v2` embeddings) and the chunk/source mapping from `kg_texts_sources.npz`. Top-k similarity search (default `k=8`) returns chunks with distances and source names.
2. **Prompting**: the query plus trimmed context (~8000 characters max) build a grounded prompt that instructs the model to use only provided context and list missing info.
3. **Generation**: the prompt is sent to Ollama (default model `llama3.1:8b`) with low temperature for faithful responses. Streaming tokens are rendered live in the UI.
4. **Attribution**: retrieved chunks are listed with rank, basename of the source file, distance, and a short preview. Proposal outputs can be downloaded as HTML rendered from `templates/proposal.html`.

## Optional embeddings note
The index was built with `sentence-transformers/all-MiniLM-L6-v2` (384-d vectors). Switching to another embedding model (e.g., Ollama `nomic-embed-text`) would require **rebuilding the FAISS index** to maintain alignment.

## Troubleshooting
- **Missing FAISS file**: set `FAISS_INDEX_PATH` to the location of `kg_texts_sources.faiss` or copy it into the project root.
- **Mismatch between index and NPZ**: ensure both files come from the same build; otherwise rebuild using the notebook logic.
- **Ollama connection errors**: verify `ollama serve` is running on `localhost:11434` and the model has been pulled.
- **Slow first query**: the embedding model and FAISS index are cached after first load; subsequent queries are faster.
- **PDF export**: not built-in. Use your browser's "Print to PDF" on the HTML download if needed.

## Development notes
- Streamlit caches the FAISS index, NPZ data, and embedding model.
- Context is capped at ~8000 characters to keep prompts concise.
- All outputs and UI text are English-only for demo consistency.
