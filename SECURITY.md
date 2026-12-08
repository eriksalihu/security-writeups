# Security policy

## Reporting a problem

If a writeup in this repository contains something that should not be public, such as a working flag, a credential, a spoiler for an active lab, or details about a real system, please use GitHub's private vulnerability reporting ("Security" tab, then "Report a vulnerability") instead of opening a public issue.

## Authorized targets only

Every lab writeup covers a target that the author was allowed to attack: a training platform's own machines (TryHackMe, Hack The Box, PortSwigger Web Security Academy and similar) or virtual machines the author owns. Nothing here describes testing a system without permission.

## Publishing rules

- Flags are always redacted (`THM{REDACTED}`). The checker in `tools/` fails the build on a real flag.
- Writeups follow each platform's rules on what may be published, for example only retired or free content.
- No real credentials, personal data or internal IP addresses of real networks.
