#!/usr/bin/env bash
# Usage: rotate-vikunja-api-token.sh [--check] <laptop|remote|jobs|tasks|sticks>...
# Replaces Claude Code's Vikunja API tokens with fresh 90-day ones, scopes from
# vikunja-api-tokens.json. --check only validates the login and the scopes.
# Procedure: secrets-manager's k3s-apps/claude-code runbook.

set -euo pipefail

api="https://tasks.jkandler.de/api/v1"
region="eu-central-1"
secret_id="k3s-apps/claude-code"
pass_entry="vikunja/claude-laptop"
tunnel_pattern="ssh.*-L 6443:192.168.101.10:6443"

tmp=""
tunnel_started_by_this_script=0
cleanup() {
  [ -n "${tmp}" ] && rm -f "${tmp}"
  if [ "${tunnel_started_by_this_script}" -eq 1 ]; then
    pkill -f "${tunnel_pattern}" || true
  fi
}
trap cleanup EXIT INT TERM

fail() {
  echo "rotate-vikunja-api-token: $1" >&2
  exit 1
}

usage="usage: $(basename "$0") [--check] <laptop|remote|jobs|tasks|sticks>..."
check_only=0
if [ "${1:-}" = "--check" ]; then
  check_only=1
  shift
fi
[ $# -ge 1 ] || fail "${usage}"
for cmd in curl jq; do
  command -v "${cmd}" >/dev/null || fail "${cmd} not found"
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
config="${script_dir}/vikunja-api-tokens.json"
for name in "$@"; do
  jq -e --arg n "${name}" 'has($n)' "${config}" >/dev/null || fail "unknown token \"${name}\" -- ${usage}"
done

# The scopes are the boundary for Claude (ADR 0038): never a delete permission.
if jq -e '[.[].permissions[][]] | any(test("delete"))' "${config}" >/dev/null; then
  fail "vikunja-api-tokens.json grants a delete permission -- refusing"
fi

cat >&2 <<'EOF'
Vikunja's token endpoints take only a login session, not an API token. Copy it
from the browser: tasks.jkandler.de, developer tools, Local Storage, key "token".
EOF
read -rsp "paste the session token (input hidden): " jwt
echo >&2
[ -n "${jwt}" ] || fail "empty session token"

# Headers go through a file descriptor, so no token shows up in the process list.
vk() {
  local auth="$1"
  shift
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\nContent-Type: application/json\n' "${auth}") "$@"
}

vk "${jwt}" "${api}/user" >/dev/null || fail "the session token was refused -- copy a fresh one (log in again if needed)"

echo "==> checking the scopes against Vikunja's /routes"
routes="$(vk "${jwt}" "${api}/routes")" || fail "could not read /routes"
for name in "$@"; do
  unknown="$(jq -r --arg n "${name}" --argjson routes "${routes}" \
    '.[$n].permissions | to_entries[] | .key as $g | .value[] as $p
     | select(($routes[$g] // {}) | has($p) | not) | "\($g).\($p)"' "${config}")"
  [ -z "${unknown}" ] || fail "${name}: Vikunja doesn't offer: ${unknown//$'\n'/, }"
done
if [ "${check_only}" -eq 1 ]; then
  echo "==> login and scopes OK for: $*"
  exit 0
fi

needs_cluster=0
for name in "$@"; do
  if [ "${name}" = "laptop" ]; then
    command -v claude-pass >/dev/null || fail "claude-pass not found (dotfiles)"
  elif [ "${name}" != "sticks" ]; then
    needs_cluster=1
  fi
done
if [ "${needs_cluster}" -eq 1 ]; then
  command -v aws >/dev/null || fail "aws not found"
  command -v kubectl >/dev/null || fail "kubectl not found"
  # The cluster-admin kubeconfig from k3s-bootstrap's README.
  export KUBECONFIG="${KUBECONFIG:-${HOME}/.kube/k3s-node-1.yaml}"
  [ -f "${KUBECONFIG}" ] || fail "${KUBECONFIG} not found -- see README's 'Running it from your laptop'"
  if ! pgrep -f "${tunnel_pattern}" >/dev/null 2>&1; then
    ssh -f -N -L 6443:192.168.101.10:6443 julian@192.168.178.100
    tunnel_started_by_this_script=1
    sleep 1
  fi
fi

expires="$(date -u -d '+90 days' +%Y-%m-%dT%H:%M:%SZ)"
for name in "$@"; do
  title_prefix="$(jq -r --arg n "${name}" '.[$n].title' "${config}")"
  title="${title_prefix}-$(date +%F)"
  body="$(jq -c --arg n "${name}" --arg t "${title}" --arg e "${expires}" \
    '{title: $t, expires_at: $e, permissions: .[$n].permissions}' "${config}")"

  echo "==> ${name}: creating ${title} (expires ${expires%%T*})"
  created="$(vk "${jwt}" -X PUT "${api}/tokens" -d "${body}")" || fail "${name}: creating the token failed"
  new_id="$(jq -r .id <<<"${created}")"
  new_token="$(jq -r .token <<<"${created}")"
  [ -n "${new_token}" ] && [ "${new_token}" != "null" ] || fail "${name}: Vikunja returned no token"

  vk "${new_token}" "${api}/projects" >/dev/null || fail "${name}: the new token can't list projects -- left in place (id ${new_id}), old one untouched"

  case "${name}" in
    laptop)
      printf '%s\n' "${new_token}" | claude-pass insert -e -f "${pass_entry}" >/dev/null
      echo "    stored in claude-pass ${pass_entry}; run /mcp in Claude Code to reconnect"
      ;;
    sticks)
      file="${HOME}/.config/pass-sticks/vikunja-token"
      mkdir -p "$(dirname "${file}")"
      rm -f "${file}"
      (umask 377 && printf '%s\n' "${new_token}" > "${file}")
      echo "    stored in ${file}"
      ;;
    remote | jobs | tasks)
      key="vikunja_token_${name}"
      current="$(aws secretsmanager get-secret-value --secret-id "${secret_id}" --region "${region}" \
        --query SecretString --output text)" || fail "get-secret-value failed (aws login expired?)"
      tmp="$(umask 077 && mktemp)"
      jq --arg k "${key}" --arg v "${new_token}" '.[$k] = $v' <<<"${current}" > "${tmp}"
      aws secretsmanager put-secret-value --secret-id "${secret_id}" --region "${region}" \
        --secret-string "file://${tmp}" >/dev/null || fail "put-secret-value failed"
      rm -f "${tmp}"
      tmp=""
      es="claude-code-vikunja"
      [ "${name}" = "tasks" ] && es="claude-code-tasks"
      kubectl -n claude-code annotate externalsecret "${es}" force-sync="$(date +%s)" --overwrite >/dev/null \
        || echo "    could not force-sync ${es}; ESO picks it up within the hour"
      echo "    stored in ${secret_id} (${key}); Reloader restarts the Remote Control Pod"
      ;;
  esac
  unset new_token created

  # The old token goes only once the new one is stored and works.
  old_ids="$(vk "${jwt}" "${api}/tokens" | jq -r --arg p "${title_prefix}" --argjson keep "${new_id}" \
    '.[] | select((.title | startswith($p)) and .id != $keep) | .id')"
  for id in ${old_ids}; do
    if vk "${jwt}" -X DELETE "${api}/tokens/${id}" >/dev/null; then
      echo "    deleted old token id ${id}"
    else
      echo "    could not delete old token id ${id} -- delete it in Vikunja"
    fi
  done
done
unset jwt

echo
echo "Done. Tokens that don't start with claude-laptop/-remote/-jobs/-tasks or pass-sticks are left alone:"
echo "check Vikunja's API tokens page once, then set last_rotated in secrets-manager's rotation-schedule.json."
