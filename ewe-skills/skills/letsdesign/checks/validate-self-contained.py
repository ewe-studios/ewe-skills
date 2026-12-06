#!/usr/bin/env python3
"""Deterministic self-contained check for the letsdesign check files.

A check file is not done when it cites a source path. It is done when it
embeds the source, gives a portable algorithm, and gives a runnable fallback.

Run from any directory:

    python3 checks/validate-self-contained.py

Exit code 0 means every check file passed. Exit code 1 means at least one
failed, and the report names the file and the missing part.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHECK_GLOB = "check-*.md"
INDEX = ROOT / "index.md"

SOURCE_CITATION = re.compile(
    r"(?:crates|browser-bundle|src|skill|tests)/[A-Za-z0-9_./@%+-]+\.(?:rs|js|mjs|cjs|ts|tsx|jsx|swift|kt|dart):\d+(?:-\d+)?"
)
PLACEHOLDER = re.compile(
    r"\{\{(?:scripts_path|ask_instruction|command_prefix|reference_path|available_commands|config_file|model|provider)\}\}"
)
FENCE = re.compile(r"^```([A-Za-z0-9_+-]*)\s*\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)
CODE_LANGS = {"rust", "rs", "js", "javascript", "mjs", "ts", "typescript", "tsx", "jsx", "swift", "kotlin", "kt", "dart"}
RUN_LANGS = {"python", "py", "js", "javascript", "ts", "typescript"}


def section(text: str, heading: str) -> str:
    """Return the body of a level-two section, or an empty string."""
    start = text.find(heading)
    if start < 0:
        return ""
    start += len(heading)
    nxt = re.search(r"^##\s+", text[start:], re.MULTILINE)
    if not nxt:
        return text[start:]
    return text[start : start + nxt.start()]


def fenced_blocks(body: str):
    for match in FENCE.finditer(body):
        lang = (match.group(1) or "").lower()
        code = match.group(2)
        yield lang, code


def nonempty_lines(code: str) -> int:
    return sum(1 for line in code.splitlines() if line.strip())


def check_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    problems: list[str] = []

    if "Paul Bakaus" not in text:
        problems.append("missing the Impeccable attribution")
    if PLACEHOLDER.search(text):
        problems.append("contains a provider placeholder")
    if "scripts/impeccable" in text:
        problems.append("contains an Impeccable binary invocation")

    embedded = section(text, "## 10. Embedded source")
    if not embedded:
        problems.append("missing section '## 10. Embedded source'")
    else:
        blocks = list(fenced_blocks(embedded))
        if not blocks:
            problems.append("section 10 has no fenced code block")
        else:
            cited = []
            for lang, code in blocks:
                first = "\n".join(code.splitlines()[:3])
                if SOURCE_CITATION.search(first):
                    cited.append((lang, code))
            if not cited:
                problems.append("section 10 has no source path with a line range in the first three lines of a block")
            elif not any(lang in CODE_LANGS or lang == "" for lang, _ in cited):
                problems.append("section 10 code block has no recognised language")
            elif all(nonempty_lines(code) < 3 for _, code in cited):
                problems.append("section 10 code block is empty or too short")

    evaluation = section(text, "## 4. Evaluation")
    if "### Portable algorithm" not in evaluation:
        problems.append("section 4 is missing '### Portable algorithm'")
    else:
        portable = evaluation.split("### Portable algorithm", 1)[1]
        numbered = len(re.findall(r"^\s*\d+\.\s+", portable, re.MULTILINE))
        if numbered < 3:
            problems.append("portable algorithm has fewer than 3 numbered steps")

    fallback = section(text, "## 8. Runner and fallback")
    if not fallback:
        problems.append("missing section '## 8. Runner and fallback'")
    else:
        runnable = [
            (lang, code)
            for lang, code in fenced_blocks(fallback)
            if lang in RUN_LANGS and nonempty_lines(code) >= 4
        ]
        if not runnable:
            problems.append("section 8 has no runnable Python or JavaScript block")

    return problems


def index_files() -> list[str]:
    if not INDEX.exists():
        return []
    text = INDEX.read_text(encoding="utf-8")
    return sorted(set(re.findall(r"\((check-[a-z0-9-]+\.md)\)", text)))


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail a check file that is not self-contained.")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args()

    files = sorted(ROOT.glob(CHECK_GLOB))
    results = {}
    failed = 0
    for path in files:
        problems = check_file(path)
        results[path.name] = problems
        if problems:
            failed += 1

    index = index_files()
    missing_index_files = [name for name in index if not (ROOT / name).exists()]
    if missing_index_files:
        results["index.md"] = [f"links a missing file: {name}" for name in missing_index_files]
        failed += 1

    if args.json:
        print(json.dumps({"files": len(files), "failed": failed, "results": results}, indent=2))
    else:
        for name, problems in results.items():
            if problems:
                print(f"FAIL {name}")
                for problem in problems:
                    print(f"  - {problem}")
        if not results:
            print("FAIL no check files found")
        print(f"\n{len(files)} check files, {failed} failed, {len(files) - failed if failed <= len(files) else 0} passed")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
