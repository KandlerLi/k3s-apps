"""Daily task digest (ADR 0038, task digest amendment): today's Vikunja tasks by mail, no Claude."""
import json
import smtplib
import socket
import ssl
import urllib.parse
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from zoneinfo import ZoneInfo

VIKUNJA = "http://vikunja-svc.apps.svc.cluster.local/api/v1"
PUBLIC = "https://tasks.jkandler.de"
# In-cluster address, checked against the certificate of the public name.
HOST = "stalwart-smtp.apps.svc.cluster.local"
TLS_NAME = "stalwart.jkandler.de"
USER = "tasks"
SENDER = "tasks@jkandler.de"
TZ = ZoneInfo("Europe/Berlin")
FILTER = "done = false && (due_date < now/d+1d || start_date < now/d+1d)"


class SMTP(smtplib.SMTP_SSL):
    def _get_socket(self, host, port, timeout):
        sock = socket.create_connection((HOST, port), timeout)
        return self.context.wrap_socket(sock, server_hostname=TLS_NAME)


def secret(name):
    with open(f"/etc/tasks/{name}") as f:
        return f.read().strip()


def get(path, token, **params):
    url = f"{VIKUNJA}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp), int(resp.headers.get("x-pagination-total-pages") or 1)


def tasks(token):
    out, page, pages = [], 1, 1
    while page <= pages:
        items, pages = get("tasks", token, filter=FILTER, filter_timezone="Europe/Berlin", per_page=50, page=page)
        out += items
        page += 1
    return out


def when(value):
    """Vikunja writes "no date" as year 1."""
    return None if value.startswith("0001-") else datetime.fromisoformat(value).astimezone(TZ)


def line(task, projects):
    due = when(task["due_date"])
    bits = [projects.get(task["project_id"], "?")]
    if due:
        bits.append("fällig " + due.strftime("%d.%m. %H:%M"))
    labels = [label["title"] for label in task.get("labels") or []]
    if labels:
        bits.append(", ".join(labels))
    return f"{task['identifier']}  {task['title']}\n  {' · '.join(bits)}\n  {PUBLIC}/tasks/{task['id']}\n"


def digest(found, projects, today):
    groups = {"Überfällig": [], "Heute fällig": [], "Begonnen": []}
    for task in found:
        due = when(task["due_date"])
        if due and due.date() < today:
            groups["Überfällig"].append((due, task))
        elif due and due.date() == today:
            groups["Heute fällig"].append((due, task))
        else:
            groups["Begonnen"].append((when(task["start_date"]) or datetime.min.replace(tzinfo=TZ), task))
    out = []
    for title, items in groups.items():
        if items:
            out.append(f"== {title} ({len(items)}) ==\n")
            out += [line(task, projects) for _, task in sorted(items, key=lambda i: i[0])]
    return groups, "\n".join(out)


def main():
    token = secret("vikunja_token")
    found = tasks(token)
    projects = {p["id"]: p["title"] for p in get("projects", token, per_page=50)[0]}
    today = datetime.now(TZ).date()
    msg = EmailMessage()
    msg["From"] = SENDER
    msg["To"] = secret("recipient")
    if found:
        groups, text = digest(found, projects, today)
        due = len(groups["Überfällig"]) + len(groups["Heute fällig"])
        msg["Subject"] = f"Aufgaben {today:%d.%m.}: {due} fällig, {len(found)} insgesamt"
    else:
        groups, text = {}, "Heute steht nichts an.\n"
        msg["Subject"] = f"Aufgaben {today:%d.%m.}: nichts fällig"
    msg.set_content(text)
    with SMTP(TLS_NAME, 465, context=ssl.create_default_context()) as smtp:
        smtp.login(USER, secret("app_password"))
        smtp.send_message(msg)
    print("tasks: digest sent (" + (", ".join(f"{len(v)} {k}" for k, v in groups.items()) or "no tasks") + ")")


if __name__ == "__main__":
    main()
