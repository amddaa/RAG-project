import os
from pathlib import Path
from typing import List

import streamlit as st

from rag.llm import LLMError, DEFAULT_MODEL, stream_generate
from rag.prompts import build_prompt
from rag.render import list_templates, render_template
from rag.retriever import RetrievalError, Retriever, DEFAULT_TOP_K, DEFAULT_FAISS_PATH

st.set_page_config(page_title="Local RAG Demo", layout="wide")


def load_retriever() -> Retriever:
    @st.cache_resource(show_spinner=False)
    def _loader() -> Retriever:
        retriever = Retriever()
        retriever.ensure_assets()
        return retriever

    return _loader()


def format_preview(text: str, length: int = 220) -> str:
    return (text[:length] + "...") if len(text) > length else text


def build_context(chunks: List[dict], max_chars: int = 8000) -> List[str]:
    gathered: List[str] = []
    total = 0
    for item in chunks:
        snippet = item["text"].strip()
        if not snippet:
            continue
        if total + len(snippet) > max_chars:
            remaining = max_chars - total
            snippet = snippet[:remaining]
        gathered.append(snippet)
        total += len(snippet)
        if total >= max_chars:
            break
    return gathered


def main() -> None:
    st.title("Offline-ish RAG Demo")
    st.write("Semantic retrieval over local FAISS with grounded generation via Ollama.")

    # Sidebar configuration
    st.sidebar.header("Settings")
    faiss_path = os.environ.get("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH)
    st.sidebar.markdown(f"**FAISS index path:** `{faiss_path}`")
    model_name = os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL)
    st.sidebar.markdown(f"**Ollama model:** `{model_name}`")
    top_k = st.sidebar.slider("Top-k", min_value=3, max_value=12, value=DEFAULT_TOP_K)

    query = st.text_area("Enter a topic or project idea", height=120)
    mode = st.radio("Output mode", ["Generate section(s)", "Generate demo proposal"], index=0)
    template_options = list_templates()
    selected_template = st.selectbox("Template", template_options, index=0)
    submit = st.button("Generate", type="primary")

    if submit:
        if not query.strip():
            st.warning("Please enter a topic or project idea.")
            return
        try:
            retriever = load_retriever()
            results = retriever.search(query, top_k=top_k)
        except RetrievalError as exc:
            st.error(str(exc))
            return

        if not results:
            st.error("No results found in the FAISS index.")
            return

        context_chunks = build_context(results)
        prompt_mode = "sections" if mode == "Generate section(s)" else "proposal"
        prompt = build_prompt(query, context_chunks, prompt_mode)

        st.subheader("Generated Output")
        output_placeholder = st.empty()
        collected_tokens: List[str] = []
        try:
            for token in stream_generate(prompt, model=model_name):
                collected_tokens.append(token)
                output_placeholder.markdown("".join(collected_tokens))
        except LLMError as exc:
            st.error(str(exc))
            return

        final_output = "".join(collected_tokens)

        if prompt_mode == "proposal":
            html = render_template(selected_template, final_output, title="Demo Proposal")
            st.download_button(
                "Download HTML",
                data=html,
                file_name="proposal.html",
                mime="text/html",
            )
            with st.expander("HTML preview"):
                st.components.v1.html(html, height=500, scrolling=True)

        st.subheader("Retrieved Sources")
        for item in results:
            source_name = Path(item["source"]).name
            st.markdown(
                f"**{item['rank']}. {source_name}** — distance: {item['distance']:.4f}"
            )
            st.caption(format_preview(str(item["text"])))


if __name__ == "__main__":
    main()
