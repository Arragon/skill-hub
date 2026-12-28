#!/usr/bin/env python3
"""Validate the UI/UX Design Suite package using only the Python standard library."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("unterminated YAML frontmatter")
    block = text[4:end]
    data: dict[str, str] = {}
    for line in block.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def check_skill(path: Path, expected_name: str) -> list[str]:
    errors: list[str] = []
    try:
        fm = parse_frontmatter(path)
    except Exception as exc:
        return [f"{path}: {exc}"]
    if fm.get("name") != expected_name:
        errors.append(f"{path}: name={fm.get('name')!r}, expected {expected_name!r}")
    desc = fm.get("description", "")
    if not desc:
        errors.append(f"{path}: missing description")
    if len(desc) > 1024:
        errors.append(f"{path}: description too long ({len(desc)} chars)")
    if path.read_text(encoding="utf-8").count("\n") > 500:
        errors.append(f"{path}: SKILL.md exceeds 500 lines")
    return errors


def visible_source(path: Path) -> str:
    # Preserve literal inline paths but exclude example blocks and hidden routes.
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"(?ms)^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*$", "", text)
    return re.sub(r"(?s)<!--.*?(?:-->|\Z)", "", text)


def linked_paths(text: str) -> list[str]:
    prose = re.sub(r"`[^`\n]*`", "", text)
    return re.findall(r"\[[^\]\n]*\]\(([^)\n]+\.(?:md|json))\)", prose)


def main() -> int:
    errors: list[str] = []
    errors += check_skill(ROOT / "SKILL.md", ROOT.name)

    manifest_path = ROOT / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("expected an object")
    except Exception as exc:
        errors.append(f"manifest.json: {exc}")
        manifest = {"subskills": []}

    subskills = manifest.get("subskills", [])
    if not isinstance(subskills, list):
        errors.append("invalid subskills list")
        subskills = []
    for name in subskills:
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9-]+", name):
            errors.append(f"invalid subskill name: {name!r}")
            continue
        path = ROOT / "subskills" / name / "SKILL.md"
        if not path.exists():
            errors.append(f"missing subskill: {path}")
            continue
        errors += check_skill(path, name)

    names = manifest.get("internal_fallback_playbooks")
    if not isinstance(names, list) or not names:
        errors.append("missing or invalid fallback list")
        names = []
    expected = set()
    for name in names:
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9-]+", name):
            errors.append(f"invalid fallback name: {name!r}")
            continue
        filename = f"fallback-{name}.md"
        if filename in expected:
            errors.append(f"duplicate fallback: {name}")
        expected.add(filename)
        if not (ROOT / "references" / filename).is_file():
            errors.append(f"missing fallback: {filename}")
    actual = {p.name for p in (ROOT / "references").glob("fallback-*.md")}
    for filename in sorted(actual - expected):
        errors.append(f"undeclared fallback: {filename}")

    # This validator can also run on a standalone copy without the hub scripts.
    index = ROOT / "references/capability-routing.md"
    if index.is_file():
        linked = [name for name in linked_paths(visible_source(index)) if name.startswith("fallback-")]
        if sorted(linked) != sorted(expected):
            errors.append("fallback index and manifest differ")
    for doc in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md"),
                *(ROOT / "subskills").glob("*/SKILL.md")]:
        if not doc.is_file() or not doc.resolve().is_relative_to(ROOT):
            errors.append(f"missing or nonportable document: {doc}")
            continue
        text = visible_source(doc)
        refs = re.findall(r"`((?:\.\.?|references|subskills)/[^`\n]+\.(?:md|json))`", text)
        refs.extend(linked_paths(text))
        for ref in refs:
            if "://" in ref:
                continue
            target = (doc.parent / ref).resolve()
            if not target.is_relative_to(ROOT):
                errors.append(f"{doc}: broken reference outside package: {ref}")
            elif "*" in ref:
                if not any(p.is_file() and p.resolve().is_relative_to(ROOT) for p in doc.parent.glob(ref)):
                    errors.append(f"{doc}: unmatched reference pattern {ref}")
            elif not target.is_file():
                errors.append(f"{doc}: broken reference {ref}")

    required_refs = [
        "references/UI-Design-manual.md",
        "references/capability-routing.md",
        "references/external-skill-adapters.md",
        "references/workflow-zero-to-one.md",
        "references/workflow-redesign.md",
        "references/workflow-small-change.md",
        "references/artifacts-and-gates.md",
        "references/component-regression.md",
        "references/quality-bar.md",
        "references/reference-research.md",
    ]
    for rel in required_refs:
        if not (ROOT / rel).exists():
            errors.append(f"missing required reference: {rel}")

    if errors:
        print("VALIDATION FAILED")
        for err in errors:
            print(f"- {err}")
        return 1

    print("VALIDATION PASSED")
    print(f"root: {ROOT}")
    print(f"subskills: {len(manifest.get('subskills', []))}")
    print(f"internal fallbacks: {len(manifest.get('internal_fallback_playbooks', []))}")
    print(f"references: {len(list((ROOT / 'references').glob('*')))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
