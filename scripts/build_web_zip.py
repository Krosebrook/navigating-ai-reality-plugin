#!/usr/bin/env python3
"""Build a standalone claude.ai / Claude Duet uploadable skill ZIP for Reality Lens.

Reads skills/navigating-ai-reality/SKILL.md, clamps description to <= 200 chars,
strips local CLI/slash-command barriers, folds plain-English prompts from the 8
citizen commands/*.md files (excluding developer /doctor), and outputs a
validated dist/navigating-ai-reality-web.zip archive.

Dependency-free (Python 3 stdlib only).
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_MD = ROOT / "skills" / "navigating-ai-reality" / "SKILL.md"
COMMANDS_DIR = ROOT / "commands"
DEFAULT_OUT = ROOT / "dist" / "navigating-ai-reality-web.zip"

SKILL_NAME = "navigating-ai-reality"
WEB_DESCRIPTION = (
    "Use for AI reality checks, scam and deepfake triage, prompt upgrades, "
    "career resilience, and cognitive load guardrails in plain English."
)

CITIZEN_COMMANDS = [
    ("reality-check", "reality check"),
    ("scam-radar", "scam check"),
    ("brain-fry-guard", "brain fry guard"),
    ("career-shield", "career shield"),
    ("safety-scan", "safety scan"),
    ("augment-me", "upgrade my prompt"),
    ("explain-deep", "explain this clearly"),
    ("horizon-radar", "what is actually changing in AI"),
]

WEB_REPLACEMENTS = [
    (re.compile(r"\bKyle Rosebrook'?s?\b", re.I), "the guide's"),
    (re.compile(r"/doctor\b"), "a quick setup check"),
    (re.compile(r"/(reality-check|scam-radar|brain-fry-guard|career-shield|safety-scan|augment-me|explain-deep|horizon-radar)\b"), lambda m: f'"{m.group(1).replace("-", " ")}"'),
]


def parse_frontmatter(text: str):
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with YAML frontmatter '---'")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("Unclosed YAML frontmatter")
    raw = text[4:end]
    body = text[end + 4:].lstrip("\n")
    fm = {}
    for line in raw.splitlines():
        if line and not line[0].isspace() and ":" in line:
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip().strip('"').strip("'")
    return fm, body


def clamp(text: str, limit: int = 140) -> str:
    clean = re.sub(r"\s+", " ", text).replace('\\"', "'").replace('"', "'").replace("\\", "").strip()
    if len(clean) <= limit:
        return clean
    cut = clean[: limit - 1]
    idx = cut.rfind(" ")
    return (cut[:idx] if idx >= 40 else cut).rstrip(" ,;:-") + "."


def build_web_skill_md() -> str:
    raw = SKILL_MD.read_text(encoding="utf-8")
    _, body = parse_frontmatter(raw)
    for pat, repl in WEB_REPLACEMENTS:
        body = pat.sub(repl, body)

    cues = []
    for stem, phrase in CITIZEN_COMMANDS:
        cmd_file = COMMANDS_DIR / f"{stem}.md"
        if not cmd_file.exists():
            continue
        cmd_text = cmd_file.read_text(encoding="utf-8", errors="replace")
        desc = ""
        if cmd_text.startswith("---\n"):
            fm, _ = parse_frontmatter(cmd_text)
            desc = fm.get("description", "")
        if desc:
            cues.append((phrase, clamp(desc, 140)))

    lines = [
        "---",
        f"name: {SKILL_NAME}",
        f'description: "{WEB_DESCRIPTION}"',
        "---",
        "",
        body.rstrip(),
        "",
        "## Quick Ways to Ask in Claude or Claude Duet",
        "",
        "You do not need terminal commands or slash syntax. Ask in plain English:",
    ]
    for phrase, desc in cues:
        lines.append(f'- **"{phrase}"**: {desc}')
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build standalone web/Duet ZIP for navigating-ai-reality.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output ZIP path")
    args = parser.parse_args()

    out_path: Path = args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rendered = build_web_skill_md()

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{SKILL_NAME}/SKILL.md", rendered)

    with zipfile.ZipFile(out_path, "r") as zf:
        entry = f"{SKILL_NAME}/SKILL.md"
        assert entry in zf.namelist(), "Missing SKILL.md at root folder"
        fm, _ = parse_frontmatter(zf.read(entry).decode("utf-8"))
        assert fm["name"] == SKILL_NAME
        assert 1 <= len(fm["description"]) <= 200, f"Desc len {len(fm['description'])}"

    print(f"OK: built and validated {out_path} (desc={len(WEB_DESCRIPTION)}c)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
