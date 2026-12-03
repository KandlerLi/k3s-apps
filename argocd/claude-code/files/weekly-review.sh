#!/bin/sh
# One weekly review (ADR 0038): fails unless Claude wrote the expected file.
set -eu
out="/vault/00-inbox/claude/$(date +%F)-wochenrueckblick.md"
if [ -e "$out" ]; then
  echo "weekly-review: $out exists already, nothing to do"
  exit 0
fi
mkdir -p /vault/00-inbox/claude
changed="$(cd /vault && find . -name '*.md' -mtime -7 ! -path './00-inbox/claude/*' | sort)"
CLAUDE_CODE_OAUTH_TOKEN="$(cat /etc/claude-token/token)"
export CLAUDE_CODE_OAUTH_TOKEN
printf '%s\n\nDatum: %s\nZieldatei: %s\nGeänderte Notizen:\n%s\n' \
  "$(cat /etc/job/weekly-review.md)" "$(date +%F)" "$out" "${changed:-keine}" \
  | claude -p --permission-mode dontAsk --strict-mcp-config --max-turns 60
[ -s "$out" ] || { echo "weekly-review: $out was not written" >&2; exit 1; }
