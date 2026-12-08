"""Check security writeups before they are published.

Every writeup in writeups/ is a Markdown file with a small front-matter block
and a fixed set of sections. This script checks three things:

1. The front matter is complete and valid (title, date, category, status...).
2. The sections the template asks for are all there.
3. Nothing that must not be published slipped in: real CTF flags, private
   keys, cloud access keys or GitHub tokens.

Usage:
    python tools/check_writeups.py                # check writeups/
    python tools/check_writeups.py path/to/file.md
    python tools/check_writeups.py --strict       # warnings count as errors

Exit code 0 means no errors, 1 means at least one error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

CATEGORIES = {"lab", "case-study"}
STATUSES = {"draft", "published"}

REQUIRED_KEYS = {
    "lab": ["title", "date", "category", "status", "platform", "source", "difficulty"],
    "case-study": ["title", "date", "category", "status", "repository"],
}

REQUIRED_SECTIONS = {
    "lab": ["Summary", "Scope and authorization", "Walkthrough", "Detection and defence", "Lessons"],
    "case-study": ["Summary", "What happened", "Fix", "Lessons"],
}

# Flags look like THM{...}, HTB{...}, flag{...}, picoCTF{...}. A redacted flag
# such as THM{REDACTED} or HTB{...} is allowed.
FLAG_RE = re.compile(r"\b(?:THM|HTB|flag|FLAG|picoCTF|CTF)\{([^}\n]*)\}")
REDACTED_FLAG_VALUES = {"REDACTED", "redacted", "...", "…", "", "xxx", "XXX"}

# Patterns are built from pieces so this file does not trip secret scanners.
SECRET_PATTERNS = {
    "private key": re.compile("-----BEGIN " + r"(?:[A-Z]+ )?" + "PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\b" + "AK" + r"IA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\b" + "gh" + r"[pousr]_[A-Za-z0-9]{36,}\b"),
}

# 32+ hex characters is often a password hash. Hashes are common in writeups
# (a cracked hash is part of the story), so this is only a warning.
HASH_RE = re.compile(r"\b[a-fA-F0-9]{32,}\b")

HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


@dataclass
class Report:
    path: Path
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def parse_front_matter(text: str) -> tuple[dict[str, str] | None, str]:
    """Return (front matter, body). Front matter is None if it is missing."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            meta: dict[str, str] = {}
            for raw in lines[1:i]:
                if not raw.strip() or raw.lstrip().startswith("#"):
                    continue
                key, sep, value = raw.partition(":")
                if sep:
                    # Drop a trailing "# comment"; a "#" inside a URL has no space before it.
                    value = value.split(" #", 1)[0]
                    meta[key.strip()] = value.strip().strip("\"'")
            return meta, "\n".join(lines[i + 1 :])
    return None, text


def check_front_matter(meta: dict[str, str], report: Report) -> str | None:
    category = meta.get("category", "")
    if category not in CATEGORIES:
        report.errors.append(f"category must be one of {sorted(CATEGORIES)}, got {category!r}")
        return None
    for key in REQUIRED_KEYS[category]:
        if not meta.get(key):
            report.errors.append(f"front matter is missing {key!r}")
    status = meta.get("status", "")
    if status and status not in STATUSES:
        report.errors.append(f"status must be one of {sorted(STATUSES)}, got {status!r}")
    date = meta.get("date", "")
    if date:
        try:
            dt.date.fromisoformat(date)
        except ValueError:
            report.errors.append(f"date must be YYYY-MM-DD, got {date!r}")
    return category


def check_sections(body: str, category: str, report: Report) -> None:
    headings = {h.strip().lower() for h in HEADING_RE.findall(body)}
    for section in REQUIRED_SECTIONS[category]:
        if section.lower() not in headings:
            report.errors.append(f"missing section '## {section}'")


def check_content(text: str, report: Report) -> None:
    for number, line in enumerate(text.splitlines(), start=1):
        for match in FLAG_RE.finditer(line):
            if match.group(1).strip() not in REDACTED_FLAG_VALUES:
                report.errors.append(f"line {number}: looks like a real flag; replace it with {{REDACTED}}")
        for name, pattern in SECRET_PATTERNS.items():
            if pattern.search(line):
                report.errors.append(f"line {number}: looks like a {name}; remove it")
        if HASH_RE.search(line):
            report.warnings.append(f"line {number}: long hex string (a hash?); make sure it is safe to publish")


def check_file(path: Path) -> Report:
    report = Report(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        report.errors.append(f"cannot read file: {exc}")
        return report
    meta, body = parse_front_matter(text)
    if meta is None:
        report.errors.append("missing front matter (a block between two '---' lines at the top)")
    else:
        category = check_front_matter(meta, report)
        if category and meta.get("status") == "published":
            check_sections(body, category, report)
        elif category:
            # Drafts may be unfinished, but a missing section is worth a reminder.
            draft = Report(path)
            check_sections(body, category, draft)
            report.warnings.extend(f"draft: {msg}" for msg in draft.errors)
    check_content(text, report)
    return report


def find_writeups(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for p in paths:
        if p.is_dir():
            files.extend(f for f in sorted(p.rglob("*.md")) if f.name.lower() != "readme.md")
        else:
            files.append(p)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check security writeups before publishing.")
    parser.add_argument("paths", nargs="*", type=Path, default=[Path("writeups")])
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args(argv)

    files = find_writeups(args.paths)
    if not files:
        print("No writeups found.")
        return 0

    error_count = 0
    for report in map(check_file, files):
        problems = report.errors + (report.warnings if args.strict else [])
        status = "FAIL" if problems else "ok"
        print(f"{status:4} {report.path}")
        for msg in report.errors:
            print(f"     error: {msg}")
        for msg in report.warnings:
            print(f"     warning: {msg}")
        error_count += len(problems)

    print(f"\n{len(files)} file(s) checked, {error_count} problem(s).")
    return 1 if error_count else 0


if __name__ == "__main__":
    sys.exit(main())
