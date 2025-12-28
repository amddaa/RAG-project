# Grant Summary Request Wizard (Local RAG Demo)

A template-driven, offline-friendly RAG demo that collects required form fields, generates a strict JSON draft with Ollama, and renders HTML/PDF outputs grounded in a local FAISS index.

## Repository contents
- `kg_texts_sources.faiss` – FAISS index (IndexFlatL2, 384-dim embeddings from `sentence-transformers/all-MiniLM-L6-v2`).
- `kg_texts_sources.npz` – mapping of chunk texts and their source file paths (`texts`, `sources`).
- `kg_texts_sources.ipynb` – notebook that created the index and mapping.
- `app.py` – Streamlit wizard UI.
- `rag/` – retrieval + Ollama client + JSON prompting helpers.
- `render/` – HTML + PDF rendering utilities.
- `templates/grant_summary_request.json` – template schema (data contract).
- `templates/grant_summary_request.html` – form-style HTML layout populated from JSON.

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
```

```powershell
# Windows PowerShell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ollama setup
```bash
# Install Ollama (see https://ollama.com/download)
ollama serve

# Pull the default model
ollama pull llama3.1:8b
```

If you want a smaller model for low-RAM machines:
```bash
# Examples
$env:OLLAMA_MODEL = "llama3.2:3b"  # PowerShell
export OLLAMA_MODEL=llama3.2:3b    # macOS/Linux
```

## Running the app
```bash
streamlit run app.py
```
Open the Streamlit URL shown in the terminal.

## Environment configuration
- `FAISS_INDEX_PATH` (optional): path to the FAISS index file. Default: `kg_texts_sources.faiss` in the repo root.
- `OLLAMA_MODEL` (optional): Ollama model name. Default: `llama3.1:8b`.
- `OLLAMA_URL` (optional): override Ollama HTTP endpoint (defaults to `http://localhost:11434/api/generate`).

The app fails fast with a clear error if the FAISS index or NPZ mapping file is missing.

## How the wizard works
1. **Template schema = data contract**: `templates/grant_summary_request.json` defines required fields, prompts, and constraints.
2. **Wizard intake**: Streamlit asks **one required question at a time** and stores answers in `st.session_state.form_data`.
3. **Retrieval**: once required fields are complete, the app queries the FAISS index with a combined query (topic + inputs), returning top-k sources.
4. **Structured JSON**: the LLM returns a strict JSON object matching the schema (no markdown, no extra keys).
5. **Rendering**: HTML and PDF outputs are filled using the JSON fields, not a free-form essay.

## Outputs
- HTML preview and download in the UI.
- PDF generated via ReportLab and saved in `outputs/` (auto-ignored by git).

## Troubleshooting
- **Missing FAISS file**: set `FAISS_INDEX_PATH` to the location of `kg_texts_sources.faiss` or copy it into the project root.
- **Mismatch between index and NPZ**: ensure both files come from the same build; otherwise rebuild using the notebook logic.
- **Ollama connection errors**: verify `ollama serve` is running on `localhost:11434` and the model has been pulled.
- **JSON parse failures**: the app will retry JSON repair once; if it still fails, re-run generation or simplify inputs.
- **Budget mismatch**: the wizard blocks generation if line items do not sum to the requested amount.
- **Memory errors**: try a smaller model like `llama3.2:3b` or `phi3:mini`.

## Development notes
- Streamlit caches the FAISS index, NPZ data, and embedding model.
- Context is capped at ~8000 characters to keep prompts concise.
- All UI output is in English for demo consistency.
