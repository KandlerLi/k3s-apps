#!/bin/sh
# Scores the listings fetch found (ADR 0038, property search amendment): no tools, the answer goes to stdout.
set -eu
if [ ! -s /work/listings.txt ]; then
  echo "immo: no new listings"
  : > /work/scores.txt
  exit 0
fi
CLAUDE_CODE_OAUTH_TOKEN="$(cat /etc/claude-token/token)"
export CLAUDE_CODE_OAUTH_TOKEN
printf '%s\n\n## Kriterien\n\n%s\n\n## Angebote\n\n%s\n' \
  "$(cat /etc/job/immo.md)" "$(cat /etc/immo/criteria)" "$(cat /work/listings.txt)" \
  | claude -p --tools "" --strict-mcp-config --disable-slash-commands --max-turns 2 > /work/scores.txt
[ -s /work/scores.txt ] || { echo "immo: empty answer" >&2; exit 1; }
