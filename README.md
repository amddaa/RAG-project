# Grant Summary Request Generator (Local RAG)

This project is a local-only, agentic grant application generator. It uses:

- **FAISS + NPZ** for retrieval (`kg_texts_sources.faiss`, `kg_texts_sources.npz`)
- **Ollama** for local LLM generation
- **LangGraph** for the multi-step workflow
- **Streamlit** for the interactive wizard UI
- **ReportLab** for PDF output

## 1) Setup (Windows PowerShell)

```powershell
# From the repo root
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

## 2) Install Ollama + Pull Model

1. Download and install Ollama: https://ollama.com/
2. Start Ollama (it should listen on `http://localhost:11434`).
3. Pull the default model:

```powershell
ollama pull llama3.1:8b
```

> Optional: override the model with `OLLAMA_MODEL`.

## 3) Run Streamlit

```powershell
streamlit run app.py
```

> Optional: override the FAISS index path with `FAISS_INDEX_PATH` if your `.faiss` file lives elsewhere.

## 4) Demo Script (Suggested Inputs)

1. **Project idea / topic**: “Workforce training for rural healthcare assistants.”
2. Start the wizard and answer the questions. Example answers:
   - Project title: “Rural Healthcare Assistant Training Program”
   - Requested amount: `25000`
   - Short description: “Train 40 rural healthcare assistants in digital recordkeeping and patient communication.”
   - Detailed use of funds: “Fund curriculum development, instructor time, and equipment for 4 weekend workshops.”
   - Budget items (copy/paste lines):
     ```
     Curriculum development | 1 | 5000 | 5000
     Instructor time | 4 | 2000 | 8000
     Training equipment | 1 | 7000 | 7000
     Workshop logistics | 4 | 1250 | 5000
     ```
3. After all required fields are collected, the app will:
   - retrieve supporting evidence from FAISS
   - draft a structured grant summary
   - validate the draft and budget
   - generate a PDF in `outputs/`

## Notes

- This demo runs **locally only** and expects Ollama on `http://localhost:11434`.
- If the FAISS index is missing, the app will stop with a clear error.
