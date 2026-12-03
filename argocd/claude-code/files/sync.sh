#!/bin/sh
# Two-way vault sync (ADR 0038): "once" before the agent starts, "loop" next to it, with a last sync on shutdown.
set -eu
sync_vault() {
  nextcloudcmd --non-interactive -s -n --exclude /etc/sync/sync-exclude.lst \
    --path /Shared/second-brain /vault http://nextcloud.jkandler.de
}
if [ "${1:-loop}" = once ]; then
  sync_vault
  exit
fi
trap 'echo "sync: last sync before shutdown"; sync_vault || true; exit 0' TERM INT
while :; do
  sleep 120 &
  wait $!
  sync_vault || echo "sync: failed, retrying in 2 minutes" >&2
done
