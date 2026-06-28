#!/usr/bin/env python3
from __future__ import annotations

import streamlit as st

from stock_research.agent import create_stock_research_agent
from stock_research.config import DEFAULT_PROMPT, OUTPUT_DIR, OUTPUT_FILES, ensure_dirs
from stock_research.streaming import message_text, stream_agent

st.set_page_config(
    page_title="Stock Research Agent",
    page_icon="📊",
    layout="wide",
)

st.title("Stock Research Agent")
st.caption("Powered by LangChain Deep Agents + OpenAI")

st.warning(
    "**Disclaimer:** This tool provides research assistance only, not investment advice. "
    "Verify all figures from official filings before making investment decisions."
)

ensure_dirs()

col_input, col_run = st.columns([4, 1])
with col_input:
    prompt = st.text_area(
        "Research question",
        value=DEFAULT_PROMPT,
        height=100,
    )
with col_run:
    st.write("")
    st.write("")
    run_button = st.button("Run Research", type="primary", use_container_width=True)

progress_col, output_col = st.columns([1, 1])

with progress_col:
    st.subheader("Progress")
    progress_log = st.empty()

with output_col:
    st.subheader("Output Files")
    output_tabs = st.tabs(OUTPUT_FILES)

if "agent" not in st.session_state:
    st.session_state.agent = None
if "running" not in st.session_state:
    st.session_state.running = False


def _render_output_files() -> None:
    for tab, filename in zip(output_tabs, OUTPUT_FILES):
        path = OUTPUT_DIR / filename
        with tab:
            if path.exists():
                st.markdown(path.read_text(encoding="utf-8"))
            else:
                st.info(f"Waiting for `{filename}`...")


def _run_research(user_prompt: str) -> None:
    log_lines: list[str] = []

    if st.session_state.agent is None:
        with st.spinner("Initializing agent..."):
            st.session_state.agent = create_stock_research_agent()

    agent = st.session_state.agent
    result = None

    for _chunk, line, state in stream_agent(agent, user_prompt):
        if line:
            log_lines.append(line)
            progress_log.code("\n".join(log_lines[-40:]), language=None)
        if state is not None:
            result = state

    if result is None:
        result = agent.invoke({"messages": [{"role": "user", "content": user_prompt}]})

    messages = result.get("messages", [])
    if messages:
        content = message_text(messages[-1])
        if content:
            log_lines.append("\n--- FINAL RESPONSE ---\n")
            log_lines.append(content[:2000])
            progress_log.code("\n".join(log_lines[-40:]), language=None)

    _render_output_files()


if run_button and prompt.strip():
    st.session_state.running = True
    try:
        _run_research(prompt.strip())
    except ValueError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Agent error: {exc}")
    finally:
        st.session_state.running = False
else:
    _render_output_files()
