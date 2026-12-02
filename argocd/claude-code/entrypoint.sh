#!/bin/sh
# An API key would bill per token instead of the subscription (ADR 0038).
set -eu
if [ -n "${ANTHROPIC_API_KEY:-}" ]; then
  echo "entrypoint: ANTHROPIC_API_KEY is set; refusing to start" >&2
  exit 1
fi
exec "$@"
