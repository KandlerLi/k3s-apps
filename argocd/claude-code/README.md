# claude-code

Image for [ADR 0038](https://github.com/KandlerLi/home-infra-docs/blob/main/docs/adr/0038-claude-code-jobs-and-remote-control-on-k3s.md):
the Claude Code CLI (pinned) and `nextcloudcmd`. Built by
`.github/workflows/build-claude-code.yml`, pushed to `ghcr.io/kandlerli/claude-code`.

## Before merging a CLI bump

New CLI versions can bring new built-in tools, and the managed settings
only deny tools they name. Before merging a `CLAUDE_CODE_VERSION` bump,
start a session with the new version in a test folder with the workloads'
managed settings, and check that it:

1. lists no tools with outward effect beyond the known ones (deny any new one first);
2. refuses to write a file (remote) or to write outside `Inbox/Claude/` (jobs);
3. refuses `ls -la` (Bash), a web fetch, publishing an artifact, a Claude Docs call,
   and requesting another folder;
4. still reads and searches the notes.
