import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from rag.llm import DEFAULT_MODEL, LLMError, generate
from rag.prompts import build_json_prompt, build_json_repair_prompt
from rag.retriever import DEFAULT_FAISS_PATH, DEFAULT_TOP_K, RetrievalError, Retriever
from render.html import load_template_schema, render_html
from render.pdf_reportlab import render_pdf

TEMPLATE_ID = "grant_summary_request"
TEMPLATE_NAME = "grant_summary_request.html"

st.set_page_config(page_title="Grant Summary Request Wizard", layout="wide")


def load_retriever() -> Retriever:
    @st.cache_resource(show_spinner=False)
    def _loader() -> Retriever:
        retriever = Retriever()
        retriever.ensure_assets()
        return retriever

    return _loader()


def rerun_app() -> None:
    if hasattr(st, "rerun"):
        st.rerun()
    else:
        st.experimental_rerun()


def build_context(chunks: list[dict], max_chars: int = 8000) -> str:
    gathered: list[str] = []
    total = 0
    for item in chunks:
        snippet = item["text"].strip()
        if not snippet:
            continue
        if total + len(snippet) > max_chars:
            snippet = snippet[: max_chars - total]
        gathered.append(snippet)
        total += len(snippet)
        if total >= max_chars:
            break
    return "\n\n".join(gathered)


