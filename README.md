<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg">
    <img alt="Etovucca CTF" src="./assets/banner-dark.svg" width="100%">
  </picture>
</div>

# Etovucca (BallotSec Quest CTF)

Deliberately vulnerable electronic voting-machine Capture The Flag (CTF) lab built to practice chaining application and systems vulnerabilities from unauthenticated web access to privileged audit-binary compromise.

> **Educational Use Only:** This repository contains intentionally vulnerable code for local security training inside an isolated Docker container. Do **not** deploy on public networks.

---


## Live Lab Verification Preview

<p align="center">
  <img src="./assets/demo-preview.svg" alt="Etovucca CTF - Live Lab Verification Preview" width="100%">
</p>

## Attack Chain Overview

```mermaid
flowchart LR
    A["Unauthenticated User"] -->|"Stage 1: Stored/Reflected XSS"| B["app/web/server.py<br/>Admin Token Leak"]
    B -->|"Stage 2: CGI / Env Injection"| C["app/cgi-bin/status.sh<br/>webuser Shell"]
    C -->|"Stage 3: Sudo / PATH Re-delegation"| D["app/scripts/delegate_tally.sh<br/>tally User Pivot"]
    D -->|"Stage 4: Stack Buffer Overflow"| E["app/src/tally_audit.c<br/>Audit Seal Compromise"]
```

---

## Quick Start

### 1. Run with Docker Compose (Recommended)
The container binds strictly to `127.0.0.1:8080` so it is only reachable from your local machine:

```bash
docker compose up --build
```

Then visit `http://127.0.0.1:8080` in your browser.

### 2. Run Local Verification Tests (No Docker Required)
```bash
python3 -m unittest discover -s tests -v
```

---

## Rules of Engagement

1. **Localhost Only:** Keep the service bound to `127.0.0.1:8080:8080`.
2. **Contained Scope:** Perform all testing exclusively against your local `etovucca-ctf` container.
3. **Learn & Remediate:** Review [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md) for both vulnerability mechanics and defensive fixes.

---

## Vulnerability & Remediation Matrix

| Stage | Component | Vulnerability Class | Defensive Remediation |
| :--- | :--- | :--- | :--- |
| **1** | `app/web/server.py` | Reflected & Stored XSS | Context-aware output encoding (`html.escape`), strict CSP, `HttpOnly` cookies |
| **2** | `app/cgi-bin/status.sh` | Legacy CGI / Shell Injection | Remove `eval` on untrusted input; use parameterized non-shell handlers |
| **3** | `app/scripts/delegate_tally.sh` | Permission Re-delegation (`sudo` + `PATH`) | Use absolute binary paths, `secure_path`, and never `source` `/tmp` configs |
| **4** | `app/src/tally_audit.c` | Stack Buffer Overflow (`strcpy`) | Use bounded `snprintf()`, enable `-fstack-protector-strong`, NX, and PIE |
