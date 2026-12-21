#!/usr/bin/env python3
"""Build and verify a flat Antigravity plugin bundle from ewe-skills."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ALLOWED_PLUGIN_KEYS = (
    "name",
    "displayName",
    "version",
    "description",
    "author",
    "repository",
    "suggestedPrompts",
)
KEBAB_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FENCE_OPEN_RE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$")
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
SKIP_PREFIXES = ("http://", "https://", "mailto:", "#", "/")
IGNORED_NAMES = {"__pycache__", ".DS_Store"}


def to_kebab_name(rel_dir: str) -> str:
    """Convert a relative skill directory path to a unique kebab-case name."""
    name = rel_dir.replace("/", "-")
    if name.startswith("python-python-clean-code"):
        name = "python-clean-code" + name[len("python-python-clean-code") :]
    if not KEBAB_NAME_RE.match(name):
        raise ValueError(
            f"Skill directory '{rel_dir}' produced invalid kebab-case name '{name}'"
        )
    return name


def discover_skills(
    skills_root: Path,
) -> tuple[dict[Path, str], list[tuple[Path, str]]]:
    """Discover all SKILL.md files under skills_root and map each to a unique name."""
    if not skills_root.is_dir():
        raise FileNotFoundError(f"Skills directory not found: {skills_root}")

    resolved_root = skills_root.resolve()
    skill_files = sorted(skills_root.rglob("SKILL.md"))
    if not skill_files:
        raise ValueError(f"No SKILL.md files found under {skills_root}")

    name_to_source: dict[str, Path] = {}
    file_to_kebab: dict[Path, str] = {}
    ordered: list[tuple[Path, str]] = []

    for skill_file in skill_files:
        resolved_file = skill_file.resolve()
        rel_dir = resolved_file.parent.relative_to(resolved_root).as_posix()
        kebab_name = to_kebab_name(rel_dir)
        if kebab_name in name_to_source:
            other = name_to_source[kebab_name]
            raise ValueError(
                f"Skill name collision for '{kebab_name}': {other} and {skill_file}"
            )
        name_to_source[kebab_name] = skill_file
        file_to_kebab[resolved_file] = kebab_name
        ordered.append((skill_file, kebab_name))

    return file_to_kebab, ordered


def split_frontmatter(text: str, source_path: Path) -> tuple[list[str], str]:
    """Split a Markdown file into YAML frontmatter lines and the remaining body."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        raise ValueError(f"Missing opening YAML frontmatter delimiter in {source_path}")

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].rstrip("\r\n") == "---":
            end_idx = idx
            break

    if end_idx is None:
        raise ValueError(f"Missing closing YAML frontmatter delimiter in {source_path}")

    fm_lines = [line.rstrip("\r\n") for line in lines[1:end_idx]]
    body = "".join(lines[end_idx + 1 :])
    return fm_lines, body


def rewrite_frontmatter_name(
    fm_lines: list[str], kebab_name: str, source_path: Path
) -> list[str]:
    """Replace only the top-level name field in YAML frontmatter."""
    name_indices = [
        idx for idx, line in enumerate(fm_lines) if re.match(r"^name\s*:", line)
    ]
    if len(name_indices) != 1:
        raise ValueError(
            f"Expected exactly one 'name:' field in {source_path}, found {len(name_indices)}"
        )

    updated = list(fm_lines)
    updated[name_indices[0]] = f"name: {kebab_name}"
    return updated


def unquote_yaml_scalar(value: str) -> str:
    """Strip matching surrounding single or double quotes from a YAML scalar."""
    stripped = value.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in ("'", '"'):
        return stripped[1:-1]
    return stripped


def extract_frontmatter_field(fm_lines: list[str], key: str) -> str | None:
    """Extract a top-level scalar or block value for key from frontmatter lines."""
    pattern = re.compile(rf"^{re.escape(key)}\s*:(.*)$")
    for idx, line in enumerate(fm_lines):
        match = pattern.match(line)
        if not match:
            continue
        raw_val = match.group(1).strip()
        if raw_val in ("|", ">", "|-", ">-"):
            block_lines: list[str] = []
            for sub in fm_lines[idx + 1 :]:
                if sub.startswith((" ", "\t")):
                    block_lines.append(sub.strip())
                elif sub.strip() == "":
                    continue
                else:
                    break
            return " ".join(block_lines).strip()
        return unquote_yaml_scalar(raw_val)
    return None


