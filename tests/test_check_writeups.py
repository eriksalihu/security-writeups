from pathlib import Path

import pytest

from tools.check_writeups import check_file, main, parse_front_matter

ROOT = Path(__file__).resolve().parent.parent

CASE_STUDY = """---
title: "Example"
date: 2026-12-01
category: case-study
status: published
repository: https://github.com/example/repo
---

# Example

## Summary
text

## What happened
text

## Fix
text

## Lessons
text
"""

LAB = """---
title: "Example room"
date: 2026-12-01
category: lab
status: published
platform: TryHackMe
source: https://example.com/room
difficulty: easy
---

## Summary
## Scope and authorization
## Walkthrough
## Detection and defence
## Lessons
"""


def write(tmp_path: Path, text: str, name: str = "w.md") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_valid_case_study_passes(tmp_path):
    report = check_file(write(tmp_path, CASE_STUDY))
    assert report.errors == []
    assert report.warnings == []


def test_valid_lab_passes(tmp_path):
    assert check_file(write(tmp_path, LAB)).errors == []


def test_missing_front_matter(tmp_path):
    report = check_file(write(tmp_path, "# No front matter\n"))
    assert any("missing front matter" in e for e in report.errors)


def test_unclosed_front_matter_counts_as_missing():
    meta, _ = parse_front_matter("---\ntitle: x\n")
    assert meta is None


def test_inline_comments_are_ignored():
    meta, _ = parse_front_matter("---\nplatform: TryHackMe   # or HTB\nsource: https://x.example/a#b\n---\n")
    assert meta == {"platform": "TryHackMe", "source": "https://x.example/a#b"}


def test_bad_category(tmp_path):
    report = check_file(write(tmp_path, CASE_STUDY.replace("category: case-study", "category: blog")))
    assert any("category must be one of" in e for e in report.errors)


def test_missing_required_key(tmp_path):
    report = check_file(write(tmp_path, LAB.replace("platform: TryHackMe\n", "")))
    assert any("'platform'" in e for e in report.errors)


def test_bad_date_and_status(tmp_path):
    text = CASE_STUDY.replace("2026-12-01", "01/12/2026").replace("status: published", "status: done")
    report = check_file(write(tmp_path, text))
    assert any("date must be" in e for e in report.errors)
    assert any("status must be" in e for e in report.errors)


def test_published_writeup_needs_every_section(tmp_path):
    report = check_file(write(tmp_path, CASE_STUDY.replace("## Fix\n", "")))
    assert "missing section '## Fix'" in report.errors


def test_draft_missing_section_is_only_a_warning(tmp_path):
    text = CASE_STUDY.replace("status: published", "status: draft").replace("## Fix\n", "")
    report = check_file(write(tmp_path, text))
    assert report.errors == []
    assert any("draft: missing section '## Fix'" in w for w in report.warnings)


@pytest.mark.parametrize("flag", ["THM{s3cr3t_fl4g}", "HTB{abc123}", "flag{hello}", "picoCTF{x_y_z}"])
def test_real_flags_fail(tmp_path, flag):
    report = check_file(write(tmp_path, CASE_STUDY + f"\nThe flag was {flag}\n"))
    assert any("looks like a real flag" in e for e in report.errors)


@pytest.mark.parametrize("flag", ["THM{REDACTED}", "HTB{...}", "flag{}"])
def test_redacted_flags_pass(tmp_path, flag):
    assert check_file(write(tmp_path, CASE_STUDY + f"\nThe flag was {flag}\n")).errors == []


@pytest.mark.parametrize(
    ("secret", "name"),
    [
        ("-----BEGIN " + "OPENSSH PRIVATE KEY-----", "private key"),
        ("-----BEGIN " + "PRIVATE KEY-----", "private key"),
        ("AK" + "IA" + "ABCDEFGHIJKLMNOP", "AWS access key"),
        ("gh" + "p_" + "a" * 36, "GitHub token"),
    ],
)
def test_secrets_fail(tmp_path, secret, name):
    report = check_file(write(tmp_path, CASE_STUDY + f"\n{secret}\n"))
    assert any(name in e for e in report.errors)


def test_output_never_echoes_the_secret(tmp_path, capsys):
    """Messages name the kind of secret and the line, never the secret itself."""
    secret = "gh" + "p_" + "Z" * 36
    assert main([str(write(tmp_path, CASE_STUDY + f"\n{secret}\n"))]) == 1
    out = capsys.readouterr().out
    assert "GitHub token" in out
    assert secret not in out


def test_hash_is_a_warning_not_an_error(tmp_path):
    report = check_file(write(tmp_path, CASE_STUDY + "\n5f4dcc3b5aa765d61d8327deb882cf99\n"))
    assert report.errors == []
    assert any("long hex string" in w for w in report.warnings)


def test_unreadable_file_is_an_error(tmp_path):
    path = tmp_path / "bad.md"
    path.write_bytes(b"\xff\xfe\x00bad")
    assert any("cannot read file" in e for e in check_file(path).errors)


def test_main_exit_codes(tmp_path, capsys):
    good = write(tmp_path, CASE_STUDY, "good.md")
    bad = write(tmp_path, CASE_STUDY + "\nTHM{real}\n", "bad.md")
    assert main([str(good)]) == 0
    assert main([str(bad)]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_strict_turns_warnings_into_errors(tmp_path):
    path = write(tmp_path, CASE_STUDY + "\n5f4dcc3b5aa765d61d8327deb882cf99\n")
    assert main([str(path)]) == 0
    assert main(["--strict", str(path)]) == 1


def test_directory_scan_skips_readme(tmp_path, capsys):
    write(tmp_path, "# Index, no front matter\n", "README.md")
    write(tmp_path, CASE_STUDY, "one.md")
    assert main([str(tmp_path)]) == 0
    assert "1 file(s) checked" in capsys.readouterr().out


def test_empty_directory(tmp_path, capsys):
    assert main([str(tmp_path)]) == 0
    assert "No writeups found" in capsys.readouterr().out


def test_repository_writeups_pass_strict():
    """The writeups in this repository must pass the strictest check."""
    assert main(["--strict", str(ROOT / "writeups")]) == 0


def test_templates_have_every_required_section():
    for name, category in [("lab-writeup.md", "lab"), ("case-study.md", "case-study")]:
        text = (ROOT / "templates" / name).read_text(encoding="utf-8")
        meta, body = parse_front_matter(text)
        assert meta is not None and meta["category"] == category
        report = check_file(ROOT / "templates" / name)
        assert not [w for w in report.warnings if "missing section" in w]
