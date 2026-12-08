# security-writeups

Writeups of security labs and short case studies of real findings in my own projects, written from a defender's point of view. A small checker runs in CI so that a writeup cannot be published with a real flag or a leaked secret in it.

![CI](https://github.com/eriksalihu/security-writeups/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

> **Status:** two published case studies and the tooling are here. Lab writeups are added only after the lab has really been done, so that section is empty for now.

## Writeups

### Case studies

Short reports on something a scanner or test found in one of my repositories, what was done about it and what it taught. Every number comes from a real workflow run, commit or alert.

| Date | Writeup | Repository | Topics |
|---|---|---|---|
| 2026-12-07 | [Twelve HIGH vulnerabilities the dependency audit could not see](writeups/case-studies/2026-12-07-container-image-cves.md) | devsecops-pipeline | container scanning, Trivy, supply chain |
| 2026-12-08 | [Triaging the first CodeQL alerts: one fix, three dismissals](writeups/case-studies/2026-12-08-codeql-alert-triage.md) | web-security-scanner, owasp-top10-secure-coding | SAST, CodeQL, alert triage |

### Labs

TryHackMe rooms, Hack The Box machines and similar. Each one ends with a **Detection and defence** section: which logs would have shown the attack and what would have stopped it.

| Date | Lab | Platform | Difficulty | Topics |
|---|---|---|---|---|
| | *None yet* | | | |

## What a writeup looks like

Each writeup is a Markdown file that starts from a template in [templates/](templates/):

- [lab-writeup.md](templates/lab-writeup.md): summary, scope and authorization, walkthrough, detection and defence, lessons.
- [case-study.md](templates/case-study.md): summary, what happened, fix, lessons, open items.
- [example-lab-writeup.md](templates/example-lab-writeup.md): a **fictional** worked example of a finished lab writeup, to show the level of detail. It is not a lab that was done.

A short front-matter block at the top records the date, category, status (`draft` or `published`) and, for labs, the platform, link and difficulty.

## The checker

`tools/check_writeups.py` checks every writeup before it is merged:

| Check | Result if it fails |
|---|---|
| Front matter present, with valid category, status and date | Error |
| Every section the template requires (for published writeups) | Error (warning for drafts) |
| Real CTF flags such as `THM{...}` or `HTB{...}` (redacted ones like `THM{REDACTED}` are fine) | Error |
| Private keys, AWS access keys, GitHub tokens | Error |
| Long hex strings, which are often password hashes | Warning |

```bash
pip install -r requirements-dev.txt
python tools/check_writeups.py              # check writeups/
python tools/check_writeups.py --strict     # warnings fail too (what CI runs)
pytest -v
```

Example output:

```text
ok   writeups/case-studies/2026-12-07-container-image-cves.md
ok   writeups/case-studies/2026-12-08-codeql-alert-triage.md

2 file(s) checked, 0 problem(s).
```

CI runs Ruff, pytest, Bandit, the checker in strict mode and gitleaks on every push.

## Rules I follow

- **Authorized targets only:** training platforms' own machines or VMs I own.
- **Platform rules first:** some platforms only allow writeups for retired or free content. Check before publishing.
- **No flags, no secrets:** flags are redacted and the checker enforces it.
- **Credit sources:** any writeup or article I used is listed under References.

## Limitations

- The checker uses patterns, so it can miss an unusual flag format or a secret type it does not know. gitleaks in CI is a second line of defence.
- Long hex strings are only a warning, because hashes are often a legitimate part of a writeup.

## License

MIT
