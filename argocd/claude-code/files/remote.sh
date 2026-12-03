#!/bin/sh
# Retries until Julian has logged in and trusted /vault by hand (README.md); later exits (expired login) retry the same way.
while :; do
  claude remote-control --name second-brain --permission-mode dontAsk --spawn same-dir --capacity 2 || true
  echo "remote: not running, retrying in 60 s (login expired? see README.md)" >&2
  sleep 60
done
