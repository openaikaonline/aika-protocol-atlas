# Security Policy

## Scope

This repository contains documentation, JSON data, Python generator/validator
scripts and a Python test suite. It does not include or execute game binaries,
does not inject code into a game process and does not ship game assets.

Security-relevant topics for this project include:

- unsafe parsing or rendering of untrusted JSON/Markdown input;
- path traversal when extractors are pointed at user-supplied directories;
- denial of service through unbounded input or generated output;
- accidental publication of local paths, credentials, binaries or game assets;
- supply-chain risks in the Python scripts (currently standard library only).

The repository is static-analysis tooling. Protection bypasses, anti-cheat
bypasses, cheats, bots and client modifications are out of scope.

## Supported versions

Only the latest revision on `main` is actively supported with security fixes.

## Reporting a vulnerability

Please do **not** report security vulnerabilities through public GitHub issues.
Use the repository's **Security** tab and open a private vulnerability report.

Include:

1. A description of the issue and its impact.
2. Minimal reproduction steps or a small synthetic input. Do **not** attach
   copyrighted game files, credentials or personal data.
3. The commit hash and Python version.

We aim to acknowledge reports promptly and coordinate disclosure after a fix
is available.
