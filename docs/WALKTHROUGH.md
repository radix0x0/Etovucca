# Etovucca (BallotSec Quest CTF) - Walkthrough & Remediation Guide

> **Disclaimer:** This guide is strictly for educational use inside the local Dockerized Etovucca CTF environment.

---

## Stage 1: Cross-Site Scripting (XSS) - `app/web/server.py`

### Vulnerability Mechanism
In `render_portal_page()`, both the `search_query` parameter (`GET /?q=...`) and stored `FEEDBACK_ENTRIES` comments (`POST /feedback`) are interpolated directly into HTML without output encoding. When an administrator bot reviews feedback via `GET /admin/review`, the presence of unescaped script markup simulates a privileged session token exposure (`ETOVUCCA_ADMIN_TOKEN` and `FLAG_STAGE_1`).

### Conceptual Verification
1. Submit a benign HTML/script marker to `/feedback` or pass it via the `q` query parameter on `/` to observe unescaped rendering in the DOM.
2. Trigger `GET /admin/review` to observe the simulated admin session alert and Stage 1 flag.

### Defensive Remediation
- Always apply context-aware output encoding (`html.escape()` in Python) to all user-supplied values before rendering in HTML.
- Enforce a strict `Content-Security-Policy` (CSP) header (e.g., `default-src 'self'; script-src 'self'`) and mark session cookies `HttpOnly`, `Secure`, and `SameSite=Strict`.

---

## Stage 2: Legacy CGI Command Injection - `app/cgi-bin/status.sh`

### Vulnerability Mechanism
`app/cgi-bin/status.sh` reads untrusted HTTP environment variables (`HTTP_USER_AGENT` and `QUERY_STRING`) and passes `QUERY_DIAG` directly into `eval`. This mirrors legacy CGI and Shellshock-style environment-to-shell injection flaws where untrusted metadata is interpreted by `/bin/bash`.

### Conceptual Verification
- Inspect `app/cgi-bin/status.sh` to see how `QUERY_STRING` reaches `eval`.
- Inside the container, supplying shell metacharacters in the query or environment context demonstrates unintended command evaluation as `webuser`.

### Defensive Remediation
- Never pass untrusted HTTP headers or query strings to `eval`, `sh -c`, or backticks.
- Replace shell-based CGI scripts with parameterized application handlers, and keep `bash` and CGI interfaces patched and disabled when unused.

---

## Stage 3: Permission Re-delegation - `app/scripts/delegate_tally.sh`

### Vulnerability Mechanism
`webuser` is granted passwordless `sudo` access to run `/opt/etovucca/app/scripts/delegate_tally.sh` as the `tally` user. However, the script:
1. Sources a user-controllable configuration path (`$1`, defaulting to `/tmp/tally_env.conf`).
2. Resolves `tally_audit` via `PATH` rather than an absolute, root-owned path.

### Conceptual Verification
- Check `sudo -l` as `webuser` inside the container to identify the delegated script.
- Providing a custom environment configuration or `PATH` override demonstrates how `webuser` can influence execution under the `tally` user context.

### Defensive Remediation
- Restrict `sudoers` entries with `NOEXEC` where appropriate and never allow delegated scripts to `source` files from world-writable directories like `/tmp`.
- Use absolute paths (`/usr/local/bin/tally_audit`) and sanitize `PATH` (`env_reset`, `secure_path` in `/etc/sudoers`).

---

## Stage 4: Memory Corruption (Stack Buffer Overflow) - `app/src/tally_audit.c`

### Vulnerability Mechanism
`process_batch_label()` copies an arbitrary-length `argv[1]` string into a fixed 64-byte stack buffer (`char batch_buf[64]`) using `strcpy()`. The binary is compiled in Docker with `-fno-stack-protector -z execstack -no-pie` to disable stack canaries, NX, and PIE for educational binary exploitation practice.

### Conceptual Verification
- Inspect `app/src/tally_audit.c` and `app/src/Makefile`.
- Passing an oversized batch label exceeds the 64-byte stack allocation, illustrating control-flow corruption risk; running with `--seal` exercises the target `print_audit_seal()` routine.

### Defensive Remediation
- Replace unbounded `strcpy()` with bounded alternatives (`snprintf()` or `strncpy()` with explicit null-termination and length validation).
- Enable compiler and linker hardening flags in production: `-fstack-protector-strong`, `-D_FORTIFY_SOURCE=2`, `-Wl,-z,relro,-z,now`, and PIE (`-fPIE -pie`).