def find_inline_code_spans(line: str) -> list[tuple[int, int]]:
    """Return non-overlapping [start, end) intervals for inline code spans on a line."""
    spans: list[tuple[int, int]] = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "\\":
            i += 2
            continue
        if line[i] == "`":
            start = i
            tick_len = 0
            while i < n and line[i] == "`":
                tick_len += 1
                i += 1
            j = i
            found_end: int | None = None
            while j < n:
                if line[j] == "`":
                    close_len = 0
                    while j < n and line[j] == "`":
                        close_len += 1
                        j += 1
                    if close_len == tick_len:
                        found_end = j
                        break
                else:
                    j += 1
            if found_end is not None:
                spans.append((start, found_end))
                i = found_end
        else:
            i += 1
    return spans


def in_any_span(pos: int, spans: list[tuple[int, int]]) -> bool:
    """Return True when pos lies inside any [start, end) interval."""
    return any(start <= pos < end for start, end in spans)


def is_escaped(line: str, pos: int) -> bool:
    """Return True when the character at pos is preceded by an odd number of backslashes."""
    backslashes = 0
    idx = pos - 1
    while idx >= 0 and line[idx] == "\\":
        backslashes += 1
        idx -= 1
    return backslashes % 2 == 1


def update_fence_state(
    line_no_nl: str, fence_char: str | None, fence_len: int
) -> tuple[bool, str | None, int]:
    """Track CommonMark fenced code block state and report if the line is inside a fence."""
    match = FENCE_OPEN_RE.match(line_no_nl)
    if fence_char is None:
        if match:
            marker = match.group(1)
            info = match.group(2)
            if not (marker[0] == "`" and "`" in info):
                return True, marker[0], len(marker)
        return False, None, 0

    if (
        match
        and match.group(1)[0] == fence_char
        and len(match.group(1)) >= fence_len
        and match.group(2).strip() == ""
    ):
        return True, None, 0
    return True, fence_char, fence_len


def split_target_fragment(target: str) -> tuple[str, str]:
    """Split a markdown link target into path_part and optional #fragment."""
    if "#" in target:
        path_part, fragment = target.split("#", 1)
        return path_part, f"#{fragment}"
    return target, ""


def rewrite_link_target(
    target: str,
    orig_skill_dir: Path,
    resolved_skills_root: Path,
    skill_file_to_kebab: dict[Path, str],
) -> tuple[str, bool]:
    """Rewrite a single link target if it resolves inside ewe-skills/skills/."""
    if target.startswith(SKIP_PREFIXES):
        return target, False

    path_part, fragment = split_target_fragment(target)
    if not path_part:
        return target, False

    resolved = (orig_skill_dir / path_part).resolve()
    try:
        rel_to_skills = resolved.relative_to(resolved_skills_root)
    except ValueError:
        return target, False

    if resolved in skill_file_to_kebab and resolved.is_file():
        target_kebab = skill_file_to_kebab[resolved]
        return f"../{target_kebab}/SKILL.md{fragment}", True

    if resolved.exists():
        return f"../../references/skills/{rel_to_skills.as_posix()}{fragment}", True

    return target, False


def rewrite_body_links(
    body: str,
    orig_skill_dir: Path,
    resolved_skills_root: Path,
    skill_file_to_kebab: dict[Path, str],
) -> tuple[str, int]:
    """Rewrite relative markdown links outside fenced code blocks and inline code spans."""
    out_lines: list[str] = []
    rewritten_count = 0
    fence_char: str | None = None
    fence_len = 0

    for line in body.splitlines(keepends=True):
        line_no_nl = line.rstrip("\r\n")
        nl = line[len(line_no_nl) :]

        inside_fence, fence_char, fence_len = update_fence_state(
            line_no_nl, fence_char, fence_len
        )
        if inside_fence:
            out_lines.append(line)
            continue

        spans = find_inline_code_spans(line_no_nl)
        parts: list[str] = []
        cursor = 0

        for match in LINK_RE.finditer(line_no_nl):
            bracket_start = match.start()
            close_bracket = match.start(2) - 2
            close_paren = match.end() - 1
            if (
                is_escaped(line_no_nl, bracket_start)
                or in_any_span(bracket_start, spans)
                or in_any_span(close_bracket, spans)
                or in_any_span(close_paren, spans)
            ):
                continue

            new_target, changed = rewrite_link_target(
                match.group(2),
                orig_skill_dir,
                resolved_skills_root,
                skill_file_to_kebab,
            )
            if not changed:
                continue

            parts.append(line_no_nl[cursor : match.start(2)])
            parts.append(new_target)
            cursor = match.end(2)
            rewritten_count += 1

        if cursor == 0:
            out_lines.append(line)
        else:
            parts.append(line_no_nl[cursor:])
            out_lines.append("".join(parts) + nl)

    return "".join(out_lines), rewritten_count


