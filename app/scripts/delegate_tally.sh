#!/bin/bash
# Etovucca (BallotSec Quest CTF) — Stage 3: Permission Re-delegation
# Intentionally vulnerable for educational CTF training.
# Demonstrates misconfigured privilege delegation to the `tally` user.

set -u

TALLY_CONFIG="${1:-/tmp/tally_env.conf}"

echo "[delegate_tally] Preparing tally audit environment..."

# Deliberately vulnerable: sources a user-writable configuration file
# and invokes an unqualified binary name using a mutable PATH.
if [ -f "${TALLY_CONFIG}" ]; then
    # shellcheck source=/dev/null
    source "${TALLY_CONFIG}"
fi

echo "[delegate_tally] Running tally audit helper..."
if command -v tally_audit >/dev/null 2>&1; then
    tally_audit "${AUDIT_BATCH:-default-batch}"
else
    echo "[delegate_tally] tally_audit binary not found in PATH"
    exit 1
fi
