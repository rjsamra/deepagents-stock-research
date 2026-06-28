#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from stock_research.agent import create_stock_research_agent
from stock_research.config import DEFAULT_PROMPT, OUTPUT_DIR, OUTPUT_FILES, ensure_dirs
from stock_research.streaming import message_text, stream_agent


def _list_output_files(output_dir: Path) -> list[Path]:
    return [output_dir / name for name in OUTPUT_FILES if (output_dir / name).exists()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stock research agent using LangChain Deep Agents"
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        default=None,
        help="Research question (default: Tata Motors vs Mahindra)",
    )
    parser.add_argument(
        "--prompt",
        dest="prompt_flag",
        default=None,
        help="Alternative way to pass the research prompt",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Directory for agent output files",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Stream progress to stdout while running",
    )
    args = parser.parse_args(argv)

    prompt = args.prompt_flag or args.prompt or DEFAULT_PROMPT
    ensure_dirs()

    print(f"Research prompt: {prompt}\n")
    print("Running stock research agent...\n")

    agent = create_stock_research_agent()

    if args.stream:
        result = None
        for _chunk, line, state in stream_agent(agent, prompt):
            if line:
                print(line)
            if state is not None:
                result = state
        if result is None:
            result = agent.invoke({"messages": [{"role": "user", "content": prompt}]})
    else:
        result = agent.invoke({"messages": [{"role": "user", "content": prompt}]})

    messages = result.get("messages", [])
    if messages:
        content = message_text(messages[-1])
        if content:
            print("\n" + "=" * 60)
            print("FINAL RESPONSE")
            print("=" * 60 + "\n")
            print(content)

    written = _list_output_files(args.output_dir)
    if written:
        print("\n" + "=" * 60)
        print("OUTPUT FILES")
        print("=" * 60)
        for path in written:
            print(f"  - {path}")
    else:
        print(
            "\nNote: Expected output files not found in workspace/output/. "
            "The agent may have written to /workspace/output/ in its virtual filesystem."
        )
        fallback = list(OUTPUT_DIR.glob("*.md"))
        if fallback:
            print("Found markdown files:")
            for path in fallback:
                print(f"  - {path}")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
