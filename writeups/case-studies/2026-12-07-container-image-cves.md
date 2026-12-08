---
title: "Twelve HIGH vulnerabilities the dependency audit could not see"
date: 2026-12-07
category: case-study
status: published
repository: https://github.com/eriksalihu/devsecops-pipeline
---

# Twelve HIGH vulnerabilities the dependency audit could not see

## Summary

The first run of the security pipeline in [devsecops-pipeline](https://github.com/eriksalihu/devsecops-pipeline) passed the dependency audit but failed the container scan: Trivy found 12 HIGH vulnerabilities with fixes available. None of them came from the app's own dependencies. They came from the base image. Upgrading the OS packages and removing the Python installers from the final image brought the count to zero.

## What happened

The pipeline runs four checks on every push: gitleaks (secrets), Semgrep (code patterns), pip-audit (Python dependencies) and Trivy (the built Docker image). The Trivy gate fails the build on any HIGH or CRITICAL vulnerability that has a fix:

```bash
trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 <image>
```

On security workflow run #1 (commit `5dc0983`), three checks passed and Trivy failed:

| Check | Result |
|---|---|
| gitleaks | No leaks |
| Semgrep | 0 findings |
| pip-audit | No known vulnerabilities in `requirements.txt` |
| Trivy | 12 HIGH, 0 CRITICAL, all with a fix available |

The 12 findings split into two groups:

- **7 in Debian packages** of the `python:3.13-slim` base image: OpenSSL (`libssl3t64`, `openssl`, `openssl-provider-legacy`, two denial-of-service CVEs) and `libzstd1` (one information-disclosure CVE). Fixed versions were already in Debian's security repository; the base image was simply built before they were published.
- **5 in Python packages**: `msgpack`, `setuptools` and `urllib3`. None of them is in `requirements.txt`. They are part of the packaging tools that ship inside the base image.

That second group is why pip-audit passed. pip-audit checks the dependency list it is given, and these packages were never on that list.

The full table of packages, CVEs and versions is in the repository's [docs/FINDINGS.md](https://github.com/eriksalihu/devsecops-pipeline/blob/main/docs/FINDINGS.md).

## Fix

Commit `194d61f` changed the Dockerfile in two ways:

1. **`apt-get upgrade` during the build**, so the image picks up Debian security fixes published after the base image was built.
2. **`pip uninstall -y pip setuptools wheel`** after the app's dependencies are installed. The running app never installs packages, so the installers are pure attack surface.

Security workflow run #3 on that commit passed every check, including the Trivy gate with 0 HIGH or CRITICAL fixable findings.

## Lessons

- **Scan what you ship, not only what you declare.** A dependency audit covers your `requirements.txt`. The container also holds an operating system and whatever the base image installed.
- **"Fixed version available" is the useful filter.** The informational report still lists 183 Debian vulnerabilities with no fix yet. Failing the build on those would block every push with nothing to do about it. Failing on fixable HIGH and CRITICAL findings gives a gate that is strict and actionable.
- **Remove tools the app does not need at runtime.** Uninstalling pip, setuptools and wheel removed three vulnerable packages and makes it harder for an attacker to install anything after getting in.

## Open items

- A smaller base image, such as a distroless Python image, would remove most of the unfixed Debian findings.
