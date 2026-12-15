"""Check local skill references without network access or extra packages."""

from collections import Counter
from functools import lru_cache
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[4]
PLUGIN = ROOT / "ewe-skills/skills"
MAP = PLUGIN / "letsbegin/skills.md"
ROLE_DIR = PLUGIN / "letsagent/agents"
LINK = re.compile(r"\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*`([^`]+/SKILL.md)`\s*\|")
LEGACY = (".agents/" + "agents/", ".agents/" + "skills/")


def prose(text):
    """Skip fenced code and example output."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence:
            if line.strip().startswith(fence):
                fence = None
        elif marker:
            fence = marker[1]
        else:
            yield number, line


@lru_cache(maxsize=None)
def anchors(file):
    names = set()
    for _, line in prose(file.read_text(encoding="utf-8")):
        if re.match(r"^#{1,6}\s", line):
            title = LINK.sub(lambda m: m[0].split("](")[0], line)
            slug = re.sub(r"[^\w -]", "", title.lstrip("# ").strip().lower())
            names.add(slug.replace(" ", "-"))
    return names


def check_links(file, text, errors):
    count = 0
    for number, line in prose(text):
        # Keep labels such as [`name`](path) and ignore code such as `items[i](value)`.
        line = re.sub(r"`[^`]*`", "code", line)
        for link in LINK.findall(line):
            if file.name.endswith("-template.md") and link.startswith(("./features/", "./01-build-http-client/")):
                continue
            url = urlsplit(link)
            if url.scheme or link.startswith("/") or any(c in link for c in "<>{}"):
                continue
            target = (file.parent / unquote(url.path)).resolve() if url.path else file
            count += 1
            if not target.is_relative_to(ROOT) or not target.exists():
                errors.append(f"{file.relative_to(ROOT)}:{number} missing {link}")
            elif url.fragment and target.suffix == ".md" and unquote(url.fragment) not in anchors(target):
                errors.append(f"{file.relative_to(ROOT)}:{number} missing heading {link}")
    return count


def check_map(skills, errors):
    paths = Counter()
    for n, line in prose(MAP.read_text(encoding="utf-8")):
        row = ROW.match(line)
        if row and line.count("|") >= 4:
            source = PLUGIN / row[2]
            paths[source] += 1
            if source not in skills:
                errors.append(f"skills.md:{n} unknown skill {row[2]}")
                continue
            name = re.search(r"^name:\s*(.+)$", source.read_text(encoding="utf-8"), re.M)
            if not name or row[1] != name[1].strip().strip('\"\''):
                errors.append(f"skills.md:{n} check the name for {row[2]}")
        elif line.startswith("|"):
            for example in re.findall(r"`([^`]+/SKILL.md)`", line):
                if PLUGIN / example not in skills:
                    errors.append(f"skills.md:{n} unknown example {example}")
    for source in sorted(skills):
        if paths[source] != 1:
            errors.append(f"Expected one map row for {source.relative_to(PLUGIN)}, found {paths[source]}")
    return len(paths)


def main():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    files = [ROOT / name for name in tracked if name and (ROOT / name).is_file()]
    skills = {p for p in files if p.name == "SKILL.md"}
    errors = []
    assets = 0
    for skill in sorted(skills):
        header = skill.read_text(encoding="utf-8").split("---", 2)
        if len(header) == 3:
            for item in re.findall(r'^  - "?([^\s:"]+\.\w+)(?::|$|")', header[1], re.M):
                assets += 1
                target = (skill.parent / item).resolve()
                if not target.is_relative_to(ROOT) or not target.is_file():
                    errors.append(f"{skill.relative_to(ROOT)} missing asset {item}")
        guide = skill.with_name("README.md")
        if not guide.is_file() or not re.search(r"\]\((?:\./)?SKILL\.md\)", guide.read_text(encoding="utf-8")):
            errors.append(f"{guide.relative_to(ROOT)} needs a link to SKILL.md")
    for name in ("main-agent.md", "worker-agent.md", "state-writer.md"):
        roles = [p for p in files if p.name == name and p.parent.name == "agents"]
        if roles != [ROLE_DIR / name]:
            errors.append(f"Expected a single guide for {name} in {ROLE_DIR.relative_to(ROOT)}")
    mapped = check_map({p for p in skills if p.is_relative_to(PLUGIN)}, errors)
    links = 0
    for file in files:
        if file.suffix.lower() not in (".md", ".py", ".rs", ".sh", ".json", ".toml", ".yaml", ".yml"):
            continue
        text = file.read_text(encoding="utf-8")
        for line_number, line in enumerate(text.splitlines(), 1):
            if any(old in line for old in LEGACY):
                errors.append(f"{file.relative_to(ROOT)}:{line_number} uses a retired role or skill path")
        if file.suffix.lower() == ".md":
            links += check_links(file, text, errors)
    print(f"Checked {len(skills)} skills, {mapped} plugin map entries, {assets} assets and {links} local links.")
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
