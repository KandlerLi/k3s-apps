"""Property search mail steps (ADR 0038, property search amendment): `fetch` before Claude, `send` after it."""
import email
import email.policy
import html.parser
import imaplib
import json
import re
import smtplib
import socket
import ssl
import sys
from email.message import EmailMessage
from email.utils import parseaddr

# In-cluster address, checked against the certificate of the public name.
HOST = "stalwart-smtp.apps.svc.cluster.local"
TLS_NAME = "stalwart.jkandler.de"
USER = "immo"
SENDER = "immo@jkandler.de"
PORTAL = "immobilienscout24.de"
IGNORED_FOLDER = "Ignoriert"
WORK = "/work"
MAX_TEXT = 20000
EXPOSE = re.compile(r"expose(?:/|%2F)(\d{6,12})", re.I)
URL = re.compile(r"(https?://|www\.)\S+", re.I)
BLOCKS = ("br", "p", "div", "tr", "li", "td", "h1", "h2", "h3")


class IMAP(imaplib.IMAP4_SSL):
    def _create_socket(self, timeout):
        sock = socket.create_connection((HOST, self.port), timeout)
        return self.ssl_context.wrap_socket(sock, server_hostname=TLS_NAME)


class SMTP(smtplib.SMTP_SSL):
    def _get_socket(self, host, port, timeout):
        sock = socket.create_connection((HOST, port), timeout)
        return self.context.wrap_socket(sock, server_hostname=TLS_NAME)


class Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hrefs = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        for k, v in attrs:
            if k == "href" and v:
                self.hrefs.append(v)
                self.parts += [f" [Exposé {i}] " for i in EXPOSE.findall(v)]
        if tag in BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if tag in BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def password():
    with open("/etc/immo/app_password") as f:
        return f.read().strip()


def login():
    imap = IMAP(TLS_NAME, 993, ssl_context=ssl.create_default_context())
    imap.login(USER, password())
    return imap


def genuine(msg):
    """From the portal and DMARC pass in the topmost Authentication-Results, the one Stalwart added."""
    domain = parseaddr(str(msg.get("From", "")))[1].rpartition("@")[2].lower()
    if domain != PORTAL and not domain.endswith("." + PORTAL):
        return False
    results = msg.get_all("Authentication-Results") or []
    return bool(results) and re.search(r"\bdmarc=pass\b", str(results[0]), re.I) is not None


def body_text(msg):
    part = msg.get_body(preferencelist=("html", "plain"))
    if part is None:
        return "", []
    content = part.get_content()
    if part.get_content_type() == "text/html":
        parser = Text()
        parser.feed(content)
        text, links = "".join(parser.parts), parser.hrefs
    else:
        text, links = content, []
    text = re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", URL.sub("", text))).strip()
    return text[:MAX_TEXT], links + [content]


def fetch():
    imap = login()
    imap.select("INBOX", readonly=True)
    _, data = imap.uid("SEARCH", None, "ALL")
    state = {"done": [], "ignored": [], "ids": []}
    blocks = []
    for uid in data[0].split():
        _, parts = imap.uid("FETCH", uid, "(BODY.PEEK[])")
        msg = email.message_from_bytes(parts[0][1], policy=email.policy.default)
        if not genuine(msg):
            state["ignored"].append(uid.decode())
            continue
        text, sources = body_text(msg)
        ids = sorted({m for s in sources for m in EXPOSE.findall(s)})
        # "done" mails get deleted, so one without a listing (e.g. about the portal account) is kept.
        if not ids:
            state["ignored"].append(uid.decode())
            continue
        state["done"].append(uid.decode())
        state["ids"] += [i for i in ids if i not in state["ids"]]
        blocks.append(f"### Mail {uid.decode()}\nExposé-IDs: {', '.join(ids)}\n\n{text}\n")
    imap.logout()
    with open(f"{WORK}/listings.txt", "w") as f:
        f.write("\n".join(blocks))
    with open(f"{WORK}/state.json", "w") as f:
        json.dump(state, f)
    print(f"fetch: {len(state['done'])} alert mails, {len(state['ids'])} listings, {len(state['ignored'])} ignored")


def clean(s, limit):
    return URL.sub("", s).replace("\n", " ").strip()[:limit]


def digest(state):
    known = set(state["ids"])
    rows = {}
    with open(f"{WORK}/scores.txt") as f:
        for line in f:
            cols = [c.strip() for c in line.split("|")]
            if len(cols) != 4 or cols[0] not in known or not cols[1].isdigit():
                continue
            rows[cols[0]] = (min(int(cols[1]), 10), clean(cols[2], 160), clean(cols[3], 300))
    missing = [i for i in state["ids"] if i not in rows]
    groups = [("Passend", 7, 10), ("Vielleicht", 4, 6), ("Aussortiert", 0, 3)]
    out, counts = [], {}
    for title, low, high in groups:
        hits = sorted(((s, i, k, r) for i, (s, k, r) in rows.items() if low <= s <= high), reverse=True)
        counts[title.lower()] = len(hits)
        out.append(f"== {title} ({len(hits)}) ==\n")
        for score, i, info, reason in hits:
            out.append(f"[{score}/10] {info}\n{reason}\nhttps://www.{PORTAL}/expose/{i}\n")
    if missing:
        out.append("== Nicht bewertet ==\n" + "\n".join(f"https://www.{PORTAL}/expose/{i}" for i in missing) + "\n")
    counts["nicht bewertet"] = len(missing)
    return counts, "\n".join(out)


def send():
    with open(f"{WORK}/state.json") as f:
        state = json.load(f)
    with open("/etc/immo/recipient") as f:
        recipient = f.read().strip()
    msg = EmailMessage()
    msg["From"] = SENDER
    msg["To"] = recipient
    if state["ids"]:
        counts, text = digest(state)
        msg["Subject"] = f"Hausangebote: {counts['passend']} passend, {len(state['ids'])} neu"
    else:
        counts = {}
        msg["Subject"] = "Hausangebote: heute nichts Neues"
        text = "Seit gestern sind keine neuen Angebote gekommen.\n"
    msg.set_content(text)
    with SMTP(TLS_NAME, 465, context=ssl.create_default_context()) as smtp:
        smtp.login(USER, password())
        smtp.send_message(msg)
    imap = login()
    imap.select("INBOX")
    if state["done"]:
        uids = ",".join(state["done"])
        imap.uid("STORE", uids, "+FLAGS.SILENT", r"(\Deleted)")
        imap.uid("EXPUNGE", uids)
    if state["ignored"]:
        imap.create(IGNORED_FOLDER)
        imap.uid("MOVE", ",".join(state["ignored"]), IGNORED_FOLDER)
    imap.logout()
    scored = ", ".join(f"{n} {k}" for k, n in counts.items()) or "no listings"
    print(f"send: digest sent ({scored}), {len(state['done'])} mails deleted, {len(state['ignored'])} ignored")


if __name__ == "__main__":
    {"fetch": fetch, "send": send}[sys.argv[1]]()
