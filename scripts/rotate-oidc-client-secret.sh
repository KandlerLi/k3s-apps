#!/usr/bin/env bash
# Usage: rotate-oidc-client-secret.sh <grafana|bulwark|paperless|vaultwarden|vikunja|nextcloud|argocd|argocd-platform> [--new]
# --new: a client's first secret pair, where both keys don't exist yet.
# Rotates an Authelia OIDC client secret pair; procedure per client in secrets-manager's runbooks.

set -euo pipefail

region="eu-central-1"
authelia_secret_id="home-infra/authelia"
tunnel_pattern="ssh.*-L 6443:192.168.101.10:6443"

fail() {
  echo "rotate-oidc-client-secret: $1" >&2
  exit 1
}

[ $# -eq 1 ] || { [ $# -eq 2 ] && [ "$2" = "--new" ]; } || fail "usage: $(basename "$0") <grafana|bulwark|paperless|vaultwarden|vikunja|nextcloud|argocd|argocd-platform> [--new]"
client="$1"
new_client="${2:-}"
# Set for clients whose values moved to Parameter Store (ADR 0044).
client_parameter=""
case "$client" in
  grafana)
    client_secret_id="home-infra/grafana"
    ;;
  bulwark)
    client_parameter="/k3s-apps/bulwark/oidc-client-secret"
    ;;
  paperless)
    client_secret_id="k3s-apps/paperless"
    ;;
  vaultwarden)
    client_secret_id="k3s-apps/vaultwarden"
    ;;
  vikunja)
    client_secret_id="k3s-apps/vikunja"
    ;;
  nextcloud)
    client_secret_id="home-infra/nextcloud"
    ;;
  argocd | argocd-platform)
    client_secret_id="home-infra/argocd"
    ;;
  *)
    fail "usage: $(basename "$0") <grafana|bulwark|paperless|vaultwarden|vikunja|nextcloud|argocd|argocd-platform> [--new]"
    ;;
esac
hash_key="authelia_oidc_${client//-/_}_client_secret_hash"
plaintext_key="authelia_oidc_${client//-/_}_client_secret"

command -v jq >/dev/null || fail "jq not found"
command -v aws >/dev/null || fail "aws not found"
command -v kubectl >/dev/null || fail "kubectl not found"
command -v ssh >/dev/null || fail "ssh not found"

tmp_authelia=""
tmp_client=""
tunnel_started_by_this_script=0
cleanup() {
  [ -n "${tmp_authelia}" ] && rm -f "${tmp_authelia}"
  [ -n "${tmp_client}" ] && rm -f "${tmp_client}"
  if [ "${tunnel_started_by_this_script}" -eq 1 ]; then
    echo "==> closing the SSH tunnel this script started"
    pkill -f "${tunnel_pattern}" || true
  fi
}
trap cleanup EXIT INT TERM

read -rsp "paste the new PLAINTEXT client secret (input hidden): " plaintext
echo >&2
read -rsp "paste the new pbkdf2 HASH (input hidden): " hash
echo >&2

for v in plaintext hash; do
  val="${!v}"
  val="${val#"${val%%[![:space:]]*}"}"
  val="${val%"${val##*[![:space:]]}"}"
  printf -v "$v" '%s' "$val"
done
[ -n "${plaintext}" ] || fail "empty plaintext"
[ -n "${hash}" ] || fail "empty hash"
case "${plaintext}" in
  *[[:space:]]*) fail "plaintext contains whitespace -- paste just the value" ;;
  '$'*) fail "the plaintext looks like a pbkdf2 hash (starts with \$) -- did you swap plaintext and hash?" ;;
esac
case "${hash}" in
  *[[:space:]]*) fail "hash contains whitespace -- paste just the value" ;;
  '$'*) ;;
  *) fail "the hash doesn't look like a pbkdf2 modular-crypt hash (expected to start with \$) -- did you swap plaintext and hash?" ;;
esac
[ "${plaintext}" != "${hash}" ] || fail "plaintext and hash are identical -- something's wrong"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(dirname "${script_dir}")"
cd "${repo_root}"

export KUBECONFIG="${KUBECONFIG:-${HOME}/.kube/k3s-node-1.yaml}"
[ -f "${KUBECONFIG}" ] || fail "${KUBECONFIG} not found -- see README's 'Running it from your laptop'"

if pgrep -f "${tunnel_pattern}" >/dev/null 2>&1; then
  echo "==> SSH tunnel already open, leaving it alone"
else
  echo "==> starting SSH tunnel to the k3s apiserver"
  ssh -f -N -L 6443:192.168.101.10:6443 julian@192.168.178.100
  tunnel_started_by_this_script=1
  sleep 1
fi

if [ -n "${client_parameter}" ]; then
  aws ssm get-parameter --name "${client_parameter}" --region "${region}" --query Parameter.Version --output text >/dev/null \
    || fail "can't read ${client_parameter} -- nothing was changed"
fi

