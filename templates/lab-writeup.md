---
title: "Room or machine name"
date: YYYY-MM-DD
category: lab
status: draft
platform: TryHackMe            # TryHackMe, Hack The Box, PortSwigger Academy, own lab...
source: https://link-to-the-room-or-machine
difficulty: easy               # as rated by the platform
attack: []                     # optional: ATT&CK technique IDs, for example [T1190, T1078]
---

# Room or machine name

## Summary

Two or three sentences: what the target was, the main weakness, and the one thing worth remembering.

## Scope and authorization

- Target: the lab's own machine, reached through the platform's VPN or browser.
- Allowed by: the platform's terms. Check before publishing: some platforms only allow writeups for retired or free content.
- Nothing here was run against any system outside the lab.

## Walkthrough

### Recon

What you looked at first and why. Show the command and only the part of the output that matters.

```bash
nmap -sC -sV -oN nmap.txt <target-ip>
```

### Finding the weakness

What stood out, how you confirmed it, and what you tried that did not work.

### Getting access

How the weakness was used. Explain the idea, not just the command.

### Privilege escalation

If the lab had one.

Flags are always written as `THM{REDACTED}`: the checker fails the build on a real flag.

## Detection and defence

The blue-team half, and the part interviewers ask about most:

- Which logs or alerts would have shown this attack (web server logs, auth logs, Sysmon, Wazuh rules)?
- What would have prevented it (patch, configuration, least privilege, input validation)?
- Which ATT&CK techniques does it map to?

## Lessons

- One to three things learned, in your own words.

## References

- Links to documentation, CVEs or articles used. Credit any writeup you looked at.
