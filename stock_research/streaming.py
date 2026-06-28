from __future__ import annotations

from typing import Any, Iterator


def content_to_str(content: Any) -> str:
    """Normalize message content (str or content blocks) to plain text."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return str(content)


def message_text(message: Any) -> str:
    """Extract display text from a LangChain message or dict."""
    if hasattr(message, "text"):
        return str(message.text)
    if isinstance(message, dict):
        return content_to_str(message.get("content"))
    content = getattr(message, "content", None)
    return content_to_str(content)


def format_stream_chunk(chunk: dict[str, Any]) -> str | None:
    """Format a v2 stream chunk for display in CLI or Streamlit."""
    chunk_type = chunk.get("type")
    ns = chunk.get("ns") or ()
    data = chunk.get("data")
    source = "subagent" if ns else "main"

    if chunk_type == "messages":
        if not data:
            return None
        messages = data if isinstance(data, list) else [data]
        for msg in messages:
            content = message_text(msg)
            if content.strip():
                return f"[{source}] {content}"
        return None

    if chunk_type == "updates":
        if not data or not isinstance(data, dict):
            return None
        parts = []
        for node_name, update in data.items():
            if not update:
                continue
            messages = update.get("messages", [])
            for msg in messages:
                tool_calls = getattr(msg, "tool_calls", None)
                if tool_calls is None and isinstance(msg, dict):
                    tool_calls = msg.get("tool_calls")
                if tool_calls:
                    for tc in tool_calls:
                        name = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", "tool")
                        parts.append(f"[{source}] tool call: {name}")
                content = message_text(msg)
                if content and len(content) < 500:
                    parts.append(f"[{source}] {content[:200]}")
            if "todos" in update:
                parts.append(f"[{source}] updated todo list")
        return "\n".join(parts) if parts else None

    if chunk_type == "custom":
        return f"[{source}] {data}"

    return None


def stream_agent(agent, prompt: str) -> Iterator[tuple[dict[str, Any], str | None, dict[str, Any] | None]]:
    """Stream agent execution, yielding (raw_chunk, formatted_line, final_state) tuples.

    final_state is set on the last chunk when stream_mode includes 'values'.
    """
    final_state: dict[str, Any] | None = None
    for chunk in agent.stream(
        {"messages": [{"role": "user", "content": prompt}]},
        stream_mode=["updates", "messages", "values"],
        subgraphs=True,
        version="v2",
    ):
        if chunk.get("type") == "values":
            final_state = chunk.get("data")
        formatted = format_stream_chunk(chunk)
        yield chunk, formatted, final_state