def write_plugin_json(source_plugin_json: Path, dest_plugin_json: Path) -> dict:
    """Read source plugin.json and write filtered manifest with only allowed keys."""
    if not source_plugin_json.is_file():
        raise FileNotFoundError(f"Source plugin.json not found: {source_plugin_json}")

    raw_data = json.loads(source_plugin_json.read_text(encoding="utf-8"))
    if not isinstance(raw_data, dict):
        raise ValueError(f"Expected JSON object in {source_plugin_json}")

    filtered = {
        key: raw_data[key] for key in ALLOWED_PLUGIN_KEYS if key in raw_data
    }
    dest_plugin_json.write_text(
        json.dumps(filtered, indent=2) + "\n", encoding="utf-8"
    )
    return filtered


def ignore_junk(_directory: str, names: list[str]) -> set[str]:
    """Filter out Python cache and macOS metadata files during tree copy."""
    return {
        name for name in names if name in IGNORED_NAMES or name.endswith(".pyc")
    }


def copy_references(source_skills_root: Path, dest_references_skills: Path) -> int:
    """Copy the full skills tree to references/skills without cache artifacts."""
    if dest_references_skills.exists():
        shutil.rmtree(dest_references_skills)
    dest_references_skills.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_skills_root, dest_references_skills, ignore=ignore_junk)
    return sum(1 for p in dest_references_skills.rglob("*") if p.is_file())


def write_bundle_readme(dest_readme: Path) -> None:
    """Write a short bundle README in ASD-STE100 Simplified Technical English."""
    content = (
        "# Ewe Skills Antigravity Bundle\n\n"
        "The build script generates this bundle from `ewe-studios/ewe-skills` for Antigravity.\n"
        "Each skill directory sits directly under `skills/` with a unique lowercase name.\n"
        "Companion files sit under `references/skills/`.\n\n"
        "## Validate and install\n\n"
        "Run these commands from the bundle root with the Antigravity command-line interface (CLI):\n\n"
        "```sh\n"
        "agy plugin validate --strict .\n"
        "agy plugin install .\n"
        "```\n"
    )
    dest_readme.write_text(content, encoding="utf-8")


def build_bundle(repo_root: Path, output_dir: Path) -> dict:
    """Build the flat Antigravity plugin bundle in output_dir and verify it."""
    source_plugin_json = repo_root / "ewe-skills" / ".antigravity-plugin" / "plugin.json"
    source_skills_root = repo_root / "ewe-skills" / "skills"
    resolved_skills_root = source_skills_root.resolve()

    file_to_kebab, ordered_skills = discover_skills(source_skills_root)

    output_dir.mkdir(parents=True, exist_ok=True)
    skills_out_dir = output_dir / "skills"
    if skills_out_dir.exists():
        shutil.rmtree(skills_out_dir)
    skills_out_dir.mkdir(parents=True, exist_ok=True)

    write_plugin_json(source_plugin_json, output_dir / "plugin.json")
    copy_references(source_skills_root, output_dir / "references" / "skills")
    write_bundle_readme(output_dir / "README.md")

    total_rewritten = 0
    for skill_file, kebab_name in ordered_skills:
        raw_text = skill_file.read_text(encoding="utf-8")
        fm_lines, body = split_frontmatter(raw_text, skill_file)
        new_fm_lines = rewrite_frontmatter_name(fm_lines, kebab_name, skill_file)
        new_body, rewritten_count = rewrite_body_links(
            body, skill_file.parent, resolved_skills_root, file_to_kebab
        )
        total_rewritten += rewritten_count

        dest_skill_dir = skills_out_dir / kebab_name
        dest_skill_dir.mkdir(parents=True, exist_ok=True)
        rendered = "---\n" + "\n".join(new_fm_lines) + "\n---\n" + new_body
        (dest_skill_dir / "SKILL.md").write_text(rendered, encoding="utf-8")

    summary = verify_bundle(output_dir, expected_skill_count=len(ordered_skills))
    summary["rewritten_links"] = total_rewritten
    return summary


