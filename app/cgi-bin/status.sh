#!/bin/bash
# Etovucca (BallotSec Quest CTF) — Stage 2: Legacy CGI Status Handler
# Intentionally vulnerable for educational CTF training.
# Demonstrates unsafe handling of untrusted HTTP/environment input in a shell CGI.

echo "Content-Type: text/plain"
echo ""
echo "Etovucca System Status"
echo "======================"

# Intentionally unsafe: evaluates User-Agent / QUERY_STRING in a subshell
# without input validation, simulating legacy CGI / Shellshock-style
# environment injection risks.
NODE_INFO="${HTTP_USER_AGENT:-unknown}"
QUERY_DIAG="${QUERY_STRING:-status=ok}"

echo "Node Agent: ${NODE_INFO}"
# Deliberately vulnerable evaluation for CTF Stage 2
eval "echo \"Diagnostic: ${QUERY_DIAG}\""
