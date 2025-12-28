from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List

import streamlit as st

from graph.graph import run_graph
from graph.nodes.intake_clarifier import (
    missing_required_fields,
    next_question,
    normalize_answer,
)
from graph.nodes.template_selector import load_template
from rag.retriever import DEFAULT_FAISS_PATH, RetrievalError

st.set_page_config(page_title="Grant Summary Wizard", layout="wide")


def _init_state() -> None:
    defaults = {
        "started": False,
        "idea": "",
        "answers": {},
        "next_question": None,
        "current_field": None,
        "ready": False,
        "preview_text": None,
        "pdf_path": None,
        "sources": [],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _reset_state() -> None:
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    _init_state()


def _get_missing_and_question(template: Dict[str, Any]) -> None:
    missing = missing_required_fields(template, st.session_state["answers"])
    field, question = next_question(template, missing)
    st.session_state["current_field"] = field
    st.session_state["next_question"] = question
    st.session_state["ready"] = len(missing) == 0


def main() -> None:
    _init_state()
    st.title("Grant Summary Request Generator")
    st.write("Agentic, template-driven grant summary drafting with local RAG via Ollama.")

    st.sidebar.header("Settings")
    faiss_path = os.environ.get("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH)
    st.sidebar.markdown(f"**FAISS index path:** `{faiss_path}`")
    model_name = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
    st.sidebar.markdown(f"**Ollama model:** `{model_name}`")

    template = load_template("grant_summary_request")
    st.selectbox("Template", [template["title"]], disabled=True)

    st.session_state["idea"] = st.text_area(
        "Project idea / topic",
        value=st.session_state["idea"],
        height=120,
    )

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("Start", type="primary"):
            if not st.session_state["idea"].strip():
                st.warning("Please enter a project idea/topic to start.")
            else:
                st.session_state["started"] = True
                _get_missing_and_question(template)

    with col2:
        if st.button("Reset"):
            _reset_state()
            st.rerun()

    if st.session_state["started"]:
        st.subheader("Wizard")
        if not st.session_state["ready"]:
            st.write(st.session_state["next_question"])
            answer = st.text_area("Your answer", height=100)
            if st.button("Submit answer"):
                field = st.session_state["current_field"]
                if field:
                    st.session_state["answers"][field] = normalize_answer(field, answer)
                    _get_missing_and_question(template)
                    st.rerun()
        else:
            st.success("All required fields collected. Generating draft...")
            try:
                result = run_graph(
                    {
                        "template_id": "grant_summary_request",
                        "idea": st.session_state["idea"],
                        "answers": st.session_state["answers"],
                        "iteration": 0,
                    }
                )
            except RetrievalError as exc:
                st.error(str(exc))
                return
            except Exception as exc:  # noqa: BLE001
                st.error(f"Generation failed: {exc}")
                return

            st.session_state["preview_text"] = result.get("preview_text")
            st.session_state["pdf_path"] = result.get("pdf_path")
            st.session_state["sources"] = result.get("sources", [])

    if st.session_state["preview_text"]:
        st.subheader("Preview")
        st.markdown(st.session_state["preview_text"])

    if st.session_state["sources"]:
        st.subheader("Retrieved Sources")
        for source in st.session_state["sources"]:
            st.markdown(f"- {source}")

    if st.session_state["pdf_path"]:
        pdf_path = Path(st.session_state["pdf_path"])
        if pdf_path.exists():
            with pdf_path.open("rb") as handle:
                st.download_button(
                    "Download PDF",
                    data=handle,
                    file_name=pdf_path.name,
                    mime="application/pdf",
                )
        else:
            st.warning("PDF file not found. Try regenerating.")


if __name__ == "__main__":
    main()