def parse_budget_items(text: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        match = re.search(r"([\d,.]+)", line)
        if not match:
            continue
        amount = float(match.group(1).replace(",", ""))
        item_name = line[: match.start()].strip(" :-") or "Line item"
        items.append({"item": item_name, "amount_usd": round(amount, 2)})
    return items


def budget_total(items: list[dict[str, Any]]) -> float:
    return round(sum(item["amount_usd"] for item in items), 2)


def format_currency(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return f"{value:.2f}"


def dedupe_results(results: list[dict], preview_chars: int = 80) -> list[dict]:
    seen: set[tuple[str, str]] = set()
    deduped: list[dict] = []
    for item in results:
        source_name = Path(item["source"]).name
        preview = item["text"].strip()[:preview_chars]
        key = (source_name, preview)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    return deduped


def _safe_float(value: Any) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).replace("$", "").replace(",", "").strip()
    return float(cleaned)


def parse_json_response(raw: str, schema: dict[str, Any], model: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        repair_prompt = build_json_repair_prompt(schema, raw)
        repaired = generate(repair_prompt, model=model)
        parsed = json.loads(repaired)

    required = schema["required_fields"]
    if set(parsed.keys()) != set(required):
        raise ValueError("JSON output keys do not match required schema fields.")
    return parsed


def main() -> None:
    schema = load_template_schema(TEMPLATE_ID)
    st.title("Grant Summary Request Wizard")
    st.write("Fill the required fields before generating the structured grant summary.")

    if "form_data" not in st.session_state:
        st.session_state.form_data = {}
    if "topic" not in st.session_state:
        st.session_state.topic = ""

    st.sidebar.header("Settings")
    faiss_path = os.environ.get("FAISS_INDEX_PATH", DEFAULT_FAISS_PATH)
    st.sidebar.markdown(f"**FAISS index path:** `{faiss_path}`")
    model_name = os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL)
    st.sidebar.markdown(f"**Ollama model:** `{model_name}`")
    top_k = st.sidebar.slider("Top-k", min_value=3, max_value=12, value=DEFAULT_TOP_K)

    if st.sidebar.button("Reset wizard"):
        st.session_state.form_data = {}
        st.session_state.topic = ""
        rerun_app()

    st.session_state.topic = st.text_input(
        "Project idea/topic (optional)", value=st.session_state.topic
    )

    form_data: dict[str, Any] = st.session_state.form_data
    required_fields: list[str] = schema["required_fields"]
    missing_fields = [field for field in required_fields if not form_data.get(field)]

    if missing_fields:
        field_name = missing_fields[0]
        field_info = schema["fields"][field_name]
        st.subheader("Step 1: Provide required information")
        st.markdown(f"**{field_info['question']}**")

        if field_info["type"] == "number":
            value = st.number_input("Requested amount (USD)", min_value=0.0, step=100.0)
        elif field_info["type"] == "list":
            value = st.text_area(
                "Budget items (one per line, e.g., Supplies - 2500)",
                height=140,
            )
        else:
            value = st.text_area("Your response", height=160)

        if st.button("Submit answer", type="primary"):
            if field_info["type"] == "number":
                form_data[field_name] = round(float(value), 2)
            elif field_info["type"] == "list":
                items = parse_budget_items(value)
                if not items:
                    st.error("Please enter at least one budget line with a numeric amount.")
                    return
                form_data[field_name] = items
            else:
                cleaned = str(value).strip()
                if not cleaned:
                    st.error("Please provide a response before submitting.")
                    return
                form_data[field_name] = cleaned

            st.session_state.form_data = form_data
            rerun_app()

        st.info(f"Remaining required fields: {len(missing_fields)}")
        return

    st.subheader("Step 2: Review inputs")
    st.write("All required fields collected. Review and generate the structured output.")

    requested_amount = _safe_float(form_data["requested_amount_usd"])
    items = form_data["budget_items"]
    total = budget_total(items)
    if total != requested_amount:
        st.error(
            f"Budget items total ${total} but requested amount is ${requested_amount}."
        )
        if st.button("Fix budget items"):
            form_data.pop("budget_items", None)
            st.session_state.form_data = form_data
            rerun_app()
        if st.button("Fix requested amount"):
            form_data.pop("requested_amount_usd", None)
            st.session_state.form_data = form_data
            rerun_app()
        return

    with st.expander("Collected inputs", expanded=False):
        st.json(form_data)

    generate_button = st.button("Generate structured draft", type="primary")
    if not generate_button:
        return

    query_parts = [
        st.session_state.topic,
        form_data["summary_1_2_sentences"],
        form_data["detailed_summary_usage_only"],
        " ".join(f"{item['item']} {item['amount_usd']}" for item in items),
    ]
    query = "\n".join(part for part in query_parts if part)

    try:
        retriever = load_retriever()
        results = retriever.search(query, top_k=top_k)
    except RetrievalError as exc:
        st.error(str(exc))
        return

    results = dedupe_results(results)
    if not results:
        st.error("No results found in the FAISS index.")
        return

    context = build_context(results)
    prompt = build_json_prompt(schema, context, form_data)

    with st.spinner("Generating JSON draft with Ollama..."):
        try:
            raw_output = generate(prompt, model=model_name)
            parsed = parse_json_response(raw_output, schema, model=model_name)
        except (LLMError, ValueError, json.JSONDecodeError) as exc:
            st.error(f"Failed to produce valid JSON: {exc}")
            return

    parsed["requested_amount_usd"] = format_currency(_safe_float(parsed["requested_amount_usd"]))
    for item in parsed["budget_items"]:
        item["amount_usd"] = format_currency(_safe_float(item["amount_usd"]))

    html = render_html(TEMPLATE_NAME, parsed, schema["title"])
    st.subheader("Rendered Output")
    st.components.v1.html(html, height=700, scrolling=True)
    st.download_button(
        "Download HTML",
        data=html,
        file_name=f"{TEMPLATE_ID}.html",
        mime="text/html",
    )

    pdf_path = Path("outputs") / f"{TEMPLATE_ID}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    render_pdf(parsed, pdf_path, schema["title"])
    st.download_button(
        "Download PDF",
        data=pdf_path.read_bytes(),
        file_name=pdf_path.name,
        mime="application/pdf",
    )

    with st.expander("Generated JSON", expanded=False):
        st.json(parsed)

    st.subheader("Retrieved Sources")
    for idx, item in enumerate(results, start=1):
        source_name = Path(item["source"]).name
        st.markdown(f"**{idx}. {source_name}** — distance: {item['distance']:.4f}")
        st.caption(item["text"].strip()[:240])


if __name__ == "__main__":
    main()
