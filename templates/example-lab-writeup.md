---
title: "Worked example: outdated CMS to root on a practice web server"
date: 2026-12-08
category: lab
status: draft
platform: Fictional example     # not a real room or machine
source: none
difficulty: easy
attack: [T1078, T1505.003, T1053.003]
---

# Worked example: outdated CMS to root on a practice web server

> **This writeup is fictional.** The target, the steps and the output are invented to show how a filled-in writeup should look. It does not describe a lab that was done. Real writeups go in [../writeups/labs/](../writeups/labs/).

## Summary

An imaginary practice web server ran an outdated CMS with the default admin password. The theme editor allowed PHP, which gave a web shell, and a world-writable script run by root's cron gave root. The lesson: two small misconfigurations, default credentials and loose file permissions, add up to a full compromise.

## Scope and authorization

- Target: an imaginary lab VM on an isolated network.
- In a real lab: only a training platform's own machine or a VM you own, within the platform's rules.

## Walkthrough

### Recon

A service scan finds two open ports:

```text
$ nmap -sC -sV -oN nmap.txt 10.10.0.5
22/tcp open  ssh   OpenSSH 8.9
80/tcp open  http  Apache 2.4.52
```

The website footer shows the CMS name and an old version number.

### Finding the weakness

The CMS admin page is at `/admin`. Before trying anything noisy, the vendor's default credentials are worth one attempt: `admin` / `admin` works. Brute force is not needed and would show up loudly in the logs.

### Getting access

The admin panel has a theme editor that saves PHP files to the web root. Adding a one-line command runner to a theme file gives command execution as `www-data`. The idea that matters: any feature that lets an admin edit server-side code turns an admin login into code execution.

### Privilege escalation

Listing cron jobs shows a backup script that root runs every minute:

```text
$ cat /etc/crontab
* * * * * root /opt/backup/backup.sh
$ ls -l /opt/backup/backup.sh
-rwxrwxrwx 1 root root 112 backup.sh
```

The script is world-writable, so a line added to it runs as root a minute later. Flag: `THM{REDACTED}`.

## Detection and defence

| Stage | What would show it | What would prevent it |
|---|---|---|
| Default admin login | Web server log: a successful POST to `/admin/login` from an unknown IP | Change default credentials at install; restrict `/admin` by IP or VPN |
| Theme editor web shell | File integrity monitoring (for example Wazuh syscheck) on the web root; `www-data` starting `sh` or `bash` in auditd or Sysmon for Linux | Disable the theme editor; make the web root read-only for the web server user |
| Cron script edit | File integrity monitoring on `/opt/backup/`; a new child process of `cron` | Scripts run by root owned by root with mode `755`, never world-writable |

ATT&CK: T1078 Valid Accounts (default credentials), T1505.003 Web Shell, T1053.003 Cron.

## Lessons

- Check for default credentials early; it is quick, quiet and often works.
- Permissions on anything root runs are as important as root's password.
- Each stage leaves a trace in a different log, so detection needs web logs, process logs and file integrity monitoring together.

## References

- MITRE ATT&CK techniques T1078, T1505.003 and T1053.003.
