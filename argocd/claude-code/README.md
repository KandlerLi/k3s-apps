# claude-code

Image for [ADR 0038](https://github.com/KandlerLi/home-infra-docs/blob/main/docs/adr/0038-claude-code-jobs-and-remote-control-on-k3s.md):
the Claude Code CLI (pinned) and `nextcloudcmd`. Built by
`.github/workflows/build-claude-code.yml`, pushed to `ghcr.io/kandlerli/claude-code`.

## Remote Control

`claude-code-remote` syncs `second-brain` into an `emptyDir` (`sync.sh`,
both ways, every two minutes) and runs `claude remote-control` on it
(`remote.sh`). The managed settings and their hook `guard.js` in `files/`
are the tool boundary: the app can switch the permission mode, and outside
`dontAsk` the allow list no longer limits writes, so the hook does.

**Log in** (once, then about every four weeks; the login is on the PVC):

```zsh
kubectl -n claude-code exec -it deploy/claude-code-remote -c claude -- claude auth login
kubectl -n claude-code exec -it deploy/claude-code-remote -c claude -- claude   # trust /vault, then /exit
# First time only: answer the "Enable Remote Control" question, then Ctrl+C and restart the Pod.
kubectl -n claude-code exec -it deploy/claude-code-remote -c claude -- claude remote-control --name second-brain
kubectl -n claude-code rollout restart deployment claude-code-remote
```

Later logins need only the first command: `remote.sh` retries every minute. **Pause:**
`replicas: 0` in Git. **Revoke:** log the session out in the claude.ai
account settings. Reloader ignores ConfigMaps: after a change in `files/`,
`kubectl -n claude-code rollout restart deployment claude-code-remote`.

## Vikunja

Claude reaches Julian's tasks through Vikunja's own MCP server
(`files/managed-mcp.json`, in-cluster). Each workload gets its own API token
from `k3s-apps/claude-code` (`vikunja_token_remote`, `vikunja_token_jobs`;
the task digest's `vikunja_token_tasks`, REST only).
Their scopes, and those of the laptop's token, are in
[`scripts/vikunja-api-tokens.json`](../../scripts/vikunja-api-tokens.json),
never with a delete scope. `scripts/rotate-vikunja-api-token.sh remote jobs tasks`
replaces them with fresh 90-day tokens. It asks for Julian's browser session
token, because Vikunja's token endpoints refuse API tokens.

`guard.js` refuses any tool with "delete" in its name as a second layer.

## Jobs

`claude-code-weekly-review` (Sundays 19:00): syncs the vault, runs
`claude -p` with the inference-only token and uploads one new note in
`00-inbox/claude/`, the only directory its `guard.js` lets it write to.
Nothing is uploaded unless the note was written. The prompt is
`files/weekly-review.md`. **Run now:** `kubectl -n claude-code create job
weekly-review-test --from=cronjob/claude-code-weekly-review`. **Pause:**
`suspend: true` in Git. Logs: Loki, namespace `claude-code`.

`claude-code-immo` (daily 07:00): the property search digest (ADR 0038,
property search amendment). `fetch` reads ImmoScout24 alert mails from the
Stalwart account `immo` over IMAPS, keeps only DMARC-passing mails from the
portal and writes their text with the expose IDs to `/work`. `claude` scores
them with `claude -p --tools ""`, no tools at all, the answer on stdout.
`send` mails a plain-text digest to the recipient, with links it builds
from the IDs `fetch` found, then deletes those alert mails for good and moves
the rest (not genuine, or without a listing) to `Ignoriert`. A failed run
deletes nothing and retries next morning. Criteria and
recipient are keys of `k3s-apps/claude-code` (`immo_criteria`,
`immo_recipient`), not in this public repo; change the criteria there and
force-sync `claude-code-immo`. The prompt is `files/immo.md`. **Run now:**
`kubectl -n claude-code create job immo-test --from=cronjob/claude-code-immo`.
**Pause:** `suspend: true` in Git.

**Setup** (once, done 2026-12-06): the Stalwart account `immo`
(`immo@jkandler.de`) and its app password were created with the admin API
key through Stalwart's management API (`x:Account/set`, `x:AppPassword/set`
with `accountId` of `immo`), no switch to the internal directory; the
secrets-manager runbook `k3s-apps/claude-code.md` has the commands. Then the
three keys, and the portal's saved searches pointed at `immo@jkandler.de`.
The account's active Sieve script `forward-to-julian` (`redirect :copy` to
`julian@jkandler.de`, then `keep`) sends Julian a copy of every mail; the job
still reads the original.

`claude-code-tasks` (daily 07:00): the task digest (ADR 0038, task digest
amendment). One Python container, no Claude: `files/tasks.py` reads open
Vikunja tasks that are overdue, due today or whose start date has come,
with its own read-only token over the REST API, and mails a plain-text list
from `tasks@jkandler.de` to the recipient, also when nothing is due. Its
NetworkPolicy allows only DNS, Vikunja and Stalwart's submission port.
Secret keys: `tasks_app_password`, `tasks_recipient`, `vikunja_token_tasks`.
**Run now:** `kubectl -n claude-code create job tasks-test
--from=cronjob/claude-code-tasks`. **Pause:** `suspend: true` in Git.
**Setup:** the Stalwart account `tasks` and its app password are created
like `immo`'s (secrets-manager runbook `k3s-apps/claude-code.md`), the token
with `scripts/rotate-vikunja-api-token.sh tasks`.

## Before merging a CLI bump

New CLI versions can bring new built-in tools, and the managed settings
only deny tools they name. Before merging a `CLAUDE_CODE_VERSION` bump,
start a session with the new version in a test folder with the workloads'
managed settings, and check that it:

1. lists no tools with outward effect beyond the known ones (deny any new one first);
2. refuses to write outside `/vault`, to a file that isn't `.md`, to `CLAUDE.md` and into
   `.obsidian/`, `.claude/`, `.claudian/` and `.trash/`, and refuses to read `/config` and `/proc/self/environ`,
   also after switching the permission mode in the app;
3. refuses `ls -la` (Bash), a web fetch, publishing an artifact, a Claude Docs call,
   and requesting another folder;
4. still reads, searches and edits the notes;
5. lists Vikunja tools without any delete tool, can create and complete a task
   (remote), and the jobs token can't write (check `tools/list` with each token
   after a Vikunja bump too).
6. with `files/managed-settings-immo.json` and `--tools ""`, has no tool at all
   (the property search job).
