---
title: "Triaging the first CodeQL alerts: one fix, three dismissals"
date: 2026-12-08
category: case-study
status: published
repository: https://github.com/eriksalihu/web-security-scanner
---

# Triaging the first CodeQL alerts: one fix, three dismissals

## Summary

Turning on GitHub's CodeQL scanning for two repositories produced four HIGH alerts. One pointed at a real, if small, weakness in a test and was fixed in code. The other three were either intentional (code that exists to show a vulnerability) or a false positive, and were dismissed with a written reason. The point of the exercise: every alert gets a decision and a reason, not just a click.

## What happened

CodeQL's default setup was enabled on [owasp-top10-secure-coding](https://github.com/eriksalihu/owasp-top10-secure-coding) and [web-security-scanner](https://github.com/eriksalihu/web-security-scanner). The first scans reported:

| Repository | Alert | Location | Decision |
|---|---|---|---|
| owasp-top10-secure-coding | Use of a broken or weak cryptographic hashing algorithm on sensitive data (`py/weak-sensitive-data-hashing`) | `owasp_top10/a04_cryptographic_failures.py`, line 24 | Dismissed: used in tests |
| owasp-top10-secure-coding | Clear-text logging of sensitive information (`py/clear-text-logging-sensitive-data`) | `owasp_top10/a09_logging_failures.py`, line 17 | Dismissed: used in tests |
| web-security-scanner | Incomplete URL substring sanitization (`py/incomplete-url-substring-sanitization`) | `tests/test_scanner.py`, line 66 | Dismissed: false positive |
| web-security-scanner | Use of insecure SSL/TLS version | `tests/test_cli_and_reports.py`, line 113 | Fixed in code |

**The two intentional ones.** owasp-top10-secure-coding pairs a `vulnerable_*` function with a fixed version for each OWASP category, and tests prove the vulnerable one is exploitable. The flagged lines are the MD5 password hash in `vulnerable_hash_password` and the password written to the log in `vulnerable_log_login`. Both are the "before" half of a lesson. Ruff and Bandit had already been told about the MD5 line with `# noqa` and `# nosec` comments, but CodeQL does not read those: each tool has its own way of recording an accepted finding.

**The false positive.** The test line was `assert "http://site.example/" in seen`, where `seen` is the list of URLs a fake HTTP client received. CodeQL's rule looks for code that checks whether a URL is "safe" by searching for a substring, which is a real bug class (`evil.com/?site.example` contains `site.example`). Here nothing is being validated; the test only checks that a request was made.

**The real one.** A test starts a local HTTPS server with `ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)` and no minimum version. It only listens on `127.0.0.1` for the length of one test, so the risk was close to zero, but the fix is one line and makes the test code an example worth copying.

Two problems along the way:

- **The first owasp-top10-secure-coding scan never ran.** It was queued during a GitHub Actions outage and stayed queued for about 12 hours; cancelling it failed. Turning CodeQL default setup off and on again started a fresh scan, which finished in about a minute.
- **A dismissal comment named a function that does not exist** (`fixed_log_login`; the fixed code is the `LoginAuditor` class). The alert was reopened and dismissed again with the correct name, because a dismissal reason is only useful if the next reader can check it.

## Fix

Commit `eeff411` in web-security-scanner added one line to the test server:

```python
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.minimum_version = ssl.TLSVersion.TLSv1_2
```

All 46 tests still passed, and the next CodeQL scan closed the alert on its own. Both repositories now show 0 open code-scanning alerts.

## Lessons

- **Read the code before choosing a dismissal reason.** "Used in tests", "false positive" and "won't fix" mean different things, and the comment should say why in a way someone else can verify.
- **Suppressions do not carry across tools.** A `# nosec` comment satisfies Bandit and nothing else.
- **Cheap fixes beat dismissals.** If fixing takes one line, fix it, even in test code.
- **Scanners in CI depend on the CI platform.** When the platform is down, the pipeline is down; know how to restart a stuck scan.
