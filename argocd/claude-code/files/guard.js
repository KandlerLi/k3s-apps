// PreToolUse hook: the tool and path boundary in every permission mode, since the app can switch modes (ADR 0038).
// argv[2] narrows writes to one directory (the jobs). Unknown tools are refused. Any exit but 0 or 2 would let the call through, so managed-settings.json maps failures to 2.
const fs = require("fs");
const path = require("path");

const FILE_TOOLS = ["Read", "Glob", "Grep", "Edit", "Write"];
// Vikunja's own MCP server; its token decides what is offered. Delete tools are refused here too.
const VIKUNJA = /^mcp__vikunja__/;
const WRITE_DIR = process.argv[2] ?? "/vault";
const OTHER_TOOLS = ["AskUserQuestion", "EnterPlanMode", "ExitPlanMode", "Skill", "ToolSearch"];
const PROTECTED = /(^|\/)(\.[^/]*|CLAUDE\.md|CLAUDE\.local\.md|AGENTS\.md)(\/|$)/i;

function refuse(why) {
  process.stderr.write(`guard: ${why}\n`);
  process.exit(2);
}

// Resolves symlinks, also when the last parts don't exist yet.
function real(p) {
  const abs = path.resolve("/vault", p);
  try {
    return fs.realpathSync(abs);
  } catch (e) {
    if (e.code !== "ENOENT" || abs === "/") throw e;
    return path.join(real(path.dirname(abs)), path.basename(abs));
  }
}

const { tool_name: tool, tool_input: input = {} } = JSON.parse(fs.readFileSync(0, "utf8"));
if (OTHER_TOOLS.includes(tool)) process.exit(0);
if (VIKUNJA.test(tool)) {
  // do_action carries the real action in its arguments.
  const action = tool === "mcp__vikunja__do_action" ? String(input.action ?? "") : tool;
  if (/delete/i.test(action)) refuse(`${action} is not allowed`);
  process.exit(0);
}
if (!FILE_TOOLS.includes(tool)) refuse(`tool ${tool} is not allowed`);

const writes = tool === "Edit" || tool === "Write";
const given = input.file_path ?? input.path;
if (given === undefined && (writes || tool === "Read")) refuse("no path given");
const target = real(given ?? "/vault");
if (target !== "/vault" && !target.startsWith("/vault/")) refuse("only /vault is allowed");
if (PROTECTED.test(target.slice("/vault".length))) refuse("protected path");
if (writes && !target.endsWith(".md")) refuse("only .md files can be written");
if (writes && !target.startsWith(`${WRITE_DIR}/`)) refuse(`only ${WRITE_DIR} can be written`);

// Glob patterns can carry a path of their own.
for (const p of [tool === "Glob" ? input.pattern : undefined, input.glob]) {
  if (p && (/(^|[{,])\s*[~/]/.test(p.replace(/^\/vault(\/|$)/, "")) || p.includes(".."))) refuse("pattern leaves /vault");
}