def verify_bundle(
    output_dir: Path, expected_skill_count: int | None = None
) -> dict:
    """Verify plugin.json, flat skill directories, frontmatter, and rewritten links."""
    if not output_dir.is_dir():
        raise FileNotFoundError(f"Output directory does not exist: {output_dir}")

    resolved_output = output_dir.resolve()
    plugin_json_path = output_dir / "plugin.json"
    if not plugin_json_path.is_file():
        raise ValueError(f"Missing plugin.json at {plugin_json_path}")

    plugin_data = json.loads(plugin_json_path.read_text(encoding="utf-8"))
    if not isinstance(plugin_data, dict):
        raise ValueError("plugin.json must contain a JSON object")

    extra_keys = set(plugin_data.keys()) - set(ALLOWED_PLUGIN_KEYS)
    if extra_keys:
        raise ValueError(
            f"plugin.json contains disallowed top-level keys: {sorted(extra_keys)}"
        )
    for req_key in ("name", "version", "description"):
        val = plugin_data.get(req_key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"plugin.json field '{req_key}' must be a non-empty string")

    readme_path = output_dir / "README.md"
    if not readme_path.is_file() or not readme_path.read_text(encoding="utf-8").strip():
        raise ValueError(f"Missing or empty README.md at {readme_path}")

    refs_skills_dir = output_dir / "references" / "skills"
    if not refs_skills_dir.is_dir():
        raise ValueError(f"Missing references/skills directory at {refs_skills_dir}")

    ref_files = 0
    for path in refs_skills_dir.rglob("*"):
        if path.name in IGNORED_NAMES or path.suffix == ".pyc":
            raise ValueError(f"Unexpected ignored artifact in references: {path}")
        if path.is_file():
            ref_files += 1

    skills_dir = output_dir / "skills"
    if not skills_dir.is_dir():
        raise ValueError(f"Missing skills directory at {skills_dir}")

    entries = sorted(skills_dir.iterdir())
    non_dirs = [entry for entry in entries if not entry.is_dir()]
    if non_dirs:
        raise ValueError(f"Unexpected non-directory entries in {skills_dir}: {non_dirs}")

    if expected_skill_count is not None and len(entries) != expected_skill_count:
        raise ValueError(
            f"Skill count mismatch: expected {expected_skill_count}, found {len(entries)}"
        )
    if not entries:
        raise ValueError(f"No skill directories found in {skills_dir}")

    skill_names: list[str] = []
    verified_links = 0

    for skill_dir in entries:
        dir_name = skill_dir.name
        if not KEBAB_NAME_RE.match(dir_name):
            raise ValueError(f"Skill directory '{dir_name}' is not valid kebab-case")

        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            raise ValueError(f"Missing SKILL.md in {skill_dir}")

        extra_entries = [p for p in skill_dir.rglob("*") if p != skill_md]
        if extra_entries:
            raise ValueError(
                f"Expected only SKILL.md under flat skill directory {skill_dir}, found {extra_entries}"
            )

        text = skill_md.read_text(encoding="utf-8")
        fm_lines, body = split_frontmatter(text, skill_md)
        fm_name = extract_frontmatter_field(fm_lines, "name")
        fm_desc = extract_frontmatter_field(fm_lines, "description")
        if fm_name != dir_name:
            raise ValueError(
                f"Frontmatter name mismatch in {skill_md}: expected '{dir_name}', got '{fm_name}'"
            )
        if not fm_desc:
            raise ValueError(f"Empty or missing frontmatter description in {skill_md}")

        fence_char: str | None = None
        fence_len = 0
        for line_num, line in enumerate(body.splitlines(), 1):
            inside_fence, fence_char, fence_len = update_fence_state(
                line, fence_char, fence_len
            )
            if inside_fence:
                continue

            spans = find_inline_code_spans(line)
            for match in LINK_RE.finditer(line):
                bracket_start = match.start()
                close_bracket = match.start(2) - 2
                close_paren = match.end() - 1
                if (
                    is_escaped(line, bracket_start)
                    or in_any_span(bracket_start, spans)
                    or in_any_span(close_bracket, spans)
                    or in_any_span(close_paren, spans)
                ):
                    continue

                target = match.group(2)
                if not target.startswith("../"):
                    continue

                path_part, _ = split_target_fragment(target)
                resolved_target = (skill_dir / path_part).resolve()
                try:
                    resolved_target.relative_to(resolved_output)
                except ValueError as exc:
                    raise ValueError(
                        f"Rewritten link escapes bundle in {skill_md}:{line_num}: {target}"
                    ) from exc

                if not resolved_target.exists():
                    raise ValueError(
                        f"Broken rewritten link in {skill_md}:{line_num}: {target} -> {resolved_target}"
                    )
                verified_links += 1

        skill_names.append(dir_name)

    return {
        "status": "ok",
        "output": str(output_dir),
        "skills": len(skill_names),
        "reference_files": ref_files,
        "verified_links": verified_links,
        "skill_names": skill_names,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    default_repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Build or verify a flat Antigravity plugin bundle."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=default_repo_root,
        help="Path to the ewe-skills repository root (default: parent of scripts/).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output bundle directory path.",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify an existing output directory without rebuilding.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run build or verification and print a concise JSON summary."""
    args = parse_args(argv)
    try:
        repo_root = args.repo_root.resolve()
        if args.verify_only:
            source_skills = repo_root / "ewe-skills" / "skills"
            expected_count = (
                len(list(source_skills.rglob("SKILL.md")))
                if source_skills.is_dir()
                else None
            )
            summary = verify_bundle(args.output, expected_skill_count=expected_count)
        else:
            summary = build_bundle(repo_root, args.output)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