echo "==> writing the new hash into ${authelia_secret_id}"
authelia_json="$(aws secretsmanager get-secret-value --secret-id "${authelia_secret_id}" --region "${region}" \
  --query SecretString --output text)" || fail "get-secret-value for ${authelia_secret_id} failed"
if [ -n "${new_client}" ]; then
  echo "${authelia_json}" | jq -e --arg k "${hash_key}" 'has($k) | not' >/dev/null \
    || fail "${authelia_secret_id} already has \"${hash_key}\" -- drop --new to rotate it"
else
  echo "${authelia_json}" | jq -e --arg k "${hash_key}" 'has($k)' >/dev/null \
    || fail "${authelia_secret_id} has no \"${hash_key}\" key -- aborting rather than guessing"
fi
tmp_authelia="$(mktemp)"
echo "${authelia_json}" | jq --arg k "${hash_key}" --arg v "${hash}" '.[$k] = $v' > "${tmp_authelia}"
aws secretsmanager put-secret-value --secret-id "${authelia_secret_id}" --region "${region}" \
  --secret-string "file://${tmp_authelia}" --query VersionId --output text >/dev/null \
  || fail "put-secret-value for ${authelia_secret_id} failed"

if [ -n "${client_parameter}" ]; then
  echo "==> writing the new plaintext into ${client_parameter}"
  printf '%s' "${plaintext}" | aws ssm put-parameter --name "${client_parameter}" --region "${region}" \
    --type SecureString --overwrite --value file:///dev/stdin >/dev/null \
    || fail "put-parameter for ${client_parameter} failed"
else
  echo "==> writing the new plaintext into ${client_secret_id}"
  client_json="$(aws secretsmanager get-secret-value --secret-id "${client_secret_id}" --region "${region}" \
    --query SecretString --output text)" || fail "get-secret-value for ${client_secret_id} failed"
  if [ -n "${new_client}" ]; then
    echo "${client_json}" | jq -e --arg k "${plaintext_key}" 'has($k) | not' >/dev/null \
      || fail "${client_secret_id} already has \"${plaintext_key}\" -- drop --new to rotate it"
  else
    echo "${client_json}" | jq -e --arg k "${plaintext_key}" 'has($k)' >/dev/null \
      || fail "${client_secret_id} has no \"${plaintext_key}\" key -- aborting rather than guessing"
  fi
  tmp_client="$(mktemp)"
  echo "${client_json}" | jq --arg k "${plaintext_key}" --arg v "${plaintext}" '.[$k] = $v' > "${tmp_client}"
  aws secretsmanager put-secret-value --secret-id "${client_secret_id}" --region "${region}" \
    --secret-string "file://${tmp_client}" --query VersionId --output text >/dev/null \
    || fail "put-secret-value for ${client_secret_id} failed"
fi

# ESO picks both values up within its hourly refresh; forcing it switches Authelia and the client together.
now="$(date +%s)"
echo "==> forcing ESO to sync Authelia's config (Reloader restarts Authelia)"
kubectl -n auth annotate externalsecret authelia-config force-sync="${now}" --overwrite >/dev/null
case "${client}" in
  grafana) client_es=(monitoring grafana-oidc-client-secret) ;;
  bulwark) client_es=(apps bulwark-oidc) ;;
  paperless) client_es=(apps paperless-env) ;;
  vaultwarden) client_es=(apps vaultwarden-sso) ;;
  # Reloader restarts Nextcloud; its start hook re-registers the provider with the new secret (ADR 0033).
  nextcloud) client_es=(apps nextcloud-env) ;;
  *) client_es=() ;;
esac
if [ ${#client_es[@]} -eq 2 ]; then
  echo "==> forcing ESO to sync ${client}'s Secret (Reloader restarts ${client})"
  kubectl -n "${client_es[0]}" annotate externalsecret "${client_es[1]}" force-sync="${now}" --overwrite >/dev/null
fi

# A new client's first pair: k3s-bootstrap starts reading it in its own PR, so nothing to apply yet.
if { [ "${client}" = "argocd" ] || [ "${client}" = "argocd-platform" ]; } && [ -z "${new_client}" ]; then
  k3s_bootstrap_dir="${repo_root}/../k3s-bootstrap"
  [ -x "${k3s_bootstrap_dir}/scripts/roll-out.sh" ] || fail "expected KandlerLi/k3s-bootstrap at ${k3s_bootstrap_dir}, not found"

  echo "==> applying KandlerLi/k3s-bootstrap so Argo CD's own Secret picks up the new plaintext"
  ( cd "${k3s_bootstrap_dir}" && scripts/roll-out.sh apply )
fi

cat <<EOF

Done. This can't be verified automatically -- it's a browser OIDC login
flow. Confirm for real:
  1. Sign out of ${client} if signed in.
  2. "Sign in with Authelia" on ${client} -- must reach a real Authelia
     login/consent screen and land back in ${client} authenticated.
  3. If it fails, the two values are still both in the secret store and
     in the live Kubernetes Secrets -- re-check you pasted the plaintext
     and hash from the SAME generation command, not from two different
     runs (the pair only matches if generated together).
EOF
