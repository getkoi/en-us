#!/usr/bin/env python3
"""Repository checks: manifests, version, and links. Standard library only."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "en-us"
MANIFESTS = [
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
]
errors = []


def slug(heading):
    """The anchor GitHub generates for a heading."""
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path):
    return {
        slug(m.group(1))
        for m in re.finditer(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
    }


# 1. Manifests: valid JSON.
versions = {}
for name in MANIFESTS:
    try:
        data = json.loads((ROOT / name).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{name}: invalid JSON ({exc})")
        continue
    if "version" in data:
        versions[name] = data["version"]

# 2. Same version in every manifest and in the skill's frontmatter.
skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
match = re.search(r'^\s*version:\s*"?([^"\n]+)"?\s*$', skill_text, re.M)
if match:
    versions["skills/en-us/SKILL.md"] = match.group(1)
else:
    errors.append("skills/en-us/SKILL.md: version missing from frontmatter")
if len(set(versions.values())) > 1:
    detail = ", ".join(f"{k}={v}" for k, v in versions.items())
    errors.append(f"versions differ: {detail}")

# 3. Relative links, anchors, and pointers to references/.
for path in sorted(ROOT.rglob("*.md")):
    if ".git" in path.parts:
        continue
    rel = path.relative_to(ROOT)
    text = path.read_text(encoding="utf-8")
    for m in re.finditer(r"\]\(([^)\s]+)\)", text):
        target, _, anchor = m.group(1).partition("#")
        if re.match(r"[a-z]+:", target):
            continue
        dest = (path.parent / target).resolve() if target else path
        if not dest.exists():
            errors.append(f"{rel}: broken link to {m.group(1)}")
        elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
            errors.append(f"{rel}: missing anchor in {m.group(1)}")
    if SKILL_DIR in path.parents:
        for m in re.finditer(r"`(references/[\w.\-]+)`", text):
            if not (SKILL_DIR / m.group(1)).exists():
                errors.append(f"{rel}: broken pointer to {m.group(1)}")

for error in errors:
    print(f"ERROR {error}")
if errors:
    sys.exit(1)
print("Checks passed: manifests, version, and links.")
