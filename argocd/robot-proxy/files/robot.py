"""mitmproxy addon between the robot vacuum and its cloud, ADR 0043: relays the push channel, adds the control page's commands."""

import asyncio
import base64
import collections
import contextlib
import datetime
import glob
import gzip
import hashlib
import io
import ipaddress
import json
import math
import os
import re
import secrets
import socket
import tarfile
import time
import urllib.request
import uuid
import zlib
import zoneinfo
from urllib.parse import parse_qs, urlsplit

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7

STATE = "/data/state.json"
PUSH_PORT = 8445
PAGE_PORT = 8080
# What the robot uploads here is relayed and kept for a look at it: in /tmp, so it is gone with the Pod, and never in the log.
UPLOAD_PORTS, UPLOADS, UPLOADS_MAX = (8446, 8447), "/tmp/uploads", 24 << 20
# The address the robot already reaches this proxy by; it refuses private ones.
PUSH_ADDRESS = "203.0.113.10:443"
PING, PONG, COMMAND, ACK = 0, 1, 3, 4
PRODUCT = 60008
# The app asks for the map every second or two while it is open.
MAP_POLL = "21011"
MOVING, DOCKED = ("sweep", "reAppointClean", "backcharge"), ("charge", "fullcharge")
# The trail skips shorter moves, in millimeters, and ends at this many points.
TRAIL_STEP, TRAIL_MAX = 50, 20000
# The shortest side of a zone, in millimeters.
ZONE_MIN = 300
# The control page's commands without a choice: infoType and data.
COMMANDS = {
    "pause": ("21017", {"cmd": "pause"}),
    "continue": ("21017", {"cmd": "continue"}),
    "dock": ("21012", {"cmd": "start"}),
    "find": ("21020", {"ctrlCode": 3010}),
    "restart": ("21024", {"cmd": "reboot", "value": 1000}),
}
START, ROOMS, POWER, SETTING, BATCH = "21005", "26100", "21022", "21024", "30000"
STATUS, MAP = "20001", "20002"
# What the app sends when it opens: the robot answers with its status and reports its map.
REFRESH = {"mainCmds": ["21014"], "cmds": [{"data": {}, "infoType": i} for i in ("21014", STATUS, "21008")]}
# The robot then reports for about a minute by itself; asking again before that keeps the page live.
REFRESH_SECONDS = 45
PARTS, RESET, ZONES, MESSAGE, TOTALS = "21015", "21016", "21003", "20003", "21009"
PARTS_SECONDS = 600
# The robot's own timers and its quiet hours, one list.
TIMERS, SAVE_TIMERS = "21002", "21001"
# A saved map or voice package, which the robot downloads from us under the cloud's name.
CHANGE_MAP, FILE_PATH, MAPS_KEPT, FILE_SECONDS = "21025", "/robot-file/", 6, 300
BACKUP_PATH = "/clean/record/uploadMapFile"
# How long after its download a map counts as loaded at the earliest: until then the robot may still report the old one.
LOADING_SECONDS = 30
# Voice packages that the vendor app once installed: how many are remembered.
VOICE, VOICES_KEPT = "21027", 20
# Our own voice: the vendor's German package with some announcements replaced, under its own name, so that the original stays on the robot.
# The robot never fetched a voice over HTTPS here (error 8). Plain connections to this port already reach the push listener.
PLAIN_ORIGIN = "http://q.smart.360.cn:443"
OWN_VOICE, OWN_BASE = "kehoo", "devoiceen"
OWN_SOUNDS = "https://raw.githubusercontent.com/KandlerLi/k3s-apps/main/argocd/robot-proxy/files/cat.tar.gz"
OWN_SHA256 = "a74e77b19dc81e3b556f70bb714c045708252a685ad9f93f0e46f339958c2b20"
# More such voices can be uploaded on the page. They stay on the volume: a person's voice doesn't belong in a public repository.
OWN_KEPT, UPLOAD_MAX = 5, 8 << 20
# No package is near this size; and how long a download may take, because the vendor's server can be slow.
PACKAGE_MAX, DOWNLOAD_SECONDS = 20 << 20, 300
# Remote control: the robot names a UDP port, and only this address may get packets (ADR 0043).
REMOTE, ROBOT = "21026", "192.168.178.24"
# Meters per second forward and back, and turning in radians per second.
SPEEDS = 0.2, 0.15, 1.0
# Seconds between packets, without a word from the page until it stops, and without driving until it leaves the mode.
DRIVE_STEP, DRIVE_TIMEOUT, DRIVE_IDLE = 0.2, 1.5, 60
# The stop test: millimeters it must drive in one second, and may drive at most in that and the seconds without packets
# (500 if it never stops).
BRAKE_MOVED, BRAKE_MAX, BRAKE_SECONDS = 30, 250, 4
# Bytes: the robot answered packets up to this length and ignored those from 134 on (measured).
PACKET_MAX = 108
# What the robot calls the mode, and seconds a test waits for one of its reports; they come every two or three.
REMOTE_MODE, REPORT_SECONDS = "rfctrl", 10
PART_NAMES = ("filter", "mainBrush", "sideBrush", "sensors")
# The page's names for the robot's switches: the name in its status and the command. 21024 can also delete the map.
SWITCHES = {"led": ("led", "setledswitch"), "boost": ("autoBoost", "setAutoBoost"), "soft": ("soft", "setSoftAlongWall")}
# Saving no-go zones replaces all of them, so the list on hand must be this fresh, in seconds.
MAP_FRESH = 120
ZONES_MAX, KEPT = 10, 50
HOME = zoneinfo.ZoneInfo("Europe/Berlin")
# How many minutes late a schedule may still start.
LATE = 5
CLOCK = r"([01]\d|2[0-3]):[0-5]\d"
# How long the robot may take to ask for the rooms of a cleaning that we started.
ROOMS_SECONDS = 60
# Only reports the state that the app shows, up to half a minute late.
APP_STATE = "21006"
# The cloud's sequence numbers: 2^21 per millisecond since this many milliseconds before 1970 (measured, ADR 0043).
SEQUENCE_OFFSET = 1360272991728
MAX_FRAME = 1 << 20
# Public, because iOS may load an app icon without the session, and this page is behind a login.
ICON = "https://raw.githubusercontent.com/KandlerLi/k3s-apps/main/argocd/robot-proxy/files/icon.png"
MANIFEST = {
    "name": "Kehoo", "short_name": "Kehoo", "start_url": "/", "display": "standalone", "background_color": "#5f4b8b", "theme_color": "#5f4b8b",
    "icons": [{"src": ICON, "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
}
CSP = f"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline' 'self'; connect-src 'self'; manifest-src 'self'; img-src data: {ICON}; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def say(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def download(url, limit=PACKAGE_MAX):
    end, content = time.time() + DOWNLOAD_SECONDS, b""
    with urllib.request.urlopen(url, timeout=30) as answer:
        while chunk := answer.read(1 << 16):
            content += chunk
            if len(content) > limit or time.time() > end:
                raise ValueError("too large or too slow")
    return content


def sounds_in(package):
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as tar:
        return {member.name.removeprefix("./"): tar.extractfile(member).read() for member in tar if member.isfile()}


def uploaded(content):
    """Checks a voice that someone uploads: a .tar.gz with nothing but Q###.mp3 files."""
    try:
        # Small files can unpack to huge ones, so this looks before anything is read.
        unpacking = zlib.decompressobj(31)
        data = unpacking.decompress(content, PACKAGE_MAX)
        if not unpacking.eof or unpacking.unused_data:
            raise ValueError
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tar:
            files = [member for member in tar if not member.isdir()]
            if not files or sum(member.size for member in files) > PACKAGE_MAX:
                raise ValueError
            for member in files:
                if member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE) or not re.fullmatch(r"(\./)?Q\d{3}\.mp3", member.name):
                    raise ValueError
                if not re.match(rb"ID3|\xff[\xe0-\xff]", tar.extractfile(member).read(3)):
                    raise ValueError
    except (ValueError, zlib.error, tarfile.TarError, EOFError):
        raise ValueError("this file is not a voice") from None


def replaced(package, sounds):
    """The voice package with the content of some files replaced; everything else stays as it is."""
    out, left = io.BytesIO(), dict(sounds)
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as old, gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as packed, tarfile.open(fileobj=packed, mode="w", format=tarfile.USTAR_FORMAT) as new:
        for member in old:
            content = old.extractfile(member).read() if member.isfile() else b""
            content = left.pop(member.name.removeprefix("./"), content)
            member.size = len(content)
            new.addfile(member, io.BytesIO(content))
    if left:
        raise ValueError(f"not in the package: {', '.join(left)}")
    return out.getvalue()


def push_key(body):
    """The command key from a registration answer, or None."""
    try:
        return json.loads(body)["data"]["pushKey"] or None
    except (ValueError, KeyError, TypeError):
        return None


def push_servers(body):
    """The push servers on port 443, the only port let out, or [] if the answer has none or holds anything but addresses."""
    servers = []
    for entry in re.split(r"[\s,;|]+", body.strip()):
        host, _, port = entry.partition(":")
        try:
            if not ipaddress.ip_address(host).is_global or not (port or "0").isdigit():
                return []
        except ValueError:
            return []
        if port == "443":
            servers.append(host)
    return servers


def outline(body):
    """An unexpected lookup answer without its addresses, to see why it didn't fit."""
    text = re.sub(r"\d+\.\d+\.\d+\.\d+", "IP", body[:300])
    return json.dumps(re.sub(r"\w{6,}", lambda m: f"<{len(m[0])}>", text))


def frames(buffer):
    """Takes all complete frames off the buffer: (type, header, body). Raises ValueError on anything else."""
    done = []
    while len(buffer) >= 4:
        if buffer[:2] != b"\x00\x05":
            raise ValueError("unknown framing")
        kind, header, body, end = int.from_bytes(buffer[2:4]), b"", b"", 4
        if kind not in (PING, PONG):
            if len(buffer) < 6:
                break
            end = 6 + int.from_bytes(buffer[4:6])
            header = bytes(buffer[6:end])
            if kind == COMMAND:
                if len(buffer) < end + 4:
                    break
                start = end + 4
                end = start + int.from_bytes(buffer[end:start])
                body = bytes(buffer[start:end])
        if end > MAX_FRAME:
            raise ValueError("frame too long")
        if len(buffer) < end:
            break
        del buffer[:end]
        done.append((kind, header, body))
    return done


def decrypt(key, text):
    raw = key[:16].encode()
    plain = Cipher(algorithms.AES(raw), modes.CBC(raw)).decryptor().update(base64.b64decode(text))
    unpad = PKCS7(128).unpadder()
    return json.loads(unpad.update(plain) + unpad.finalize())


def encrypt(key, value):
    raw = key[:16].encode()
    pad = PKCS7(128).padder()
    plain = pad.update(json.dumps(value, separators=(",", ":")).encode()) + pad.finalize()
    return base64.b64encode(Cipher(algorithms.AES(raw), modes.CBC(raw)).encryptor().update(plain)).decode()


def command_frame(key, sequence, ack, value):
    payload = json.dumps({"data": encrypt(key, value), "devType": 3, "encrypt": 1}, separators=(",", ":")).encode()
    body = sequence.to_bytes(8) + PRODUCT.to_bytes(4) + len(payload).to_bytes(4) + payload
    return frame(COMMAND, ack) + len(body).to_bytes(4) + body


def sequence_at(seconds):
    return (int(seconds * 1000) + SEQUENCE_OFFSET) << 21


def inner(message):
    """A message's data, which comes as an object or as JSON text; {} if there is none."""
    data = message.get("data") if isinstance(message, dict) else None
    if isinstance(data, str) and data[:1] == "{":
        try:
            data = json.loads(data)
        except ValueError:
            pass
    return data if isinstance(data, dict) else {}


def unspaced(text):
    """Base64 whose plus signs the form decoding may have turned into spaces."""
    return text.replace(" ", "+") if isinstance(text, str) else text


def room_name(text):
    """Names are base64."""
    try:
        return base64.b64decode(unspaced(text), validate=True).decode().strip()
    except (TypeError, ValueError):
        return ""


def points(value):
    return [p[:2] for p in value or [] if isinstance(p, list) and len(p) >= 2 and all(type(n) in (int, float) for n in p[:2])]


def form_fields(body, boundary):
    """The fields of a multipart form. mitmproxy's own parser drops the line breaks out of a binary file."""
    fields = {}
    for part in (b"\r\n" + body).split(b"\r\n--" + boundary)[1:]:
        head, _, value = part.partition(b"\r\n\r\n")
        if name := re.search(rb'name="([^"]*)"', head):
            fields[name[1].decode("latin-1")] = value
    return fields


def read_backup(body, boundary):
    """The robot's own copy of its map, as it uploads it. Binary; of its insides only the rooms are known. ValueError if it is something else."""
    fields = form_fields(body, boundary)
    content, md5, clean_id = (fields.get(k, b"") for k in ("backupMap", "backupMapMd5", "cleanId"))
    if not 0 < len(content) <= 1 << 20 or hashlib.md5(content, usedforsecurity=False).hexdigest() != md5.decode("latin-1").lower() or not re.fullmatch(rb"[\w-]{8,64}", clean_id):
        raise ValueError("not a map")
    try:
        text = zlib.decompressobj(31).decompress(content, 16 << 20).decode("latin-1")
        rooms, _ = json.JSONDecoder().raw_decode(text, text.index('{"activeIds"'))
        return {"mapId": rooms["mapId"], "cleanId": clean_id.decode(), "md5": md5.decode().lower(), "file": base64.b64encode(content).decode(), "rooms": outlines(rooms)}
    except (zlib.error, KeyError, TypeError, AttributeError) as e:
        raise ValueError(type(e).__name__) from None


def outlines(smart):
    """Rooms as [id, corners], to compare two maps."""
    return [[room.get("id"), points(room.get("vertexs"))] for room in (smart or {}).get("value") or [] if isinstance(room, dict)]


def doubled_area(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))


def split_ring(ring, line):
    """Cuts a room along a line that enters and leaves it once. Returns both parts."""
    (x1, y1), (x2, y2) = line[:2], line[2:]
    side = lambda p: (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1)  # noqa: E731
    parts, now, cuts = ([], []), 0, 0
    for a, b in zip(ring, ring[1:] + ring[:1]):
        parts[now].append(a)
        if (side(a) > 0) == (side(b) > 0):
            continue
        share = side(a) / (side(a) - side(b))
        cut = [round(a[0] + share * (b[0] - a[0])), round(a[1] + share * (b[1] - a[1]))]
        along = ((cut[0] - x1) * (x2 - x1) + (cut[1] - y1) * (y2 - y1)) / ((x2 - x1) ** 2 + (y2 - y1) ** 2)
        if 0 <= along <= 1:
            parts[now].append(cut)
            now, cuts = 1 - now, cuts + 1
            parts[now].append(cut)
    if cuts != 2 or any(abs(doubled_area(part)) < 2 * ZONE_MIN**2 for part in parts):
        raise ValueError("the line must cross the room from one side to the other")
    return parts


def merge_rings(first, second):
    """One outline around two rooms that share a border."""
    pieces = set()
    for ring, other in ((first, second), (second, first)):
        ring = ring if doubled_area(ring) > 0 else ring[::-1]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            # Cut where a corner of the other room touches, so that shared pieces are equal.
            on = [p for p in other if (b[0] - a[0]) * (p[1] - a[1]) == (b[1] - a[1]) * (p[0] - a[0])
                  and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])]
            stops = sorted({tuple(p) for p in (a, b, *on)}, key=lambda p: math.dist(a, p))
            for start, end in zip(stops, stops[1:]):
                # Both outlines run the same way around, so a shared piece shows up once in each direction.
                if (end, start) in pieces:
                    pieces.remove((end, start))
                else:
                    pieces.add((start, end))
    edges = dict(pieces)
    if not edges or len(edges) != len(pieces):
        raise ValueError("these two rooms can't be joined")
    start = min(edges)
    ring, at = [], start
    while at in edges:
        ring.append(list(at))
        at = edges.pop(at)
    if at != start or edges or abs(doubled_area(ring)) != abs(doubled_area(first)) + abs(doubled_area(second)):
        raise ValueError("these two rooms don't share a border")
    return ring


def frame(kind, header):
    return b"\0\5" + kind.to_bytes(2) + len(header).to_bytes(2) + header


def shape(value, name=""):
    """What a command looks like without what it says: codes and small numbers stay, everything else becomes its size."""
    if isinstance(value, dict):
        return {k: shape(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [shape(v, name) for v in value[:3]] + ([f"+{len(value) - 3}"] if len(value) > 3 else [])
    if isinstance(value, str):
        if value[:1] in ("{", "["):
            try:
                # Stays text, so that the log shows the difference to an object.
                return json.dumps(shape(json.loads(value), name))
            except ValueError:
                pass
        code = re.search("type|cmd|ctrl|mode|code|action|status", name, re.I) and re.fullmatch(r"\w{1,16}", value)
        return value if code else f"<{len(value)} chars>"
    if isinstance(value, (bool, type(None))) or abs(value) < 100000:
        return value
    return "<number>"


class NoReport(Exception):
    pass


class Remote:
    """Sends to the robot's own UDP channel for driving. Its replies come from another port, so they end at the
    homeserver's NAT; where it is shows in its usual reports."""

    def __init__(self, port, address=ROBOT):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.setblocking(False)
        self.socket.connect((address, port))
        self.speed, self.order, self.packets = (0.0, 0.0), 0, 0
        self.opened = self.told = self.driven = time.time()

    def packet(self, data):
        self.packets += 1
        try:
            self.socket.send(json.dumps({"infoType": 21020, "data": data, "packId": self.packets}, separators=(",", ":")).encode())
        except OSError:
            # The next one may get through. The port is closed until the robot is in the mode.
            pass

    def step(self):
        """One packet with the speed."""
        if time.time() - self.told > DRIVE_TIMEOUT:
            self.speed = (0.0, 0.0)
        self.packet({"ctrlCode": 3013, "ctrlParams": {"speedV": self.speed[0], "speedW": self.speed[1]}})

    def leave(self):
        """Without this the robot stays in the mode and ignores other commands."""
        if self.socket.fileno() == -1:
            return
        self.packet({"ctrlCode": 3013, "ctrlParams": {"speedV": 0.0, "speedW": 0.0}})
        for _ in range(3):
            self.packet({"ctrlCode": 4000})
        self.socket.close()


class Robot:
    def __init__(self, state=STATE):
        self.path, self.key, self.servers, self.sn = state, None, [], None
        # The last sequence number seen or used.
        self.sequence = 0
        # What the robot is doing, since when we know, and whether it said so itself.
        self.mode, self.reported, self.own_report = None, None, False
        # Message types whose shape is logged already.
        self.seen = set()
        # The infoType of our last command until the robot replies to it, and the code if it refused.
        self.asked, self.refused = None, None
        # The open push channel, and our own command while it waits to leave.
        self.push, self.outgoing = None, None
        # Our unacknowledged commands: when each was sent, or None for a refresh, which isn't logged.
        self.acks = {}
        # The robot's last status and map. Memory only, unless the page saves it: the map is the floor plan of a home.
        self.status, self.map, self.map_version, self.refreshed = {}, None, 0, 0
        # The map's grid of walls, which changes during a cleaning.
        self.walls, self.walls_version = None, 0
        # The trail of the last cleaning, a number for the page to tell it from the one before, and
        # the robot's own ID and seconds of it.
        self.run, self.trail, self.cleaning, self.on_the_way = None, [], (None, 0), False
        # Our last room cleaning, for when the robot asks for its rooms: cleaning ID, rooms, when.
        self.rooms = None
        # When the map was last reported, and the worn parts asked for. What the page shows besides map and status.
        self.map_seen, self.parts_asked, self.parts, self.details_version = 0, 0, None, 1
        self.asked_parts, self.clock = set(), None
        # What the map's rooms or no-go zones were before our last change: infoType, map, list. And the robot's timers, when.
        self.before, self.timers = None, (None, 0)
        # The robot's own map backups (the oldest first), and the file on offer to it: path, content, when.
        self.maps, self.offer = [], None
        # A map that it is told to load, until its no-go zones are back: the backup lacks them.
        self.loading = None
        try:
            with open(self.maps_path()) as f:
                self.maps = json.load(f)
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as e:
            say(f"saved maps unreadable: {type(e).__name__}")
        # Remote control: what it was opened for, the secret of the page that drives, when, the channel and its task. And the last result.
        self.driving, self.drive_result = None, None
        # The voice package that the robot speaks, as far as it said so.
        self.voice, self.voice_error = None, None
        # The package it is downloading, and how much of it, in percent.
        self.voice_loading = None
        # Our own voices: the task that builds one, which one, and the one that failed last.
        self.building, self.building_id, self.build_failed = None, None, None
        # Kept on the volume: which remote control tests passed, voice packages, names for rooms, hidden rooms, schedules, past cleanings, the robot's messages.
        self.names, self.hidden, self.schedules, self.history, self.messages, self.voices, self.own, self.checks = {}, [], [], [], [], [], [], {}
        try:
            with open(state) as f:
                saved = json.load(f)
            self.key, self.servers, self.sn = saved["key"], saved["servers"], saved.get("sn")
            for name in ("names", "hidden", "loading", "schedules", "history", "messages", "voices", "own", "voice", "checks"):
                setattr(self, name, saved.get(name) or getattr(self, name))
            say(f"state loaded: key {'present' if self.key else 'missing'}, push servers: {len(self.servers)}")
        except FileNotFoundError:
            say("state: none yet")
        except (OSError, ValueError, KeyError) as e:
            say(f"state unreadable: {type(e).__name__}")
        self.recorded_backups()

    def save(self):
        try:
            self.write(self.path, {k: getattr(self, k) for k in ("key", "servers", "sn", "names", "hidden", "loading", "schedules", "history", "messages", "voices", "own", "voice", "checks")})
        except OSError as e:
            say(f"state not saved: {type(e).__name__}")

    def write(self, path, value):
        fd = os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(value, f)
        os.replace(path + ".new", path)

    def maps_path(self):
        return os.path.join(os.path.dirname(self.path), "maps.json")

    def recorded_backups(self):
        """Backups among the recorded uploads, from before this kept them."""
        for head in sorted(glob.glob(f"{UPLOADS}/*.json")):
            with contextlib.suppress(OSError, ValueError, KeyError), open(head) as f, open(head[:-5] + ".sent", "rb") as sent:
                upload = json.load(f)
                if upload["path"].startswith(BACKUP_PATH):
                    self.keep_backup({k.lower(): v for k, v in upload["request"]}["content-type"], sent.read())

    def keep_backup(self, kind, body):
        """Keeps the map that the robot uploads, so that it can be loaded again."""
        try:
            boundary = re.search(r'boundary="?([^";]+)', kind)
            new = read_backup(body, boundary[1].encode() if boundary else b"")
            if any(m["md5"] == new["md5"] for m in self.maps):
                return
            maps = [*self.maps, {"id": secrets.token_hex(8), "at": int(time.time()), "zones": None, **new}]
            if len(maps) > MAPS_KEPT:
                # From the map with the most backups, so that another floor's only one stays.
                counts = collections.Counter(m["mapId"] for m in maps)
                maps.remove(next(m for m in maps if counts[m["mapId"]] == max(counts.values())))
            self.write_maps(maps)
            self.note_zones()
            say(f"map backup: kept, {len(new['rooms'])} rooms")
        except ValueError as e:
            say(f"map backup: not kept, {e}")

    def note_zones(self):
        """The backups lack the no-go zones, so the robot's reports of the same map add them."""
        if self.loading or not self.map:
            return
        rooms, zones = outlines(self.map["smartArea"]), self.own_zones()
        # Known zones never give way to none: the robot may just have lost them.
        stale = [m for m in self.maps if m["mapId"] == self.map.get("mapId") and m["rooms"] == rooms and m["zones"] != zones and (zones or m["zones"] is None)]
        if stale:
            with contextlib.suppress(ValueError):
                self.write_maps([{**m, "zones": zones} if m in stale else m for m in self.maps])

    def follow_loading(self):
        """Whether the robot has the map that it was told to load, which its rooms tell, and then its no-go zones again."""
        if not self.loading:
            return
        now, since = time.time(), self.loading["fetched"] or self.loading["at"]
        if self.loading["fetched"] and now - since > LOADING_SECONDS and outlines(self.map["smartArea"]) == self.loading["rooms"]:
            if not self.loading["ready"]:
                say("map: loaded")
                self.loading["ready"] = True
                self.save()
            if len(self.own_zones()) >= len(self.loading["zones"]):
                say("map: no-go zones complete")
                self.loading = None
                self.save()
        elif now - since > FILE_SECONDS and not self.loading["ready"]:
            self.stop_loading("the robot kept another one")

    def stop_loading(self, why):
        say(f"map: not loaded, {why}")
        self.loading = None
        self.save()

    def write_maps(self, maps):
        try:
            self.write(self.maps_path(), maps)
        except OSError as e:
            say(f"maps not saved: {type(e).__name__}")
            raise ValueError("the map could not be saved") from None
        self.maps, self.details_version = maps, self.details_version + 1

    def saved_map(self, choice):
        found = next((m for m in self.maps if m["id"] == choice.get("id")), None)
        if not found:
            raise ValueError("unknown map")
        return found

    def new_map(self, name, choice):
        """Lets the robot load one of its backups or forget its map, but never lose one that has no backup."""
        if self.mode not in DOCKED:
            raise ValueError("only while the robot is on its dock")
        if self.loading:
            raise ValueError("the robot is still loading a map")
        chosen = self.saved_map(choice) if name == "usemap" else None
        if not self.map or time.time() - self.map_seen > MAP_FRESH:
            raise ValueError("no fresh map, try again in a minute")
        if all(m["mapId"] != self.map.get("mapId") for m in self.maps):
            raise ValueError("the robot has not backed up its current map yet")
        if name == "rebuild":
            return SETTING, {"cmd": "cancleMap", "value": 0}
        url = self.offer_file(base64.b64decode(chosen["file"]), PLAIN_ORIGIN)
        return CHANGE_MAP, {"cmd": "changeMap", "cleanId": chosen["cleanId"], "downUrl": url, "md5": chosen["md5"]}

    def old_zones(self):
        """Puts the no-go zones of a loaded map back."""
        if not self.loading or not self.loading["ready"] or time.time() - self.map_seen > MAP_FRESH:
            raise ValueError("the robot is still loading a map" if self.loading else "nothing to undo")
        return self.all_forbidden(self.loading["zones"])

    def offer_file(self, content, origin):
        self.offer = FILE_PATH + secrets.token_urlsafe(24), content, time.time()
        return origin + self.offer[0]

    def learn_voice(self, data):
        """The vendor app installs a voice package: remembers it, without the file. That is only to be had on port 80."""
        md5, size, url = str(data.get("md5sum")).lower(), data.get("size"), str(data.get("downUrl"))
        if not re.fullmatch("[0-9a-f]{32}", md5) or urlsplit(url).scheme not in ("http", "https") or type(size) is not int or size <= 0:
            say("voice package: not understood")
            return
        # The app sends its own language as lang, not the voice's. An update replaces the older one.
        entry = {"md5": md5, "size": size, "url": url, "id": str(data.get("id")), "lang": str(data.get("lang")), "at": int(time.time())}
        self.voices = [*(v for v in self.voices if v["id"] != entry["id"]), entry][-VOICES_KEPT:]
        say(f"voice package: {len(self.voices)} known")
        self.keep()

    def known_voice(self, choice):
        found = next((v for v in self.voices if v["md5"] == choice.get("md5")), None)
        if not found:
            raise ValueError("unknown voice package")
        return found

    def own_base(self):
        return next((v for v in self.voices if v["id"] == OWN_BASE), None)

    def own_voices(self):
        return [{"id": OWN_VOICE, "title": "Baozi", "sha256": OWN_SHA256}, *self.own]

    def own_voice(self, choice):
        found = next((v for v in self.own_voices() if v["id"] == choice.get("id")), None)
        if not found:
            raise ValueError("unknown voice package")
        return found

    def own_path(self, base, voice):
        return os.path.join(os.path.dirname(self.path), f"voice-{base['md5'][:8]}-{voice['sha256'][:8]}.tar.gz")

    def upload_path(self, voice):
        return os.path.join(os.path.dirname(self.path), f"own-{voice['id']}.tar.gz")

    def own_state(self):
        base = self.own_base()
        if not base:
            return []
        state = lambda v: "preparing" if v["id"] == self.building_id else "failed" if v["id"] == self.build_failed else "ready" if os.path.exists(self.own_path(base, v)) else "new"  # noqa: E731
        return [{"id": v["id"], "title": v["title"], "state": state(v)} for v in self.own_voices()]

    def upload_voice(self, title, content):
        """Keeps an uploaded voice; one of the same name gives way."""
        title = " ".join(title.split())[:30]
        plain = re.sub(r"[^a-z0-9]", "", title.lower())[:20]
        if not plain:
            raise ValueError("the name needs letters")
        voice = {"id": OWN_VOICE + plain, "title": title, "sha256": hashlib.sha256(content).hexdigest()}
        others = [v for v in self.own if v["id"] != voice["id"]]
        if len(others) >= OWN_KEPT:
            raise ValueError("too many voices, delete one first")
        if len(content) > UPLOAD_MAX:
            raise ValueError("this file is not a voice")
        uploaded(content)
        self.write_file(self.upload_path(voice), content)
        self.own, self.build_failed = [*others, voice], None
        say(f"own voice: uploaded, {len(self.own)} kept")
        self.keep()

    def drop_own_voice(self, choice):
        voice = self.own_voice(choice)
        if voice["id"] == OWN_VOICE:
            raise ValueError("unknown voice package")
        self.own = [v for v in self.own if v["id"] != voice["id"]]
        base = self.own_base()
        for path in (self.upload_path(voice), *([self.own_path(base, voice)] if base else [])):
            with contextlib.suppress(FileNotFoundError):
                os.remove(path)
        self.keep()

    def use_own_voice(self, choice):
        """The command that installs one of our own voices, or None while the package is being built; then it is sent afterwards."""
        base, voice = self.own_base(), self.own_voice(choice)
        if not base:
            raise ValueError("unknown voice package")
        if self.mode not in DOCKED:
            raise ValueError("only while the robot is on its dock")
        try:
            with open(self.own_path(base, voice), "rb") as f:
                content = f.read()
        except FileNotFoundError:
            if self.building and self.building_id != voice["id"]:
                raise ValueError("another voice is being prepared") from None
            if not self.building:
                self.building, self.building_id = asyncio.get_running_loop().create_task(self.build_own_voice(base, voice)), voice["id"]
                self.details_version += 1
            return None
        return VOICE, {"cmd": "downloadAndApply", "id": voice["id"], "downUrl": self.offer_file(content, PLAIN_ORIGIN), "md5sum": hashlib.md5(content).hexdigest(), "size": len(content), "lang": base["lang"]}

    async def build_own_voice(self, base, voice):
        try:
            await asyncio.to_thread(self.make_own_voice, base, voice)
            self.build_failed = None
            say("own voice: built")
            self.send("ownvoice", *self.use_own_voice(voice))
        except Exception as e:
            # Built but no longer on the dock is no failure: the next press sends it.
            self.build_failed = None if os.path.exists(self.own_path(base, voice)) else voice["id"]
            say(f"own voice: {type(e).__name__}{f', {e}' if isinstance(e, ValueError) else ''}")
        finally:
            self.building, self.building_id, self.details_version = None, None, self.details_version + 1

    def make_own_voice(self, base, voice):
        if voice["id"] == OWN_VOICE:
            sounds = download(OWN_SOUNDS)
        else:
            with open(self.upload_path(voice), "rb") as f:
                sounds = f.read()
        package = download(base["url"])
        # The vendor serves packages without TLS; this checksum came in the app's encrypted command.
        if hashlib.md5(package).hexdigest() != base["md5"] or hashlib.sha256(sounds).hexdigest() != voice["sha256"]:
            raise ValueError("wrong checksum")
        content, current = replaced(package, sounds_in(sounds)), {self.own_path(base, v) for v in self.own_voices()}
        for old in glob.glob(os.path.join(glob.escape(os.path.dirname(self.path)), "voice-*")):
            if old not in current:
                os.remove(old)
        self.write_file(self.own_path(base, voice), content)

    def write_file(self, path, content):
        with open(path + ".new", "wb") as f:
            f.write(content)
        os.replace(path + ".new", path)

    def use_voice(self, choice):
        entry = self.known_voice(choice)
        if self.mode not in DOCKED:
            raise ValueError("only while the robot is on its dock")
        return VOICE, {"cmd": "downloadAndApply", "id": entry["id"], "downUrl": entry["url"], "md5sum": entry["md5"], "size": entry["size"], "lang": entry["lang"]}

    def remote(self, choice):
        """Opens remote control for a test or for driving, or leaves it. Returns what the page needs."""
        what = choice.get("what")
        if what == "leave":
            self.end_remote()
            return {}
        if what not in ("connection", "brake", "drive"):
            raise ValueError("unknown request")
        self.expire_remote()
        if self.driving:
            raise ValueError("remote control is already open")
        if what != "connection" and "connection" not in self.checks or what == "drive" and "brake" not in self.checks:
            raise ValueError("the tests come first")
        if what == "brake" and self.mode != "pause" or what == "connection" and self.mode not in (*DOCKED, "pause"):
            raise ValueError("pause the robot on free floor first" if what == "brake" else "only on the dock or while it is paused")
        if not self.send("remote", REMOTE, ""):
            raise ValueError("the robot can't be reached")
        self.driving = {"what": what, "token": secrets.token_hex(16), "at": time.time(), "link": None, "task": None}
        self.drive_result = None
        return {"token": self.driving["token"]}

    def expire_remote(self):
        if self.driving and not self.driving["link"] and time.time() - self.driving["at"] > 8:
            self.driving, self.drive_result = None, {"text": "the robot did not open remote control"}

    def end_remote(self):
        driving, self.driving = self.driving, None
        if driving and driving["link"]:
            driving["link"].leave()

    def learn_remote(self, data):
        """Where the robot takes driving commands. Only its own address counts, whatever it says."""
        port = data.get("port")
        port = int(port) if isinstance(port, str) and port.isdecimal() else port
        if str(data.get("protocol")).lower() != "udp" or data.get("ip") != ROBOT or type(port) is not int or not 0 < port < 65536:
            say(f"remote control: refused, {json.dumps(shape(data))[:300]}")
            self.end_remote()
            self.drive_result = {"text": "the robot named no usable address"}
            return
        say(f"remote control: UDP port {port}")
        self.expire_remote()
        if self.driving and self.driving["link"]:
            return
        link = Remote(port)
        if not self.driving:
            # Too late: nobody waits for it, and the robot must not stay in the mode.
            link.leave()
            return
        self.driving["link"] = link
        self.driving["task"] = asyncio.get_running_loop().create_task(self.keep_driving(self.driving, port))

    async def keep_driving(self, driving, port):
        link, what = driving["link"], driving["what"]

        async def steps(count):
            for _ in range(count):
                if self.driving is not driving:
                    raise asyncio.CancelledError
                link.step()
                self.reckon(*link.speed)
                await asyncio.sleep(DRIVE_STEP)

        async def reported_position():
            """From a report that the robot sends from now on, while it is in the mode."""
            since = time.time()
            while time.time() - since < REPORT_SECONDS:
                await steps(1)
                if self.reported and self.reported > since and self.mode == REMOTE_MODE:
                    if found := points([self.status.get("pos")]):
                        return found[0]
            raise NoReport

        try:
            if what == "connection":
                await reported_position()
                # It obeys these packets only if they arrive.
                link.leave()
                since = time.time()
                while self.mode == REMOTE_MODE and time.time() - since < REPORT_SECONDS:
                    await asyncio.sleep(DRIVE_STEP)
                left = self.mode != REMOTE_MODE
                if left:
                    self.checks["connection"] = port
                result = {"text": "connected" if left else "the robot does not leave remote control", "port": port}
            elif what == "brake":
                start = await reported_position()
                link.speed, link.told = (0.1, 0.0), time.time()
                await steps(5)
                # No packet at all now: this is what the robot would see if everything failed.
                await asyncio.sleep(BRAKE_SECONDS)
                link.speed = (0.0, 0.0)
                # The first report may be from before the stop.
                await reported_position()
                moved = math.dist(start, await reported_position())
                good = BRAKE_MOVED <= moved <= BRAKE_MAX
                result = {"text": "it stops by itself" if good else "it hardly moved" if moved < BRAKE_MOVED else "it kept driving", "moved": round(moved / 10)}
                self.checks.pop("brake", None)
                if good:
                    self.checks["brake"] = True
            else:
                if self.mode in DOCKED:
                    self.transmit(COMMANDS["dock"][0], {"cmd": "stop"})
                elif self.mode in MOVING:
                    self.transmit(*COMMANDS["pause"])
                result = None
                while result is None:
                    await steps(1)
                    if time.time() - link.driven > DRIVE_IDLE:
                        result = {"text": "left after a minute without driving"}
                    elif time.time() - link.opened > REPORT_SECONDS and self.mode != REMOTE_MODE:
                        result = {"text": "the robot left remote control"}
            say(f"remote control: {what}: {json.dumps(result)}")
            self.drive_result = result
            self.save()
        except NoReport:
            say(f"remote control: {what}: no report from the robot")
            self.drive_result = {"text": "the robot reported no position"}
        except Exception as e:
            say(f"remote control: {type(e).__name__}")
        finally:
            link.leave()
            if self.driving is driving:
                self.driving = None

    def reckon(self, forward, turn):
        """Where it should be one step later. The next report, every two or three seconds, puts it right."""
        x, y, angle = self.pose()
        if x is None or angle is None:
            return
        angle += turn * DRIVE_STEP * 1000
        step = forward * DRIVE_STEP * 1000
        self.status["pos"] = [x + step * math.cos(angle / 1000), y + step * math.sin(angle / 1000)]
        self.status["phi"] = angle

    def pose(self):
        """Millimeters, and the direction it faces in thousandths of a radian."""
        x, y = next(iter(points([self.status.get("pos")])), (None, None))
        angle = self.status.get("phi")
        return x, y, angle if type(angle) in (int, float) else None

    def drive(self, choice):
        """The pad: x to the right and y forward, from -1 to 1."""
        x, y, order = choice.get("x"), choice.get("y"), choice.get("order")
        if any(type(n) not in (int, float) or not -1 <= n <= 1 for n in (x, y)) or type(order) is not int:
            raise ValueError("no direction")
        driving = self.driving
        if not driving or driving["what"] != "drive" or not secrets.compare_digest(str(choice.get("token")).encode(), driving["token"].encode()):
            raise ValueError("remote control is closed")
        link = driving["link"]
        # Requests can overtake each other: a late one must not undo a stop.
        if link and order > link.order:
            link.order, link.told = order, time.time()
            link.speed = round(y * SPEEDS[0 if y > 0 else 1], 3), round(-x * SPEEDS[2], 3)
            if x or y:
                link.driven = link.told
        return {"pose": self.pose(), "speed": link.speed if link else (0, 0)}

    def offered(self, path):
        """The file that the robot was told to download, for a few minutes."""
        path = path.partition("?")[0]
        if self.offer and secrets.compare_digest(path.encode(), self.offer[0].encode()) and time.time() - self.offer[2] < FILE_SECONDS:
            say("file: downloaded by the robot")
            if self.loading and self.loading["path"] == path and not self.loading["fetched"]:
                self.loading["fetched"] = time.time()
                self.save()
            return self.offer[1]
        return None

    def keep(self):
        """Saves what the page shows, and tells the page to load it again."""
        self.details_version += 1
        self.save()

    def running(self):
        self.clock = asyncio.get_running_loop().create_task(self.watch_the_clock())

    def done(self):
        self.end_remote()
        if self.clock:
            self.clock.cancel()

    async def watch_the_clock(self):
        while True:
            await asyncio.sleep(20)
            try:
                self.tick(datetime.datetime.now(HOME))
            except Exception as e:
                say(f"schedule: {type(e).__name__}")

    def tick(self, now):
        """Starts the cleanings that are due."""
        today = now.date().isoformat()
        for entry in self.schedules:
            hour, minute = map(int, entry["time"].split(":"))
            late = now.hour * 60 + now.minute - hour * 60 - minute
            if now.weekday() not in entry["days"] or entry["last"] == today or not 0 <= late < LATE:
                continue
            if self.mode in (*MOVING, "pause") or self.driving:
                say("schedule: left out, the robot is busy")
            else:
                if time.time() - self.refreshed > 60:
                    # The rooms need its current map, so this starts at the next tick.
                    self.refreshed = 0
                    self.refresh()
                    return
                name = "start" if entry["ids"] is None else "rooms"
                try:
                    if not self.send("schedule", *self.command_for(name, entry)):
                        continue
                except ValueError as e:
                    say(f"schedule: not started, {e}")
                    continue
            entry["last"] = today
            self.keep()

    def tls_clienthello(self, data):
        # The tcp listeners serve the vendor app; without this mitmproxy decrypts them too.
        if data.context.client.proxy_mode.scheme == "tcp":
            data.ignore_connection = True

    def next_layer(self, data):
        from mitmproxy.proxy import layers
        from mitmproxy.proxy.layers.http import HTTPMode

        if data.context.client.sockname[1] == PUSH_PORT and re.match(rb"(GET|HEAD) " + FILE_PATH.encode(), data.data_client()):
            data.layer = layers.HttpLayer(data.context, HTTPMode.transparent)

    def request(self, flow):
        from mitmproxy import http

        if flow.client_conn.sockname[1] != PAGE_PORT:
            # The push listener speaks HTTP only for files, so nothing else there may go on to the cloud.
            if flow.request.path.startswith(FILE_PATH) or flow.client_conn.sockname[1] == PUSH_PORT:
                content = self.offered(flow.request.path)
                flow.response = http.Response.make(404 if content is None else 200, content or b"", {"Content-Type": "application/octet-stream"})
                if flow.request.method == "HEAD":
                    flow.response.raw_content = b""
                    flow.response.headers["Content-Length"] = str(len(content or b""))
            return
        # Always answered here: nothing on this port may go anywhere else.
        request = flow.request
        site = request.headers.get("sec-fetch-site")
        if (request.method, request.path.partition("?")[0]) == ("POST", "/voice"):
            status, kind, body = self.upload(site, request.query.get("title", ""), request.raw_content or b"")
        else:
            status, kind, body = self.page(request.method, request.path, site, request.get_text(strict=False))
        flow.response = http.Response.make(status, body, {"Content-Type": kind, "Cache-Control": "no-store", "Content-Security-Policy": CSP})

    def upload(self, site, title, content):
        if site != "same-origin":
            return 403, "text/plain", "only from the control page"
        try:
            self.upload_voice(title, content)
        except ValueError as e:
            return 400, "text/plain", str(e)
        return 200, "text/plain", "saved"

    def page(self, method, path, site, text=""):
        if (method, path) == ("GET", "/"):
            return 200, "text/html; charset=utf-8", self.file("page.html")
        if (method, path) == ("GET", "/texts.js"):
            return 200, "text/javascript; charset=utf-8", self.file("texts.js")
        if (method, path) == ("GET", "/manifest.webmanifest"):
            return 200, "application/manifest+json", json.dumps(MANIFEST)
        if (method, path) == ("GET", "/state"):
            self.refresh()
            return 200, "application/json", json.dumps(self.state())
        if (method, path) == ("GET", "/map"):
            return 200, "application/json", json.dumps(self.floor_plan())
        if (method, path) == ("GET", "/walls"):
            return 200, "application/json", json.dumps(self.walls)
        if method == "GET" and (start := re.fullmatch(r"/trail/(\d{1,7})", path)):
            return 200, "application/json", json.dumps({"run": self.run, "points": self.trail[int(start[1]) :]})
        if (method, path) == ("GET", "/details"):
            return 200, "application/json", json.dumps(self.details())
        name = path.removeprefix("/command/")
        own = ("hide", "unhide", "schedule", "unschedule", "dropmap", "dropvoice")
        if method != "POST" or name not in (*COMMANDS, *own, "start", "rooms", "zone", "forbid", "power", "volume", "switch", "reset", "room", "split", "merge", "undo", "timers", "quiet", "usemap", "rebuild", "oldzones", "voice", "askvoice", "ownvoice", "remote", "drive"):
            return 404, "text/plain", "not found"
        # Another site could make a signed-in browser send this.
        if site != "same-origin":
            return 403, "text/plain", "only from the control page"
        try:
            choice = json.loads(text or "{}")
            if name in ("remote", "drive"):
                return 200, "application/json", json.dumps(getattr(self, name)(choice))
            if name in own:
                self.remember(name, choice)
                return 200, "text/plain", "saved"
            command = self.use_own_voice(choice) if name == "ownvoice" else self.command_for(name, choice)
            if not command:
                return 200, "text/plain", "preparing, this can take some minutes"
            info, data = command
        except (ValueError, TypeError, AttributeError) as e:
            return 400, "text/plain", str(e)
        return (200, "text/plain", "sent") if self.send(name, info, data) else (503, "text/plain", "not sent")

    def file(self, name):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name)) as f:
            return f.read()

    def state(self):
        self.expire_remote()
        number = lambda name: self.status[name] if type(self.status.get(name)) is int else None  # noqa: E731
        errors = self.status.get("errorState")
        return {
            "mode": self.mode,
            "age": None if self.reported is None else int(time.time() - self.reported),
            "refused": self.refused,
            "missing": self.missing(),
            "battery": number("elec"),
            "area": number("cleanArea"),
            "seconds": number("cleanTime"),
            "power": self.status.get("workNoisy"),
            "volume": number("vol"),
            "error": next((e for e in errors if type(e) is int and e), None) if isinstance(errors, list) else None,
            "pose": self.pose(),
            "speed": self.driving["link"].speed if self.driving and self.driving["link"] else (0, 0),
            "map": self.map_version,
            "walls": self.walls_version,
            "run": self.run,
            "trail": len(self.trail),
            "details": self.details_version,
            "undo": {ROOMS: "rooms", ZONES: "no-go zones"}[self.before[0]] if self.before and self.before[1] == (self.map or {}).get("mapId") else None,
            "loading": self.loading and {"ready": self.loading["ready"], "zones": len(self.loading["zones"])},
            "switches": {name: bool(self.status[key]) for name, (key, _) in SWITCHES.items() if type(self.status.get(key)) is int},
            "remote": {
                "open": self.driving and self.driving["what"],
                "ready": bool(self.driving and self.driving["link"]),
                "checks": sorted(self.checks),
                "result": self.drive_result,
            },
            "totals": [number("allArea"), number("allTime"), number("counts")],
        }

    def details(self):
        return {
            "parts": self.parts,
            "quiet": self.quiet_hours(),
            "history": self.history[::-1],
            "messages": self.messages[::-1],
            "voices": [{"md5": v["md5"], "id": v["id"], "at": v["at"]} for v in self.voices[::-1]],
            "voice": self.voice,
            "voiceError": self.voice_error,
            "voiceLoading": self.voice_loading,
            "ownVoices": self.own_state(),
            "maps": [
                {"id": m["id"], "at": m["at"], "map": m["mapId"], "rooms": [corners for _, corners in m["rooms"]], "zones": None if m["zones"] is None else len(m["zones"])}
                for m in self.maps[::-1]
            ],
            "schedules": [{k: v for k, v in entry.items() if k != "last"} for entry in self.schedules],
        }

    def remember(self, name, choice):
        """The page's own choices, which the robot never hears of. ValueError if they make no sense."""
        if name == "dropvoice" and "id" in choice:
            return self.drop_own_voice(choice)
        if name == "dropvoice":
            drop = self.known_voice(choice)
            self.voices = [v for v in self.voices if v is not drop]
            return self.keep()
        if name == "dropmap":
            drop = self.saved_map(choice)
            return self.write_maps([m for m in self.maps if m is not drop])
        if name in ("hide", "unhide"):
            return self.hide_rooms(name, choice)
        if name == "unschedule":
            left = [entry for entry in self.schedules if entry["id"] != choice.get("id")]
            if len(left) == len(self.schedules):
                raise ValueError("unknown schedule")
            self.schedules = left
        else:
            at, days, ids = choice.get("time"), choice.get("days"), choice.get("ids")
            if not isinstance(at, str) or not re.fullmatch(CLOCK, at):
                raise ValueError("the time is HH:MM")
            if not isinstance(days, list) or not days or any(type(d) is not int or not 0 <= d <= 6 for d in days):
                raise ValueError("choose at least one day")
            if len(self.schedules) >= 20:
                raise ValueError("too many schedules")
            # Checks rooms and passes.
            self.command_for("start" if ids is None else "rooms", choice)
            new = {"time": at, "days": sorted(set(days)), "ids": ids, "passes": choice.get("passes", 1)}
            if any(new.items() <= entry.items() for entry in self.schedules):
                raise ValueError("this schedule exists already")
            now = datetime.datetime.now(HOME)
            self.schedules.append({
                "id": max((entry["id"] for entry in self.schedules), default=0) + 1,
                **new,
                # Not today if the time has just passed.
                "last": now.date().isoformat() if at <= f"{now:%H:%M}" else None,
            })
        self.keep()

    def hide_rooms(self, name, choice):
        """Leaves rooms out of the page, like a balcony seen through a window. The robot's map keeps them."""
        here = {self.room_key(room["id"]): room["id"] for room in self.known_rooms()}
        if name == "unhide":
            self.hidden = [key for key in self.hidden if key not in here]
        else:
            ids, shown = choice.get("ids"), {number for key, number in here.items() if key not in self.hidden}
            if not isinstance(ids, list) or not ids or any(type(i) is not int or i not in shown for i in ids):
                raise ValueError("unknown rooms")
            if set(ids) == shown:
                raise ValueError("one room has to stay")
            if any(i in (entry["ids"] or []) for entry in self.schedules for i in ids):
                raise ValueError("a schedule uses this room, remove that first")
            self.hidden = [*self.hidden, *(self.room_key(i) for i in dict.fromkeys(ids))]
        self.map_version += 1
        self.save()

    def room_key(self, number):
        return f"{self.map.get('mapId')}:{number}"

    def floor_plan(self):
        plan = self.map or {}
        return {
            "rooms": [
                {"id": room["id"], "name": self.names.get(self.room_key(room["id"])) or room_name(room.get("name")), "points": points(room.get("vertexs")), "power": room.get("windMode") or None}
                for room in self.known_rooms()
                if self.room_key(room["id"]) not in self.hidden
            ],
            "hidden": [points(room.get("vertexs")) for room in self.known_rooms() if self.room_key(room["id"]) in self.hidden],
            # The list also holds the rectangle of the last zone cleaning. A virtual wall is two points, filled up with zeros.
            "blocked": [
                {"id": a.get("id"), "wall": a["active"] == "line", "points": points(a.get("vertexs"))[: 2 if a["active"] == "line" else None]}
                for a in self.forbidden()
            ],
            "dock": next(iter(points([plan.get("chargeHandlePos")])), None),
        }

    def own_zones(self):
        """No-go zones as they go back to the robot: as it reported them, walls without the zeros it fills them up with."""
        return [{k: v[:2] if k == "vertexs" and a["active"] == "line" else v for k, v in a.items() if k != "mapId"} for a in self.forbidden()]

    def forbidden(self):
        areas = (self.map or {}).get("area")
        return [a for a in areas if isinstance(a, dict) and a.get("active") in ("forbid", "line")] if isinstance(areas, list) else []

    def known_rooms(self):
        rooms = ((self.map or {}).get("smartArea") or {}).get("value")
        return [r for r in rooms if isinstance(r, dict) and type(r.get("id")) is int] if isinstance(rooms, list) else []

    def command_for(self, name, choice):
        """infoType and data; ValueError if the page's choice isn't one the robot offers."""
        if name in COMMANDS:
            return COMMANDS[name]
        if name == "power":
            if choice.get("mode") not in ("quiet", "auto", "strong", "max"):
                raise ValueError("unknown suction power")
            return POWER, {"cmd": choice["mode"]}
        if name == "volume":
            if type(choice.get("value")) is not int or not 0 <= choice["value"] <= 10:
                raise ValueError("volume is 0 to 10")
            return SETTING, {"cmd": "setVolume", "value": choice["value"]}
        if name == "switch":
            if choice.get("name") not in SWITCHES or type(choice.get("on")) is not bool:
                raise ValueError("unknown switch")
            return SETTING, {"cmd": SWITCHES[choice["name"]][1], "value": int(choice["on"])}
        if name == "reset":
            if choice.get("part") not in PART_NAMES:
                raise ValueError("unknown part")
            return RESET, {choice["part"]: 0}
        if name == "forbid":
            return BATCH, self.new_forbidden(choice)
        if name in ("room", "split", "merge"):
            return ROOMS, self.edit_rooms(name, choice)
        if name == "undo":
            return self.undo()
        if name in ("usemap", "rebuild"):
            return self.new_map(name, choice)
        if name == "oldzones":
            return BATCH, self.old_zones()
        if name == "timers":
            return TIMERS, {}
        if name == "voice":
            return self.use_voice(choice)
        if name == "askvoice":
            return VOICE, {"cmd": "getVoicePackageInfo"}
        if name == "quiet":
            return SAVE_TIMERS, self.new_quiet_hours(choice)
        if self.loading:
            raise ValueError("first put the no-go zones back, in the map view" if self.loading["ready"] else "the robot is still loading a map")
        passes = choice.get("passes", 1)
        if type(passes) is not int or passes not in (1, 2):
            raise ValueError("one or two passes")
        if name == "start":
            return START, {"mode": "smartClean", "globalCleanTimes": passes}
        if name == "zone":
            return BATCH, self.zone_cleaning(choice.get("zones"), passes)
        ids = choice.get("ids")
        known = {room["id"] for room in self.known_rooms()}
        if not isinstance(ids, list) or not ids or any(type(i) is not int or i not in known for i in ids) or len(set(ids)) != len(ids):
            raise ValueError("unknown rooms")
        clean_id = self.map.get("cleanId") or self.map.get("cleanId2")
        if not isinstance(clean_id, str):
            raise ValueError("the map has no cleaning ID")
        # The command names no room: the robot asks the cloud for them, and choose_rooms() answers.
        rooms = [{**r, "cleanTimes": passes} if r.get("id") in ids else r for r in self.map["smartArea"]["value"]]
        setting = {**self.map["smartArea"], "value": rooms, "activeIds": ids, "autoOrder": False, "cleanTimes": passes}
        self.rooms = clean_id, setting, time.time()
        return ROOMS, {"cleanid": clean_id, "cmd": "start", "mapId": 0, "mapUrl": ""}

    def rectangle(self, corners, flat=False):
        """Two corners as left, top, right, bottom; flat ones are walls, which keep their direction."""
        if not isinstance(corners, list) or len(corners) != 4 or any(type(n) is not int for n in corners):
            raise ValueError("two corners: x, y, x, y")
        if not self.walls or not self.map or type(self.map.get("mapId")) is not int:
            raise ValueError("no map yet")
        (left, right), (top, bottom) = sorted(corners[::2]), sorted(corners[1::2])
        edges = [(self.walls[start] * 1000, (self.walls[start] + self.walls[size] * self.walls["cell"]) * 1000)
                 for start, size in (("left", "width"), ("top", "height"))]
        if math.hypot(right - left, bottom - top) < ZONE_MIN if flat else min(right - left, bottom - top) < ZONE_MIN:
            raise ValueError("too small")
        if left < edges[0][0] or right > edges[0][1] or top < edges[1][0] or bottom > edges[1][1]:
            raise ValueError("outside the map")
        return corners if flat else (left, top, right, bottom)

    def rectangles(self, value, flat=False):
        if not isinstance(value, list) or len(value) > ZONES_MAX:
            raise ValueError(f"at most {ZONES_MAX} zones")
        return [self.rectangle(corners, flat) for corners in value]

    def free_number(self):
        return max((a["id"] for a in self.map.get("area") or [] if isinstance(a, dict) and type(a.get("id")) is int), default=-1) + 1

    def zone_cleaning(self, zones, passes):
        """What the vendor app sends for rectangles. It leaves the stored no-go zones alone."""
        zones = self.rectangles(zones)
        if not zones:
            raise ValueError("no zone")
        areas = [
            {
                "vertexs": [[right, top], [left, top], [left, bottom], [right, bottom]],
                "active": "depth" if passes == 2 else "normal",
                "name": f"rect{number}",
                "tag": "",
                "id": number,
                "mode": "default",
            }
            for number, (left, top, right, bottom) in enumerate(zones, self.free_number())
        ]
        return {
            "cmds": [
                {"infoType": "21023", "data": {"mapId": self.map["mapId"], "cleanId": [-2], "extraAreas": areas}},
                {"infoType": START, "data": {"mode": "reAppointClean"}},
            ],
            "mainCmds": [START],
        }

    def new_forbidden(self, choice):
        """All no-go zones and walls after a change: the robot only takes the whole list."""
        zones, walls = self.rectangles(choice.get("zones", [])), self.rectangles(choice.get("walls", []), flat=True)
        if not self.map or type(self.map.get("mapId")) is not int or time.time() - self.map_seen > MAP_FRESH:
            raise ValueError("no fresh map, try again in a minute")
        old = self.own_zones()
        kept = list(old)
        if "remove" in choice:
            if type(choice["remove"]) is not int or choice["remove"] not in [a.get("id") for a in kept]:
                raise ValueError("unknown no-go zone")
            kept = [a for a in kept if a.get("id") != choice["remove"]]
        elif not zones and not walls:
            raise ValueError("nothing to change")
        self.before = ZONES, self.map["mapId"], old
        number, tag = self.free_number(), next((a["tag"] for a in self.forbidden() if a.get("tag")), "forever")
        new = [("forbid", f"rect{n}", [[r, t], [l, t], [l, b], [r, b]]) for n, (l, t, r, b) in enumerate(zones, number)]
        new += [("line", f"LineForbid{n}", [[a, b], [c, d]]) for n, (a, b, c, d) in enumerate(walls, number + len(zones))]
        for n, (active, name, corners) in enumerate(new, number):
            kept.append({"active": active, "forbidType": "all", "id": n, "tag": tag, "name": name, "mode": "default", "relativeRoom": -1, "vertexs": corners})
        return self.all_forbidden(kept)

    def all_forbidden(self, kept):
        return {
            "cmds": [
                {"infoType": ZONES, "data": {"mapId": self.map["mapId"], "value": kept}},
                {"infoType": "21023", "data": {"mapId": self.map["mapId"], "cleanId": [*(a["id"] for a in kept), -1], "extraAreas": []}},
            ],
            "mainCmds": [""],
        }

    def save_rooms(self, rooms):
        """Changes the map's rooms: like a room cleaning, the robot then asks the cloud for them."""
        # It would stop a running cleaning.
        if self.mode not in DOCKED:
            raise ValueError("only while the robot is on its dock")
        clean_id = self.map.get("cleanId") or self.map.get("cleanId2")
        if not isinstance(clean_id, str) or type(self.map.get("mapId")) is not int:
            raise ValueError("the map has no cleaning ID")
        self.rooms = clean_id, {**self.map["smartArea"], "value": rooms, "activeIds": []}, time.time()
        return {"cleanid": clean_id, "cmd": "", "mapId": self.map["mapId"], "mapUrl": ""}

    def edit_rooms(self, name, choice):
        ids = choice.get("ids")
        rooms = {room["id"]: room for room in self.known_rooms()}
        if not isinstance(ids, list) or len(ids) != (2 if name == "merge" else 1) or any(type(i) is not int or i not in rooms for i in ids) or len(set(ids)) != len(ids):
            raise ValueError("unknown rooms")
        if time.time() - self.map_seen > MAP_FRESH:
            raise ValueError("no fresh map, try again in a minute")
        room = dict(rooms[ids[0]])
        changed = [room]
        if name == "room":
            if "name" in choice:
                text = choice["name"]
                if not isinstance(text, str) or not 1 <= len(text.strip()) <= 30 or not text.isprintable():
                    raise ValueError("a name has 1 to 30 characters")
                room["name"] = base64.b64encode(text.strip().encode()).decode()
            if "power" in choice:
                if choice["power"] not in ("", "quiet", "auto", "strong", "max"):
                    raise ValueError("unknown suction power")
                room["windMode"] = choice["power"]
        elif name == "split":
            line = self.rectangle(choice.get("line"), flat=True)
            room["vertexs"], other = split_ring(points(room.get("vertexs")), line)
            changed.append({**room, "id": max(rooms) + 1, "vertexs": other})
        else:
            room["vertexs"] = merge_rings(points(room.get("vertexs")), points(rooms[ids[1]].get("vertexs")))
        before = ROOMS, self.map.get("mapId"), list(rooms.values())
        new = [r for old in rooms.values() for r in (changed if old["id"] == ids[0] else [] if old["id"] in ids else [old])]
        data = self.save_rooms(new)
        self.before = before
        # A name that only this page knew gives way to the robot's.
        if "name" in choice:
            self.names.pop(self.room_key(ids[0]), None)
        return data

    def undo(self):
        if not self.before or self.before[1] != (self.map or {}).get("mapId"):
            raise ValueError("nothing to undo")
        info, _, old = self.before
        self.before = None
        return (ROOMS, self.save_rooms(old)) if info == ROOMS else (BATCH, self.all_forbidden(old))

    def quiet_hours(self):
        """The robot's quiet hours, or None until the page has asked for them."""
        if not self.timers[0]:
            return None
        entry = next((e for e in self.timers[0]["value"] if isinstance(e, dict) and e.get("active") is False), {})
        clock = lambda s: f"{s // 3600 % 24:02}:{s // 60 % 60:02}" if type(s) is int else "22:00"  # noqa: E731
        return {"on": entry.get("unlock") is True, "start": clock(entry.get("startTime")), "end": clock(entry.get("endTime")),
                "timers": sum(isinstance(e, dict) and e.get("active") is True for e in self.timers[0]["value"])}

    def new_quiet_hours(self, choice):
        """Saves the whole list, since the quiet hours are an entry among the timers of the vendor app."""
        known, seen = self.timers
        if not known or time.time() - seen > MAP_FRESH:
            raise ValueError("load them from the robot first")
        times = [choice.get("start"), choice.get("end")]
        if type(choice.get("on")) is not bool or times[0] == times[1] or any(not isinstance(t, str) or not re.fullmatch(CLOCK, t) for t in times):
            raise ValueError("two different times as HH:MM")
        start, end = (int(t[:2]) * 3600 + int(t[3:]) * 60 for t in times)
        old = next((e for e in known["value"] if isinstance(e, dict) and e.get("active") is False), {"active": False, "period": list(range(7))})
        others = [e for e in known["value"] if e is not old]
        zone = known.get("timeZone", datetime.datetime.now(HOME).utcoffset().total_seconds() / 3600)
        return {"timeZone": zone, "appendMode": True, "value": [*others, {**old, "startTime": start, "endTime": end, "unlock": choice["on"]}]}

    def choose_rooms(self, flow):
        """Puts our rooms into the cloud's answer if the robot asks for the cleaning that we started."""
        question = parse_qs(f"{flow.request.path.partition('?')[2]}&{flow.request.get_text(strict=False) or ''}")
        asked = next((v[0] for k, v in question.items() if k.lower() == "cleanid"), None)
        # Later it could be a scheduled cleaning that asks.
        if not self.rooms or asked != self.rooms[0] or time.time() - self.rooms[2] > ROOMS_SECONDS:
            return
        try:
            answer = json.loads(flow.response.get_text(strict=False))
        except (TypeError, ValueError):
            answer = None
        answer = answer if isinstance(answer, dict) else {}
        data = answer.get("data") if isinstance(answer.get("data"), dict) else {}
        # The cloud may hold no setting for this cleaning, so its error must not reach the robot.
        answer.update(errno=0, errmsg="", data={**data, "areaSetting": json.dumps(self.rooms[1], separators=(",", ":"))})
        flow.response.status_code = 200
        flow.response.text = json.dumps(answer, separators=(",", ":"))
        say(f"area setting: answered with ours, {len(self.rooms[1]['activeIds'])} rooms to clean")

    def refresh(self):
        """Asks the robot for news, while a page is open or it is on its way."""
        now = time.time()
        if self.missing() or self.outgoing or self.driving:
            return
        if now - self.refreshed >= REFRESH_SECONDS:
            self.refreshed = now
            self.transmit(BATCH, REFRESH, logged=False)
        elif now - self.parts_asked >= PARTS_SECONDS:
            self.parts_asked = now
            self.transmit(PARTS, "", logged=False)
        # Never for the trail: the robot restarted after each of our own MAP_POLL queries.

    def learn(self, message):
        """Takes status and map out of a report, or out of each part of an answer to a batch."""
        data = inner(message)
        info = str(message.get("infoType")) if isinstance(message, dict) else None
        if info == BATCH:
            for part in data.get("cmds") or []:
                self.learn(part)
        elif info == STATUS:
            self.status = {**self.status, **data}
            self.set_mode(data.get("mode"), True)
            self.track(data)
        elif info == MAP:
            self.learn_map(data)
        elif info == PARTS:
            parts = {name: data[name] for name in PART_NAMES if type(data.get(name)) is int}
            if parts and parts != self.parts:
                self.parts, self.details_version = parts, self.details_version + 1
        elif info == TIMERS and isinstance(data.get("value"), list):
            self.timers, self.details_version = (data, time.time()), self.details_version + 1
        elif info == REMOTE and "port" in data:
            self.learn_remote(data)
        elif info == VOICE and data:
            # Names of packages, nothing personal.
            name = lambda value: value if isinstance(value, str) and re.fullmatch(r"[\w.-]{1,30}", value) else "?"  # noqa: E731
            if "curVoicePackage" in data:
                self.voice, self.details_version = name(data["curVoicePackage"]), self.details_version + 1
                self.keep()
                listed = [p for p in data.get("voicePackageList") or [] if isinstance(p, dict)]
                if not any(p.get("state") == "downloading" for p in listed):
                    self.voice_loading = None
                say(f"voice package: uses {self.voice}, has {', '.join(name(p.get('id')) + ' ' + name(p.get('state')) for p in listed[:40])}")
            else:
                say(f"voice package: the robot says {json.dumps(shape(data))[:600]}")
                if data.get("cmd") == "process" and type(data.get("process")) is int and self.voice_loading != (loading := (name(data.get("id")), data["process"])):
                    self.voice_loading, self.details_version = loading, self.details_version + 1
                # 7: this download is already running.
                if data.get("cmd") == "downloadAndApply" and data.get("error") not in (0, 7):
                    self.voice_error, self.voice_loading, self.details_version = data.get("error"), None, self.details_version + 1
                if data.get("cmd") == "apply":
                    self.voice_loading = None
                    self.voice_error = data["error"] if type(data.get("error")) is int and data["error"] else None
                    self.voice, self.details_version = self.voice if self.voice_error else name(data.get("id")), self.details_version + 1
                    self.keep()
        elif info == TOTALS:
            self.status["counts"] = data.get("counts")
        elif info == MESSAGE:
            code = (data.get("msg") if isinstance(data.get("msg"), dict) else {}).get("code") or data.get("code")
            if type(code) is int and code:
                self.messages = [*self.messages, {"at": int(time.time()), "code": code}][-KEPT:]
                self.keep()

    def track(self, status):
        """Draws the trail from the positions that the robot reports while it is on its way."""
        mode, seconds = status.get("mode"), status.get("cleanTime")
        if mode not in MOVING:
            if self.on_the_way and mode in DOCKED:
                say(f"trail: {len(self.trail)} points")
                self.on_the_way = False
                self.log_cleaning(status)
            return
        self.on_the_way = True
        seconds = seconds if type(seconds) is int else 0
        # After charging in between it goes on with the same cleaning.
        if self.run is None or status.get("cleanId") != self.cleaning[0] or seconds < self.cleaning[1]:
            self.run, self.trail = (self.run or int(time.time())) + 1, []
        self.cleaning = status.get("cleanId"), seconds
        for x, y in points([status.get("pos")]):
            if len(self.trail) < TRAIL_MAX and (not self.trail or math.dist(self.trail[-1], (x, y)) >= TRAIL_STEP):
                self.trail.append([x, y])
        # Its reports stop after a minute, and the trail should be whole even if no page is open.
        self.refresh()

    def log_cleaning(self, status):
        area, seconds, kind = status.get("cleanArea"), status.get("cleanTime"), status.get("lastSubMode")
        if type(area) is not int or type(seconds) is not int or not seconds:
            return
        # After charging in between the same cleaning goes on.
        before = self.history[:-1] if self.history and self.history[-1]["run"] == self.run else self.history
        entry = {"run": self.run, "at": int(time.time()), "area": area, "seconds": seconds, "kind": kind if isinstance(kind, str) else None}
        self.history = [*before, entry][-KEPT:]
        self.keep()

    def learn_record(self, fields):
        """The finished cleaning, which the robot uploads as a file. Takes the exact trail from it, if it is one."""
        raw = fields.pop("datafile", b"")
        sizes = {k: shape(v.decode("utf-8", "replace"), k) for k, v in fields.items() if re.fullmatch(r"\w{1,30}", k)}
        say(f"record: {json.dumps(sizes)[:600]}, file of {len(raw)} bytes, starts with {raw[:4].hex()}")
        for unpacked in (lambda: raw, lambda: zlib.decompress(raw, 47), lambda: base64.b64decode(raw, validate=True)):
            try:
                record = json.loads(unpacked())
                break
            except (ValueError, zlib.error):
                continue
        else:
            return
        say(f"record: file {json.dumps(shape(record))[:900]}")
        for level in (record, inner(record)):
            trail = points(level.get("posArray")) if isinstance(level, dict) else []
            if len(trail) > max(1, len(self.trail)):
                self.run, self.trail = (self.run or int(time.time())) + 1, trail[:TRAIL_MAX]
                if self.history:
                    self.history[-1]["run"] = self.run
                say(f"trail: {len(trail)} points from the record")
                return

    def learn_map(self, data):
        size = data.get("width"), data.get("height")
        numbers = [data.get(k) for k in ("x_min", "y_min", "resolution")]
        if (
            isinstance(data.get("map"), str)
            and all(type(n) is int and 0 < n <= 2000 for n in size)
            and all(type(n) in (int, float) for n in numbers)
        ):
            walls = dict(zip(("width", "height", "left", "top", "cell", "grid"), (*size, *numbers, unspaced(data["map"]))))
            if walls != self.walls:
                self.walls, self.walls_version = walls, self.walls_version + 1
        if isinstance(data.get("smartArea"), dict):
            self.map_seen = time.time()
            kept = {k: data.get(k) for k in ("mapId", "cleanId", "cleanId2", "smartArea", "area", "chargeHandlePos")}
            if kept != self.map:
                self.map, self.map_version = kept, self.map_version + 1
            self.follow_loading()
            self.note_zones()

    def report(self, path, text):
        """The robot's own messages to the cloud: a form whose field data is JSON."""
        try:
            data = json.loads(parse_qs(text)["data"][0])
        except (KeyError, ValueError):
            data = None
        info = str(data.get("infoType")) if isinstance(data, dict) else None
        # A batch is answered as a whole. Our own refresh is one too, so only the answer to what we sent counts.
        parts = [data, *(p for p in inner(data).get("cmds") or [] if isinstance(p, dict))]
        answered = info == self.asked and (info != BATCH or any(str(p.get("infoType")) in self.asked_parts for p in parts) or inner(data).get("code"))
        if path == "/clean/cmd/response" and answered:
            # No code or 0 if the robot does it.
            code = next((c for p in parts if (c := inner(p).get("code"))), None)
            if info == BATCH:
                say(f"reply to the batch: {json.dumps(shape(data))[:600]}")
            say(f"reply to own command: {info} {'done' if code is None else f'refused, code {shape(code)}'}")
            self.asked, self.refused = None, code if isinstance(code, int) else None
            if info == CHANGE_MAP and code is not None:
                self.stop_loading("refused")
        elif (path, info) not in self.seen and len(self.seen) < 30:
            self.seen.add((path, info))
            if data is None:
                # One comes after each cleaning. Names only, to find out whether it holds the trail.
                names = {k for k in (*parse_qs(text), *re.findall(r'name="(\w+)"', text)) if re.fullmatch(r"\w{1,30}", k)}
                say(f"first {path}, not readable: {len(text)} characters, fields {sorted(names)[:20]}")
            else:
                say(f"first {path}: {json.dumps(shape(data))[:600]}")
        self.learn(data)

    def set_mode(self, mode, own):
        if isinstance(mode, str) and re.fullmatch(r"\w{1,16}", mode) and (own or not self.own_report):
            if mode != self.mode:
                say(f"state: {mode}")
            self.mode, self.reported, self.own_report = mode, time.time(), own

    def response(self, flow):
        if flow.client_conn.sockname[1] == PAGE_PORT:
            return
        if flow.client_conn.sockname[1] in UPLOAD_PORTS:
            return self.keep_upload(flow)
        # Paths only: queries and bodies carry the robot's identifiers.
        path = flow.request.path.split("?")[0]
        say(f"{flow.request.method} {flow.request.host}{path} -> {flow.response.status_code}")
        if path in ("/clean/dev/event", "/clean/cmd/response"):
            self.report(path, flow.request.get_text(strict=False) or "")
            if boundary := re.search(r'multipart/form-data.*boundary="?([^";]+)', flow.request.headers.get("content-type", "")):
                try:
                    self.learn_record(form_fields(flow.request.get_content(strict=False) or b"", boundary[1].encode()))
                except Exception as e:
                    say(f"record: not readable, {type(e).__name__}")
        elif path == "/clean/dev/register":
            key = push_key(flow.response.get_text(strict=False))
            say(f"registration: key {'missing' if key is None else 'unchanged' if key == self.key else 'new'}")
            if key and key != self.key:
                self.key = key
                self.save()
        elif path.startswith("/list/get"):
            self.redirect_push(flow)
        elif path == "/clean/record/getAreaSetting":
            # Probably the rooms that the app selected: the robot asks for this right after a 26100.
            # This copy is the cloud's own answer, before ours goes in.
            self.outline_areas(flow.request.get_text(strict=False) or "", flow.response.get_text(strict=False) or "")
            self.choose_rooms(flow)

    def keep_upload(self, flow):
        request, answer = flow.request, flow.response
        sent, got = request.raw_content or b"", answer.raw_content or b""
        if request.path.startswith(BACKUP_PATH):
            self.keep_backup(request.headers.get("content-type", ""), sent)
        kept = "not kept"
        try:
            os.makedirs(UPLOADS, mode=0o700, exist_ok=True)
            names = os.listdir(UPLOADS)
            if sum(os.path.getsize(os.path.join(UPLOADS, name)) for name in names) + len(sent) + len(got) < UPLOADS_MAX:
                head = {"at": int(time.time()), "host": request.host, "method": request.method, "path": request.path, "request": list(request.headers.items()), "status": answer.status_code, "response": list(answer.headers.items())}
                stem = os.path.join(UPLOADS, f"{len(names):05}")
                self.write(stem + ".json", head)
                self.write_file(stem + ".sent", sent)
                self.write_file(stem + ".got", got)
                kept = "kept"
        except OSError as e:
            kept = type(e).__name__
        say(f"upload: {request.host}, {len(sent)} bytes, answer {answer.status_code}, {kept}")

    def outline_areas(self, question, answer):
        try:
            asked = {k: shape(v[0], k) for k, v in parse_qs(question).items()}
            say(f"area setting: asked {json.dumps(asked)}, got {json.dumps(shape(json.loads(answer)))[:3000]}")
        except ValueError as e:
            say(f"area setting: not readable, {type(e).__name__}")

    def redirect_push(self, flow):
        answer = flow.response.get_text(strict=False)
        servers = push_servers(answer)
        if not servers:
            say(f"push servers: unexpected answer, passed on unchanged: {outline(answer)}")
            return
        if set(servers) != set(self.servers):
            self.servers = servers
            self.save()
        flow.response.text = "\n".join([PUSH_ADDRESS] * len(servers))
        say(f"push servers: {len(servers)}, robot sent to this proxy")

    def error(self, flow):
        say(f"{flow.request.host}: {flow.error.msg}")

    def server_connect(self, data):
        if data.client.sockname[1] != PUSH_PORT:
            return
        if self.servers:
            data.server.address = (self.servers[0], 443)
        else:
            data.server.error = "no push server known yet"

    def server_connect_error(self, data):
        say(f"cloud unreachable: {data.server.address[0]}: {data.server.error}")
        if data.client.sockname[1] == PUSH_PORT and self.servers:
            # The robot tries again; give it the next one.
            self.servers.append(self.servers.pop(0))

    def tcp_start(self, flow):
        if flow.client_conn.sockname[1] == PUSH_PORT:
            flow.metadata["buffers"] = {True: bytearray(), False: bytearray()}
            say("push channel: open")

    def tcp_message(self, flow):
        buffers = flow.metadata.get("buffers")
        if buffers is None:
            return
        self.push = flow
        message = flow.messages[-1]
        # The channel stays open for days; mitmproxy would keep every message.
        del flow.messages[:-1]
        if message.content == self.outgoing:
            # Ours. In the middle of a cloud command it would break the framing, so it waits for the end of that.
            if buffers[False]:
                message.content = b""
            else:
                self.left()
            return
        # Reading along must never disturb the relay, whatever arrives.
        try:
            buffers[message.from_client] += message.content
            for kind, header, body in frames(buffers[message.from_client]):
                if kind == COMMAND:
                    self.command(body)
                elif kind == ACK and header in self.acks:
                    if sent := self.acks.pop(header):
                        say(f"own command: acknowledged after {(time.time() - sent) * 1000:.0f} ms")
                    # The cloud never sent this number.
                    message.content = message.content.replace(frame(ACK, header), b"")
        except Exception as e:
            say(f"push channel: stopped reading along: {type(e).__name__}")
            flow.metadata["buffers"] = self.push = None
            return
        if self.outgoing and not message.from_client and not buffers[False]:
            message.content += self.outgoing
            self.left()

    def left(self):
        self.outgoing = None
        # Only the newest can have been waiting.
        ack = next(reversed(self.acks))
        if self.acks[ack] is not None:
            self.acks[ack] = time.time()
            say("own command: sent")

    def command(self, body):
        # 8 bytes sequence number, 4 bytes product, 4 bytes length, then JSON.
        self.sequence = int.from_bytes(body[:8])
        try:
            payload = json.loads(body[16:])
            data = payload["data"]
            if payload.get("encrypt"):
                if not self.key:
                    say("command: not readable, no key")
                    return
                data = decrypt(self.key, data)
            if data.get("infoType") != MAP_POLL:
                say(f"command: {json.dumps(shape(data))}")
            if data.get("infoType") == APP_STATE:
                self.set_mode(inner(data).get("mode"), False)
            if str(data.get("infoType")) == VOICE and "downUrl" in inner(data):
                self.learn_voice(inner(data))
            if data.get("infoType") == ROOMS:
                # The app started its own room cleaning, so its rooms count.
                self.rooms = None
            if data.get("sn") and data["sn"] != self.sn:
                self.sn = data["sn"]
                self.save()
        except Exception as e:
            say(f"command: not readable, {type(e).__name__}")

    def missing(self):
        known = {"key": self.key, "serial number": self.sn, "connection to the robot": self.push}
        return [name for name, value in known.items() if not value]

    def send(self, name, info, data):
        if self.missing() or self.outgoing:
            say(f"own command: {name} not sent, {'missing: ' + ', '.join(self.missing()) if self.missing() else 'another one is waiting'}")
            return False
        if self.driving:
            # In this mode the robot would ignore it.
            self.end_remote()
        say(f"own command: {name}")
        self.asked, self.refused = info, None
        if name in ("voice", "ownvoice"):
            self.voice_error, self.voice_loading, self.details_version = None, (data["id"], 0), self.details_version + 1
        self.asked_parts = {part["infoType"] for part in data["cmds"]} if info == BATCH else set()
        # Shows soon whether it worked.
        if name == "reset":
            self.parts_asked = 0
        if name in ("forbid", "room", "split", "merge", "undo", "usemap", "rebuild", "oldzones"):
            self.refreshed = 0
        if name in ("usemap", "rebuild"):
            # It reports the new one; until then the old one must not be used.
            self.map, self.walls, self.before = None, None, None
            self.map_version, self.walls_version = self.map_version + 1, self.walls_version + 1
        if name == "usemap":
            chosen = next(m for m in self.maps if m["md5"] == data["md5"])
            self.loading = {"path": self.offer[0], "at": time.time(), "fetched": None, "ready": False, "rooms": chosen["rooms"], "zones": chosen["zones"] or []}
            self.save()
        self.transmit(info, data)
        return True

    def transmit(self, info, data, logged=True):
        ack = f"ack:{secrets.randbelow(90000) + 10000}".encode()
        # Some may never be acknowledged.
        self.acks = dict(list(self.acks.items())[-20:])
        self.acks.pop(ack, None)
        self.acks[ack] = time.time() if logged else None
        # Like the cloud's own numbers, so that its next command still comes after ours.
        self.sequence = max(self.sequence + 1, sequence_at(time.time()))
        if info != ROOMS and data != "":
            # Text, not an object: the robot acknowledges an object but ignores it. Only the room cleaning is an object.
            data = json.dumps(data, separators=(",", ":"))
        # The robot doesn't check these two IDs.
        extend = {"taskid": str(uuid.uuid4()), "usid": secrets.token_hex(16)}
        self.outgoing = command_frame(
            self.key, self.sequence, ack, {"data": data, "extend": extend, "infoType": info, "sn": self.sn}
        )
        self.inject(self.push, self.outgoing)

    def inject(self, flow, content):
        from mitmproxy import ctx

        ctx.master.commands.call("inject.tcp", flow, True, content)

    def tcp_end(self, flow):
        if flow.client_conn.sockname[1] == PUSH_PORT:
            self.closed(flow, "closed")

    def tcp_error(self, flow):
        if flow.client_conn.sockname[1] == PUSH_PORT:
            self.closed(flow, flow.error.msg)

    def closed(self, flow, why):
        say(f"push channel: {why}")
        if self.push is flow:
            self.push = self.outgoing = None
            self.acks = {}


def demo():
    import tempfile
    from types import SimpleNamespace
    from urllib.parse import quote

    assert push_key('{"errno": 0, "data": {"pushKey": "k"}}') == "k"
    assert push_key('{"errno": 1, "data": null}') is None and push_key("<html>") is None
    assert push_servers("8.8.8.8:443\n9.9.9.9:443\n") == ["8.8.8.8", "9.9.9.9"]
    assert push_servers("8.8.8.8:80\r\n9.9.9.9:443") == ["9.9.9.9"]
    for odd in ("", "8.8.8.8", "8.8.8.8:80", "10.0.0.1:443", "8.8.8.8:443\n<html>", "8.8.8.8:443:x"):
        assert push_servers(odd) == [], odd
    assert outline("8.8.8.8:80\nid:ABCDEF123") == '"IP:80\\nid:<9>"'

    key = "0123456789abcdefREST"
    app = {"infoType": 21005, "data": '{"ctrlCode": 3000, "n": 123456789}', "sn": "SECRET", "extend": {"usid": "SESSION"}}
    command = command_frame(key, 7 << 40, b"ack:1", app)
    stream = frame(PING, b"")[:4] + command + frame(6, b"r:0") + frame(PONG, b"")[:4]

    # Byte by byte: TCP may cut the stream anywhere.
    buffer, seen = bytearray(), []
    for i in range(len(stream)):
        buffer += stream[i : i + 1]
        seen += frames(buffer)
    assert [f[0] for f in seen] == [0, 3, 6, 1] and not buffer
    try:
        frames(bytearray(b"GET / HTTP"))
        raise AssertionError("foreign framing accepted")
    except ValueError:
        pass

    class Flow:
        def __init__(self):
            self.messages, self.metadata = [], {"buffers": {True: bytearray(), False: bytearray()}}

    class Message:
        def __init__(self, from_client, content):
            self.from_client, self.content = from_client, content

    lines = []
    globals()["say"] = lines.append
    with tempfile.TemporaryDirectory() as d:
        robot, flow = Robot(d + "/state.json"), Flow()

        # What it uploads: kept whole and out of the log, up to a limit.
        global UPLOADS
        UPLOADS = d + "/uploads"
        headers = {"content-type": "x"}
        for size in (5, UPLOADS_MAX):
            robot.response(SimpleNamespace(
                client_conn=SimpleNamespace(sockname=("", UPLOAD_PORTS[0])),
                request=SimpleNamespace(host="h", method="POST", path="/p?sn=SECRET", headers=headers, raw_content=b"x" * size),
                response=SimpleNamespace(status_code=200, headers=headers, raw_content=None),
            ))
        assert lines[-2:] == ["upload: h, 5 bytes, answer 200, kept", f"upload: h, {UPLOADS_MAX} bytes, answer 200, not kept"]
        assert sorted(os.listdir(UPLOADS)) == ["00000.got", "00000.json", "00000.sent"]
        del lines[-2:]

        def relay(from_client, content):
            flow.messages.append(Message(from_client, content))
            robot.tcp_message(flow)
            return flow.messages[-1].content

        robot.inject = lambda flow, content: injected.append(relay(False, content))
        injected = []
        assert not robot.send("dock", *COMMANDS["dock"]) and "missing: key, serial number" in lines[-1] and not injected
        assert relay(False, command) == command and lines[-1] == "command: not readable, no key"

        robot.key, robot.servers = key, ["8.8.8.8"]
        relay(False, command)
        assert "21005" in lines[-1] and "3000" in lines[-1] and not re.search("SECRET|SESSION|123456789", lines[-1])
        assert os.stat(robot.path).st_mode & 0o777 == 0o600
        again = Robot(robot.path)
        assert (again.key, again.servers, again.sn) == (key, ["8.8.8.8"], "SECRET")

        # An invented home; the robot sends it like this.
        home = {"cleanId": "SECRET-7", "mapId": 3, "area": [
            {"id": 0, "active": "forbid", "vertexs": [[0, 0], [9, 0], [9, 9]], "mode": "default"},
            {"id": 1, "active": "normal", "vertexs": [[1, 1], [2, 1], [2, 2]]},
            {"id": 4, "active": "line", "vertexs": [[1, 1], [5, 1], [0, 0], [0, 0]]}], "chargeHandlePos": [1, 2], "map": "x"}
        home["smartArea"] = {"mapId": 3, "activeIds": [5], "value": [
            {"id": i, "name": base64.b64encode(n.encode()).decode(), "vertexs": [[0, 0], [5, 0], [5, 5]], "cleanTimes": 0}
            for i, n in ((4, "Küche"), (5, "Flur"), (6, ""))]}
        robot.report("/clean/dev/event", "data=" + quote(json.dumps({"infoType": 20002, "data": home})))
        plan = json.loads(robot.page("GET", "/map", None)[2])
        assert [(r["id"], r["name"]) for r in plan["rooms"]] == [(4, "Küche"), (5, "Flur"), (6, "")]
        assert plan["blocked"] == [
            {"id": 0, "wall": False, "points": [[0, 0], [9, 0], [9, 9]]}, {"id": 4, "wall": True, "points": [[1, 1], [5, 1]]}]
        assert plan["dock"] == [1, 2] and "SECRET" not in json.dumps(plan)

        # Between two cloud commands it leaves at once, and only its own acknowledgement is held back.
        for name, choice, info, data in (
            *((name, {}, *command) for name, command in COMMANDS.items()),
            ("start", {"passes": 2}, "21005", {"mode": "smartClean", "globalCleanTimes": 2}),
            ("power", {"mode": "max"}, "21022", {"cmd": "max"}),
            ("volume", {"value": 0}, "21024", {"cmd": "setVolume", "value": 0}),
            ("rooms", {"ids": [6, 4], "passes": 2}, "26100", {"cleanid": "SECRET-7", "cmd": "start", "mapId": 0, "mapUrl": ""}),
        ):
            assert robot.page("POST", f"/command/{name}", "same-origin", json.dumps(choice))[0] == 200
            ((kind, ack, body),) = frames(bytearray(injected.pop()))
            sent = decrypt(key, json.loads(body[16:])["data"])
            assert sent["infoType"] == info and sent["sn"] == "SECRET"
            assert sent["data"] == data if name == "rooms" else json.loads(sent["data"]) == data
            assert int.from_bytes(body[:8]) > 7 << 40
            other = frame(ACK, b"ack:1")
            assert relay(True, other + frame(ACK, ack)) == other and "acknowledged" in lines[-1]

        # The robot's question after a room cleaning gets our rooms, even if the cloud has none; any other the cloud's answer.
        def asks(clean_id, answer='{"errno":1,"data":null}'):
            flow = SimpleNamespace(
                request=SimpleNamespace(path="/clean/record/getAreaSetting", get_text=lambda strict: f"sn=SECRET&cleanId={clean_id}"),
                response=SimpleNamespace(status_code=200, text=answer, get_text=lambda strict: answer),
            )
            robot.choose_rooms(flow)
            return json.loads(flow.response.text)

        assert asks("SECRET-6") == {"errno": 1, "data": None}
        answer = asks("SECRET-7")
        setting = json.loads(answer["data"]["areaSetting"])
        assert answer["errno"] == 0 and setting["activeIds"] == [6, 4] and setting["mapId"] == 3 and not setting["autoOrder"]
        assert [r["cleanTimes"] for r in setting["value"]] == [2, 0, 2]
        robot.rooms = *robot.rooms[:2], time.time() - ROOMS_SECONDS - 1
        assert asks("SECRET-7")["errno"] == 1

        # Nothing but the robot's own choices gets through.
        for name, text in (
            ("rooms", "{}"), ("rooms", '{"ids":[]}'), ("rooms", '{"ids":[7]}'), ("rooms", '{"ids":[4,4]}'), ("rooms", '{"ids":["4"]}'),
            ("rooms", '{"ids":[4],"passes":3}'), ("start", '{"passes":true}'), ("start", "[]"), ("start", "{"),
            ("power", '{"mode":"reboot"}'), ("power", '{"mode":[]}'), ("volume", '{"value":11}'), ("volume", '{"value":"3"}'),
        ):
            assert robot.page("POST", f"/command/{name}", "same-origin", text)[0] == 400, (name, text)
        assert not injected

        # A number seen in a capture, and when.
        assert abs((sequence_at(1798733348) - (0x5BF06E6C << 32)) >> 21) < 5000

        # Only the page itself may send commands, and nothing else is served.
        for method, path, site, status in (
            ("POST", "/command/dock", "cross-site", 403),
            ("POST", "/command/dock", "same-site", 403),
            ("POST", "/command/dock", None, 403),
            ("GET", "/command/dock", "same-origin", 404),
            ("POST", "/command/explode", "same-origin", 404),
            ("GET", "/robot.py", "same-origin", 404),
            ("GET", "/../data/state.json", "same-origin", 404),
        ):
            assert robot.page(method, path, site)[0] == status, path
        assert not injected and "Return to dock" in robot.page("GET", "/", None)[2]

        # The robot's own word on its state beats the app's.
        def state():
            return {k: v for k, v in json.loads(robot.page("GET", "/state", None)[2]).items() if k != "remote"}

        # It asks the robot for news, never for the trail, but not at every refresh of the page, and not in the log.
        def asked():
            state()
            if not injected:
                return None
            ((_, ack, body),) = frames(bytearray(injected.pop()))
            assert relay(True, frame(ACK, ack)) == b""
            sent = decrypt(key, json.loads(body[16:])["data"])
            return sent["infoType"], sent["data"]

        logged = len(lines)
        assert robot.page("GET", "/walls", None)[2] == "null"
        assert asked()[0] == "30000" and asked() == ("21015", "") and asked() is None
        assert len(lines) == logged
        assert {k: v for k, v in state().items() if v is not None} == {
            "missing": [], "map": 1, "walls": 0, "trail": 0, "details": 1, "switches": {}, "totals": [None, None, None], "pose": [None] * 3, "speed": [0, 0]}

        # The trail follows the reported positions, goes on after charging, and starts over with a new cleaning.
        def moves(mode, clean_id, seconds, *pos):
            robot.learn({"infoType": 20001, "data": {"mode": mode, "cleanId": clean_id, "cleanTime": seconds, "pos": list(pos)}})
            return robot.trail

        assert moves("charge", "a", 9, 0, 0) == [] and moves("sweep", "b", 0, 1, 1) == [[1, 1]]
        assert moves("sweep", "b", 5, 1, 9) == [[1, 1]] and moves("sweep", "b", 6, 1, 500) == [[1, 1], [1, 500]]
        moves("charge", "b", 6, 1, 1)
        assert lines[-1] == "trail: 2 points"
        first = robot.run
        assert len(moves("sweep", "b", 7, 900, 900)) == 3 and robot.run == first
        assert json.loads(robot.page("GET", "/trail/2", None)[2]) == {"run": first, "points": [[900, 900]]}
        assert moves("backcharge", "c", 8, 5, 5) == [[5, 5]] and moves("sweep", "c", 1, 6, 6) == [[6, 6]] and robot.run == first + 2
        assert moves("sweep", "c", 2, "x", None) == [[6, 6]] and robot.page("GET", "/trail/-1", None)[0] == 404
        # Without a page too it keeps the robot reporting, but only on its way.
        robot.refreshed = 0
        moves("charge", "c", 2, 6, 6)
        assert not injected
        moves("sweep", "c", 2, 6, 6)
        ((_, ack, body),) = frames(bytearray(injected.pop()))
        relay(True, frame(ACK, ack))
        assert decrypt(key, json.loads(body[16:])["data"])["infoType"] == "30000"
        moves("charge", "c", 2, 6, 6)
        grid = {"width": 2, "height": 1, "x_min": -1.5, "y_min": 0, "resolution": 0.05, "map": "A B="}
        robot.learn({"infoType": 20002, "data": grid})
        robot.learn({"infoType": 20002, "data": {**grid, "width": 1 << 40}})
        assert json.loads(robot.page("GET", "/walls", None)[2])["grid"] == "A+B=" and state()["walls"] == 1 and state()["map"] == 1
        robot.refreshed = time.time() + 999

        # A zone: the vendor app's command for one rectangle, with a number that no zone on the map has.
        def zone(corners, passes=1):
            return robot.page("POST", "/command/zone", "same-origin", json.dumps({"zones": [corners], "passes": passes}))[0]

        assert zone([0, 0, 900, 900]) == 400
        robot.learn({"infoType": 20002, "data": {**grid, "width": 100, "height": 100}})
        assert zone([0, 2000, -1000, 500], 2) == 200
        ((_, ack, body),) = frames(bytearray(injected.pop()))
        relay(True, frame(ACK, ack))
        sent = decrypt(key, json.loads(body[16:])["data"])
        batch = json.loads(sent["data"])
        assert sent["infoType"] == "30000" and batch["mainCmds"] == ["21005"] and [c["infoType"] for c in batch["cmds"]] == ["21023", "21005"]
        enabled = batch["cmds"][0]["data"]
        assert enabled["mapId"] == 3 and enabled["cleanId"] == [-2] and enabled["extraAreas"] == [{
            "vertexs": [[0, 500], [-1000, 500], [-1000, 2000], [0, 2000]], "active": "depth", "name": "rect5", "tag": "", "id": 5, "mode": "default"}]
        for odd in (None, [], [0, 0, 1000], [0, 0, 1000, "9"], [0, 0, 1000, 1e3], [0, 0, 1000, 299], [0, 0, 9000, 1000], [0, -9, 1000, 1000]):
            assert zone(odd) == 400, odd
        assert robot.page("POST", "/command/zone", "same-origin", '{"zones":[]}')[0] == 400
        assert [a["id"] for a in robot.zone_cleaning([[0, 0, 500, 500], [0, 0, 400, 400]], 1)["cmds"][0]["data"]["extraAreas"]] == [5, 6]

        # No-go zones: the robot takes only the whole list, so a change must carry the others along, and never the last zone.
        def forbid(**choice):
            return [(a["id"], a["active"], a["vertexs"]) for a in robot.command_for("forbid", choice)[1]["cmds"][0]["data"]["value"]]

        old = [(0, "forbid", [[0, 0], [9, 0], [9, 9]]), (4, "line", [[1, 1], [5, 1]])]
        box = [[500, 0], [0, 0], [0, 400], [500, 400]]
        assert forbid(zones=[[0, 0, 500, 400]], walls=[[900, 0, 0, 0]]) == [*old, (5, "forbid", box), (6, "line", [[900, 0], [0, 0]])]
        assert forbid(remove=0) == old[1:] and forbid(remove=4) == old[:1]
        sent = robot.command_for("forbid", {"remove": 0})[1]
        assert sent["cmds"][1]["data"] == {"mapId": 3, "cleanId": [4, -1], "extraAreas": []} and sent["mainCmds"] == [""]
        assert robot.forbidden()[1]["vertexs"][2] == [0, 0]
        for choice in ({}, {"remove": 1}, {"remove": None}, {"zones": [[0, 0, 9, 9]]}, {"walls": [[0, 0, 100, 0]]}, {"zones": [[0, 0, 500, 500]] * 11}):
            assert robot.page("POST", "/command/forbid", "same-origin", json.dumps(choice))[0] == 400, choice
        robot.map_seen -= MAP_FRESH + 1
        assert robot.page("POST", "/command/forbid", "same-origin", '{"remove":0}')[0] == 400
        robot.map_seen = time.time()

        # Switches and worn parts: only these, since the same command can delete the map.
        assert robot.command_for("switch", {"name": "led", "on": False}) == ("21024", {"cmd": "setledswitch", "value": 0})
        assert robot.command_for("reset", {"part": "filter"}) == ("21016", {"filter": 0})
        for name, choice in (("switch", {"name": "cancleMap", "on": True}), ("switch", {"name": "led", "on": 1}), ("reset", {"part": "mapId"})):
            assert robot.page("POST", f"/command/{name}", "same-origin", json.dumps(choice))[0] == 400
        assert not injected

        # Cutting and joining rooms, with an L-shaped one and a border that is only partly shared.
        ell = [[0, 0], [2000, 0], [2000, 1000], [1000, 1000], [1000, 2000], [0, 2000]]
        a, b = split_ring(ell, [1010, -50, 1010, 1050])
        assert sorted(abs(doubled_area(p)) for p in (a, b)) == [1_980_000, 4_020_000]
        low, high = split_ring(ell, [-50, 1500, 1050, 1500])
        assert abs(doubled_area(low)) + abs(doubled_area(high)) == abs(doubled_area(ell))
        for line in ([1000, -50, 1000, 500], [-50, -50, -50, 3000], [-50, 10, 2050, 10]):
            try:
                split_ring(ell, line)
                raise AssertionError(line)
            except ValueError:
                pass
        for one, two in ((a, b), (b, a[::-1]), (low, high), (ell, [[2000, 200], [2500, 200], [2500, 700], [2000, 700]])):
            assert abs(doubled_area(merge_rings(one, two))) == abs(doubled_area(one)) + abs(doubled_area(two))
        for apart in ([[3000, 0], [4000, 0], [4000, 1000]], [[2000, 1000], [3000, 1000], [3000, 2000], [2000, 2000]]):
            try:
                merge_rings(ell, apart)
                raise AssertionError(apart)
            except ValueError:
                pass

        # An edit sends all rooms, changes only the chosen one, and can be taken back.
        plain = robot.map["smartArea"]["value"]
        edit = robot.command_for("room", {"ids": [6], "name": " Büro ", "power": "quiet"})
        assert edit == ("26100", {"cleanid": "SECRET-7", "cmd": "", "mapId": 3, "mapUrl": ""})
        setting = robot.rooms[1]
        assert setting["value"][:2] == plain[:2] and room_name(setting["value"][2]["name"]) == "Büro" and setting["value"][2]["windMode"] == "quiet"
        assert setting["activeIds"] == [] and state()["undo"] == "rooms"
        injected.clear()
        robot.command_for("undo", {})
        assert robot.rooms[1]["value"] == plain and robot.before is None
        for name, choice in (("room", {"ids": [6], "name": ""}), ("room", {"ids": [7], "name": "x"}), ("room", {"ids": [6], "power": "x"}), ("split", {"ids": [6]}),
                             ("split", {"ids": [6], "line": [0, 0, 0, 400]}), ("merge", {"ids": [6]}), ("merge", {"ids": [6, 6]}), ("undo", {}), ("quiet", {"on": True})):
            assert robot.page("POST", f"/command/{name}", "same-origin", json.dumps(choice))[0] == 400, (name, choice)
        mode, robot.mode = robot.mode, "sweep"
        assert robot.page("POST", "/command/room", "same-origin", '{"ids": [6], "name": "x"}')[0] == 400
        robot.mode = mode
        robot.command_for("forbid", {"remove": 0})
        info, back = robot.command_for("undo", {})
        assert info == "30000" and [a["id"] for a in back["cmds"][0]["data"]["value"]] == [0, 4]
        assert [len(a["vertexs"]) for a in back["cmds"][0]["data"]["value"] if a["active"] == "line"] == [2]

        # Hidden rooms are gone from the page only, also after a restart; a room in a schedule and the last one stay.
        hide = lambda name, choice: robot.page("POST", f"/command/{name}", "same-origin", json.dumps(choice))  # noqa: E731
        shown = lambda robot: [r["id"] for r in robot.floor_plan()["rooms"]]  # noqa: E731
        kept_schedules, robot.schedules, version = robot.schedules, [{"ids": [4]}, {"ids": None}], robot.map_version
        injected.clear()
        assert hide("hide", {"ids": [6]})[0] == 200 and shown(robot) == [4, 5] and len(robot.floor_plan()["hidden"]) == 1
        assert robot.map_version == version + 1 and not injected and len(robot.known_rooms()) == 3
        for ids in ([4], [6], [99], [], None, ["5"], [[5]]):
            assert hide("hide", {"ids": ids})[0] == 400, ids
        robot.schedules = []
        assert hide("hide", {"ids": [4, 5]})[0] == 400 and robot.hidden == ["3:6"]
        again = Robot(robot.path)
        assert again.hidden == ["3:6"]
        robot.hidden.append("9:6")
        assert hide("unhide", {})[0] == 200 and shown(robot) == [4, 5, 6] and robot.hidden == ["9:6"]
        robot.hidden, robot.schedules = [], kept_schedules

        # The robot's own map backups: kept, loaded only from the dock, and nothing cleans until the no-go zones are back.
        names = ("map", "map_seen", "walls", "before", "maps", "mode", "refreshed", "walls_version", "loading", "offer", "asked", "refused")
        before = {name: getattr(robot, name) for name in names}
        tell = lambda name, **choice: robot.page("POST", f"/command/{name}", "same-origin", json.dumps(choice))  # noqa: E731
        press = lambda name, **choice: tell(name, **choice)[0]  # noqa: E731

        def backup(number, smart, extra=b"", md5=None):
            content = gzip.compress(b"\4\0\0\0\xff{" + json.dumps({"activeIds": [1], "mapId": number, "value": smart["value"]}).encode() + b"\0\xff" + extra, mtime=0)
            fields = {b"sn": b"SECRET", b"backupMap": content, b"cleanId": b"SECRET-7-backup", b"backupMapMd5": md5 or hashlib.md5(content).hexdigest().encode()}
            return content, b"".join(b'--B\r\nContent-Disposition: form-data; name="' + k + b'"\r\n\r\n' + v + b"\r\n" for k, v in fields.items()) + b"--B--\r\n"

        def uploaded(body):
            robot.response(SimpleNamespace(
                client_conn=SimpleNamespace(sockname=("", UPLOAD_PORTS[0])),
                request=SimpleNamespace(host="h", method="POST", path=BACKUP_PATH, headers={"content-type": "multipart/form-data; boundary=B"}, raw_content=body),
                response=SimpleNamespace(status_code=200, headers={}, raw_content=b"{}"),
            ))

        smart, area, number = robot.map["smartArea"], robot.map["area"], robot.map["mapId"]
        report = lambda **other: robot.learn_map({"mapId": number, "cleanId": "SECRET-7", "smartArea": smart, "area": area, **other})  # noqa: E731
        robot.maps, robot.mode, robot.loading = [], "charge", None
        report()
        zones = robot.own_zones()
        assert zones and tell("rebuild")[0] == 400
        for body in (b"", b"x" * 99, backup(number, smart, md5=b"0" * 32)[1], backup(number, smart)[1][:-60]):
            uploaded(body)
        assert robot.maps == []
        content, body = backup(number, smart)
        uploaded(body)
        uploaded(body)
        assert len(robot.maps) == 1 and robot.maps[0]["zones"] == zones and Robot(robot.path).maps == robot.maps
        assert os.stat(robot.maps_path()).st_mode & 0o777 == 0o600 and robot.details()["maps"][0]["zones"] == len(zones)
        # Another floor's backup stays, however many of this one follow. No zones never replace known ones.
        uploaded(backup(99, {"value": smart["value"][:1]})[1])
        for n in range(9):
            uploaded(backup(number, smart, bytes([n]))[1])
        assert len(robot.maps) == MAPS_KEPT and [m["mapId"] for m in robot.maps].count(99) == 1 and robot.maps[0]["zones"] is None
        report(area=[])
        assert robot.maps[-1]["zones"] == zones
        # A backup that was recorded before, without this file.
        os.remove(robot.maps_path())
        assert len(Robot(robot.path).maps) == MAPS_KEPT
        robot.write_maps(robot.maps)

        last = robot.maps[-1]
        robot.mode = "pause"
        assert tell("usemap", id=last["id"])[0] == tell("rebuild")[0] == 400
        robot.mode = "charge"
        injected.clear()
        assert tell("usemap", id="x")[0] == 400 and tell("usemap", id=last["id"]) == (200, "text/plain", "sent") and robot.map is None
        assert state()["loading"] == {"ready": False, "zones": len(zones)} and Robot(robot.path).loading == robot.loading
        info, change = robot.asked, {"cleanId": "SECRET-7-backup", "md5": last["md5"]}
        url = robot.offer[0]
        assert info == "21025" and last["cleanId"] == change["cleanId"]
        # The old map, which may look the same, doesn't count before the download and a moment.
        report(area=[])
        for name, choice in (("start", {}), ("rooms", {"ids": [4]}), ("zone", {"zones": [[0, 0, 500, 500]]}), ("oldzones", {}), ("rebuild", {}), ("usemap", {"id": last["id"]})):
            assert tell(name, **choice)[2] == "the robot is still loading a map", name
        assert hashlib.md5(robot.offered(url)).hexdigest() == change["md5"] and robot.offered("/robot-file/x") is None
        report(area=[])
        assert not robot.loading["ready"]
        robot.loading["fetched"] -= LOADING_SECONDS + 1
        report(mapId=77, smartArea={"value": []}, area=[])
        assert not robot.loading["ready"]
        report(mapId=77, area=[])
        assert robot.loading["ready"] and "no-go zones back" in tell("start")[2]
        robot.asked = None
        info, back = robot.command_for("oldzones", {})
        assert info == "30000" and back["cmds"][0]["data"] == {"mapId": 77, "value": zones}
        robot.outgoing = None
        # Only the robot's own report of them counts, not that they were sent.
        assert tell("oldzones")[0] == 200 and tell("start")[0] == 400
        report(mapId=77)
        assert robot.loading is None and tell("oldzones")[0] == 400
        assert robot.command_for("start", {})[0] == "21005"
        # A refusal, or a robot that keeps its map, ends the waiting. So does a backup without zones, once it is loaded.
        for end in ("refused", "kept", "none"):
            robot.outgoing, robot.loading = None, None
            report()
            robot.maps = [{**m, "zones": [] if end == "none" else m["zones"]} for m in robot.maps]
            assert tell("usemap", id=last["id"])[0] == 200, end
            if end == "refused":
                robot.report("/clean/cmd/response", "data=" + json.dumps({"infoType": 21025, "data": {"code": -3}}))
            else:
                robot.loading.update({"at": 0} if end == "kept" else {"fetched": time.time() - LOADING_SECONDS - 1})
                report(area=[])
            assert robot.loading is None, end
        robot.offer = (*robot.offer[:2], time.time() - FILE_SECONDS)
        assert robot.offered(robot.offer[0]) is None
        assert tell("dropmap", id=last["id"])[0] == 200 and tell("dropmap", id=last["id"])[0] == 400
        report()
        assert robot.command_for("rebuild", {}) == ("21024", {"cmd": "cancleMap", "value": 0})
        path, robot.path = robot.path, "/nowhere/state.json"
        kept = robot.maps
        uploaded(backup(number, smart, b"new")[1])
        assert robot.maps == kept
        robot.path, robot.outgoing = path, None
        for name, value in before.items():
            setattr(robot, name, value)

        # Voice packages: what the vendor app installs can be installed again, and an update replaces the older one.
        entry = {"cmd": "downloadAndApply", "id": "7", "downUrl": "http://example.com/v", "md5sum": "a" * 32, "size": 5, "lang": "de"}
        for odd in ({"downUrl": "file:///etc/passwd"}, {"md5sum": "../x"}, {"size": "5"}):
            robot.learn_voice({**entry, **odd})
        assert robot.voices == []
        relay(False, command_frame(key, 8 << 40, b"ack:2", {"infoType": VOICE, "data": json.dumps({**entry, "md5sum": "b" * 32}), "sn": "SECRET"}))
        robot.learn_voice(entry)
        robot.report("/clean/cmd/response", 'data={"infoType":21027,"data":{"curVoicePackage":"7","voicePackageList":[{"id":"7","state":"saved"}]}}')
        assert robot.details()["voice"] == "7" and lines[-1].endswith("uses 7, has 7 saved")
        assert [(v["id"], v["md5"]) for v in robot.details()["voices"]] == [("7", "a" * 32)] and "example.com" not in json.dumps(robot.details())
        assert robot.command_for("voice", {"md5": "a" * 32}) == (VOICE, entry)
        robot.report("/clean/dev/event", 'data={"infoType":21027,"data":{"cmd":"apply","error":0,"id":"8"}}')
        assert robot.details()["voice"] == "8" and robot.details()["voiceError"] is None
        assert Robot(robot.path).voice == "8"
        robot.report("/clean/cmd/response", 'data={"infoType":21027,"data":{"cmd":"downloadAndApply","error":5,"id":"9"}}')
        assert robot.details()["voiceError"] == 5
        version = robot.details_version
        for _ in range(2):
            robot.report("/clean/dev/event", 'data={"infoType":21027,"data":{"cmd":"process","error":0,"id":"9","process":44}}')
        assert robot.details()["voiceLoading"] == ("9", 44) and robot.details_version == version + 1
        robot.report("/clean/dev/event", 'data={"infoType":21027,"data":{"cmd":"apply","error":8,"id":"9"}}')
        assert robot.details()["voiceLoading"] is None
        assert robot.details()["voice"] == "8" and robot.details()["voiceError"] == 8
        asyncio.run(own_voice_demo(robot, press))
        assert press("voice", md5="x") == 400 and press("dropvoice", md5="a" * 32) == 200 and robot.voices == []

        asyncio.run(remote_demo(robot, press, injected, lines, lambda: relay(True, frame(ACK, b"x"))))

        # Quiet hours keep the vendor app's timers.
        timer = {"active": True, "unlock": True, "startTime": 1, "odd": [1]}
        robot.learn({"infoType": 21002, "data": {"timeZone": 1.0, "value": [timer, {"active": False, "unlock": False, "startTime": 79200, "endTime": 28800}]}})
        assert robot.quiet_hours() == {"on": False, "start": "22:00", "end": "08:00", "timers": 1}
        saved = robot.command_for("quiet", {"on": True, "start": "21:30", "end": "07:00"})[1]
        assert saved["value"] == [timer, {"active": False, "unlock": True, "startTime": 77400, "endTime": 25200}] and saved["timeZone"] == 1.0
        assert not injected

        def own(command, /, **choice):
            return robot.page("POST", f"/command/{command}", "same-origin", json.dumps(choice))[0]


        # Schedules: on their days, up to five minutes late, once a day, not while it is busy.
        for choice in ({"time": "25:00", "days": [0]}, {"time": "09:00", "days": []}, {"time": "09:00", "days": [7]}, {"time": "09:00", "days": [0], "ids": [99]}):
            assert own("schedule", **choice) == 400, choice
        assert own("schedule", time="09:00", days=[0, 2], ids=[6, 4], passes=2) == 200
        assert own("schedule", time="09:00", days=[2, 0], ids=[6, 4], passes=2) == 400
        entry = robot.schedules[0]
        entry["last"] = None
        monday = datetime.datetime(2027, 1, 4, 9, 0)

        def starts(minutes, mode="charge"):
            robot.mode = mode
            robot.tick(monday + datetime.timedelta(minutes=minutes))
            if not injected:
                return None
            ((_, ack, body),) = frames(bytearray(injected.pop()))
            relay(True, frame(ACK, ack))
            return decrypt(key, json.loads(body[16:])["data"])["infoType"]

        assert starts(-1) is None and starts(LATE) is None and starts(24 * 60) is None
        robot.refreshed = 0
        assert starts(0) == "30000" and starts(1) == "26100" and robot.rooms[1]["activeIds"] == [6, 4] and starts(2) is None
        assert starts(2 * 24 * 60, "sweep") is None and starts(2 * 24 * 60 + 1) is None and starts(7 * 24 * 60) == "26100"
        assert [s["time"] for s in json.loads(robot.page("GET", "/details", None)[2])["schedules"]] == ["09:00"]
        assert Robot(robot.path).schedules == robot.schedules
        assert own("unschedule", id=1) == 200 and not robot.schedules and own("unschedule", id=1) == 400

        # What it reports about itself. The same cleaning is listed once, even with charging in between.
        robot.learn({"infoType": 21015, "data": {"filter": 3600, "sensors": 0, "junk": "x"}})
        robot.learn({"infoType": 20003, "data": {"level": 1, "code": 0, "msg": {"code": -2406, "message": "x"}}})
        robot.history, robot.run = [], 77
        for seconds in (60, 90):
            robot.log_cleaning({"cleanArea": 2, "cleanTime": seconds, "lastSubMode": "area"})
        told = json.loads(robot.page("GET", "/details", None)[2])
        assert told["parts"] == {"filter": 3600, "sensors": 0} and told["messages"][0]["code"] == -2406
        assert [(h["seconds"], h["kind"]) for h in told["history"]] == [(90, "area")]
        for packed in (bytes, zlib.compress, base64.b64encode):
            robot.trail = []
            robot.learn_record({"sn": b"SECRET", "datafile": packed(b'{"posArray":[[1,2],[3,4],[5,6]],"name":"SECRET"}')})
            assert robot.trail == [[1, 2], [3, 4], [5, 6]] and robot.history[-1]["run"] == robot.run, packed
        robot.learn_record({"datafile": b"\x00junk"})
        binary = b"\x1f\r\n\n--B\r\n"
        form = b'--B\r\nContent-Disposition: form-data; name="sn"\r\n\r\nX\r\n--B\r\nContent-Disposition: form-data; name="datafile"; filename="a"\r\n\r\n'
        assert form_fields(form + binary + b"\r\n--B--\r\n", b"B") == {"sn": b"X", "datafile": binary}
        robot.trail = []

        robot.refreshed = robot.parts_asked = time.time() + 999
        robot.asked, robot.asked_parts = "30000", {"21023", "21005"}
        # The answer to our refresh is a batch too, and not the zone's.
        for answer, asked_still, refused in (
            ({"cmds": [{"infoType": 20001, "data": {"mode": "charge"}}]}, True, None),
            ({"cmds": [{"infoType": 21023, "data": {}}, {"infoType": 21005, "data": {"code": -3}}]}, False, -3),
        ):
            robot.report("/clean/cmd/response", "data=" + json.dumps({"infoType": 30000, "data": answer}))
            assert (robot.asked == "30000", robot.refused) == (asked_still, refused)
        robot.status, robot.mode, robot.own_report, robot.refused = {}, None, False, None
        robot.set_mode("charge", False)
        robot.report("/clean/dev/event", 'sn=SECRET&data={"infoType":"20001","data":"{\\"mode\\":\\"sweep\\"}"}')
        robot.set_mode("charge", False)
        assert state()["mode"] == "sweep"
        status = {"mode": "pause", "elec": 80, "vol": 3, "workNoisy": "auto", "pos": [7, 8], "errorState": [0], "cleanArea": 2, "cleanTime": 90}
        batch = {"infoType": 30000, "data": {"cmds": [None, {"infoType": 20001, "data": status}]}}
        robot.report("/clean/cmd/response", "data=" + json.dumps(batch))
        assert {**state(), "age": 0, "map": 0, "details": 0} == {
            "loading": None, "undo": None, "details": 0, "switches": {}, "totals": [None, None, None],
            "mode": "pause", "age": 0, "refused": None, "missing": [], "battery": 80, "area": 2, "seconds": 90,
            "power": "auto", "volume": 3, "error": None, "pose": [7, 8, None], "speed": [0, 0], "map": 0, "walls": 2, "run": robot.run, "trail": len(robot.trail),
        }
        robot.report("/clean/dev/event", 'data={"infoType":20001,"data":{"mode":"sweep","errorState":[12]}}')
        assert state()["error"] == 12
        robot.outline_areas("sn=SECRET&cleanid=SECRET-1", '{"errno":0,"data":{"area":"[{\\"id\\":4,\\"name\\":\\"SECRET\\"}]"}}')
        assert "cleanid" in lines[-1] and "id" in lines[-1] and "4" in lines[-1]
        robot.outline_areas("", "<html>")
        assert "not readable" in lines[-1]
        # A map report's areas have a mode too; the robot sends infoType as a number and data as an object.
        robot.report("/clean/dev/event", 'data={"infoType":20002,"data":{"area":[{"mode":"default"}]}}')
        assert state()["mode"] == "sweep"
        robot.send("start", *robot.command_for("start", {}))
        injected.clear()
        robot.report("/clean/cmd/response", 'data={"infoType":21011,"data":{"code":-1}}')
        assert state()["refused"] is None
        robot.report("/clean/cmd/response", 'data={"infoType":21005,"data":{"code":-3}}')
        assert state()["refused"] == -3 and "refused, code -3" in lines[-1]
        robot.send("dock", *COMMANDS["dock"])
        injected.clear()
        robot.report("/clean/cmd/response", 'data={"infoType":21012,"data":{"code":0}}')
        assert state()["refused"] is None and "done" in lines[-1]
        for odd in ("", "data=", "data=[1]", "data=null", "junk"):
            robot.report("/clean/dev/event", odd)
        assert state()["mode"] == "sweep" and not re.search("SECRET", " ".join(lines))

        # In the middle of one it waits for the end.
        relay(False, command[:50])
        assert robot.send("dock", *COMMANDS["dock"]) and injected.pop() == b"" and robot.outgoing
        rest = relay(False, command[50:])
        assert rest.startswith(command[50:]) and len(frames(bytearray(command[:50] + rest))) == 2 and not robot.outgoing

        robot.key = "another key 1234"
        assert relay(False, command) == command and "not readable" in lines[-1]
        relay(False, b"junk junk")
        assert not robot.send("dock", *COMMANDS["dock"]) and "missing: connection to the robot" in lines[-1]


async def own_voice_demo(robot, press):
    global download
    buffer, real, kept = io.BytesIO(), download, robot.voices
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cat.tar.gz"), "rb") as f:
        own = f.read()
    sounds = sounds_in(own)
    names = ["./._Q045.mp3", "./other.mp3", *(f"./{name}" for name in sounds)]
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name in names:
            member = tarfile.TarInfo(name)
            member.size = 3
            tar.addfile(member, io.BytesIO(b"old"))
    files = {"http://example.com/v": buffer.getvalue(), OWN_SOUNDS: own}
    assert "Q045.mp3" in sounds
    assert press("ownvoice", id=OWN_VOICE) == 400 and robot.details()["ownVoices"] == []
    robot.voices = [{"md5": "0" * 32, "size": 5, "url": "http://example.com/v", "id": OWN_BASE, "lang": "en_us", "at": 1}]
    sent, robot.send = [], lambda *command: sent.append(command) or True
    state = lambda: [v["state"] for v in robot.details()["ownVoices"]]  # noqa: E731
    try:
        download = files.__getitem__
        # A package that isn't the vendor's never reaches the robot.
        assert press("ownvoice", id=OWN_VOICE) == 200 and state() == ["preparing"]
        await robot.building
        assert state() == ["failed"] and not sent
        robot.voices[0]["md5"] = hashlib.md5(files["http://example.com/v"]).hexdigest()
        assert press("ownvoice", id=OWN_VOICE) == press("ownvoice", id=OWN_VOICE) == 200
        await robot.building
        name, info, data = sent.pop()
        content = robot.offered(data["downUrl"].removeprefix(PLAIN_ORIGIN))
        assert (name, info, data["id"], data["size"]) == ("ownvoice", VOICE, OWN_VOICE, len(content)) and hashlib.md5(content).hexdigest() == data["md5sum"]
        with tarfile.open(fileobj=io.BytesIO(content)) as tar:
            assert [(m.name, tar.extractfile(m).read()) for m in tar] == [(name, sounds.get(name[2:], b"old")) for name in names]
        try:
            replaced(files["http://example.com/v"], {"Q999.mp3": b"x"})
            raise AssertionError
        except ValueError:
            pass
        # Built once: the next time it is sent at once, and only on the dock.
        download = None
        assert press("ownvoice", id=OWN_VOICE) == 200 and sent.pop()[2]["md5sum"] == data["md5sum"] and state() == ["ready"]
        mode, robot.mode = robot.mode, "sweep"
        assert press("ownvoice", id=OWN_VOICE) == 400 and not sent
        robot.mode = mode
        # An uploaded voice: nothing but sounds gets in, and it stands beside the first one.
        def pack(name, content=b"ID3 new", kind=tarfile.REGTYPE, size=None):
            packed = io.BytesIO()
            with tarfile.open(fileobj=packed, mode="w:gz") as tar:
                member = tarfile.TarInfo(name)
                member.size, member.type = len(content) if size is None else size, kind
                tar.addfile(member, io.BytesIO(content + bytes((size or 0) - len(content) if size else 0)))
            return packed.getvalue()

        good = pack("./Q045.mp3")
        for bad in (b"", b"x", good[:-9], good + good, pack("../Q045.mp3"), pack("Q045.sh"), pack("Q045.mp3", b"<html>"), pack("Q045.mp3", b"", tarfile.SYMTYPE), pack("Q045.mp3", size=PACKAGE_MAX + 1)):
            assert robot.upload("same-origin", "Ada", bad)[0] == 400
        assert robot.upload("cross-site", "Ada", good)[0] == 403 and robot.upload("same-origin", " ../ ", good)[0] == 400 and not robot.own
        assert robot.upload("same-origin", " Ada L. ", good)[0] == 200 and Robot(robot.path).own == robot.own
        assert robot.details()["ownVoices"][1] == {"id": "kehooadal", "title": "Ada L.", "state": "new"}
        download = files.__getitem__
        assert press("ownvoice", id="kehooadal") == 200 and state() == ["ready", "preparing"]
        await robot.building
        data = sent.pop()[2]
        assert data["id"] == "kehooadal" and state() == ["ready", "ready"] and sounds_in(robot.offered(data["downUrl"].removeprefix(PLAIN_ORIGIN)))["Q045.mp3"] == b"ID3 new"
        # The same name replaces it, and then it is built again.
        assert robot.upload("same-origin", "ada l", pack("Q045.mp3", b"ID3 newer"))[0] == 200 and state() == ["ready", "new"] and len(robot.own) == 1
        assert press("dropvoice", id=OWN_VOICE) == 400 and press("dropvoice", id="kehooadal") == 200 and state() == ["ready"]
        assert not glob.glob(os.path.join(os.path.dirname(robot.path), "own-*")) and press("ownvoice", id="kehooadal") == 400
        for n in range(OWN_KEPT):
            assert robot.upload("same-origin", f"voice {n}", good)[0] == 200
        assert robot.upload("same-origin", "one more", good)[0] == 400
        for v in robot.own:
            assert press("dropvoice", id=v["id"]) == 200
    finally:
        download = real
        del robot.send
        robot.voices = kept


async def remote_demo(robot, press, injected, lines, settle):
    """Drives an invented robot on this machine: one that stops without packets, and one that doesn't."""
    seen, place, speed, brakes, last, silent, inside = [], [0.0, 0.0], [0.0, 0.0], [True], [0.0], [False], ["charge"]
    loop = asyncio.get_running_loop()

    class Wheels(asyncio.DatagramProtocol):
        def datagram_received(self, data, sender):
            if len(data) > PACKET_MAX:
                return
            message = json.loads(data)["data"]
            seen.append(message)
            drive()
            if message["ctrlCode"] == 4000:
                inside[0] = "pause"
            elif message["ctrlCode"] == 3013:
                speed[0], speed[1], last[0] = message["ctrlParams"]["speedV"], message["ctrlParams"]["speedW"], loop.time()

    def drive():
        # Without packets it stops after half a second, if it has brakes.
        if brakes[0] and loop.time() - last[0] > 0.5:
            speed[0] = 0.0
        place[0] += speed[0] * 1000 * (loop.time() - moved[0])
        moved[0] = loop.time()

    async def reports():
        while True:
            await asyncio.sleep(0.1)
            drive()
            if not silent[0]:
                robot.learn({"infoType": 20001, "data": {"mode": inside[0], "pos": [round(n) for n in place]}})

    moved = [loop.time()]
    transport, _ = await loop.create_datagram_endpoint(Wheels, local_addr=("127.0.0.1", 0))
    port = transport.get_extra_info("sockname")[1]
    real, globals()["ROBOT"] = ROBOT, "127.0.0.1"
    Remote.__init__.__defaults__ = ("127.0.0.1",)

    def opens(what, mode, **answer):
        robot.mode = inside[0] = mode
        status, _, text = robot.page("POST", "/command/remote", "same-origin", json.dumps({"what": what}))
        if status == 200:
            inside[0] = REMOTE_MODE
            robot.report("/clean/cmd/response", "data=" + json.dumps({"infoType": 21026, "data": {"protocol": "udp", "ip": "127.0.0.1", "port": port, **answer}}))
        return status, text

    async def done():
        await robot.driving["task"]
        # The last packets are still on their way.
        await asyncio.sleep(0.05)
        return robot.drive_result["text"]

    reporting = loop.create_task(reports())
    try:
        # The pad stays locked until both tests have passed, in this order.
        assert opens("drive", "pause")[0] == opens("brake", "pause")[0] == opens("connection", "sweep")[0] == 400
        assert opens("connection", "charge", ip="192.168.178.1")[0] == 200 and robot.driving is None and not seen
        assert opens("connection", "charge")[0] == 200 and await done() == "connected"
        assert all(m["ctrlCode"] == 4000 or m["ctrlParams"] == {"speedV": 0, "speedW": 0} for m in seen)
        await asyncio.sleep(0.05)
        assert [m["ctrlCode"] for m in seen[-4:]] == [3013, 4000, 4000, 4000] and robot.driving is None
        assert opens("brake", "charge")[0] == 400
        # No report: then it gets no speed at all.
        silent[0], globals()["REPORT_SECONDS"] = True, 1
        del seen[:]
        assert opens("brake", "pause")[0] == 200 and await done() == "the robot reported no position"
        assert all(m["ctrlCode"] == 4000 or m["ctrlParams"] == {"speedV": 0, "speedW": 0} for m in seen)
        silent[0], globals()["REPORT_SECONDS"], brakes[0] = False, 10, False
        assert opens("brake", "pause")[0] == 200 and await done() == "it kept driving" and "brake" not in robot.checks, robot.drive_result
        brakes[0] = True
        assert opens("brake", "pause")[0] == 200 and await done() == "it stops by itself", robot.drive_result
        assert Robot(robot.path).checks == {"connection": port, "brake": True}

        status, text = opens("drive", "pause")
        token = json.loads(text)["token"]
        assert opens("drive", "pause")[0] == 400 and "token" not in json.dumps(robot.state())
        assert press("drive", token="x", x=0, y=1, order=1) == press("drive", token=token, x=0, y=2, order=1) == 400
        assert press("drive", token=token, x=0, y=1, order=2) == 200
        await asyncio.sleep(0.5)
        assert speed == [0.2, 0]
        # Between two reports it is where the speed should have brought it.
        silent[0], robot.status["pos"], robot.status["phi"] = True, [0, 0], 1571
        await asyncio.sleep(1)
        x, y, angle = robot.pose()
        assert abs(x) < 5 and 150 < y < 250 and angle == 1571, robot.pose()
        silent[0] = False
        # Directions as a finger gives them, in the longest form and late in a session.
        robot.driving["link"].packets = 99999
        assert press("drive", token=token, x=0.7123456789012345, y=-0.7012345678901234, order=3) == 200
        await asyncio.sleep(0.5)
        assert speed == [-0.105, -0.712]
        # Released; then one arrives late.
        assert press("drive", token=token, x=0, y=0, order=5) == press("drive", token=token, x=1, y=-1, order=4) == 200
        await asyncio.sleep(0.5)
        assert speed == [0, 0]
        # The phone is gone.
        assert press("drive", token=token, x=-1, y=-1, order=6) == 200
        await asyncio.sleep(0.5)
        assert speed == [-0.15, 1]
        await asyncio.sleep(DRIVE_TIMEOUT)
        assert speed == [0, 0] and robot.driving
        # Any other command, or the end of the proxy, leaves the mode first.
        del seen[:]
        robot.done()
        await asyncio.sleep(0.3)
        assert [m["ctrlCode"] for m in seen[-3:]] == [4000] * 3 and robot.driving is None
        assert press("drive", token=token, x=0, y=1, order=9) == 400
        # Its answer comes after everybody gave up.
        del seen[:]
        robot.learn_remote({"protocol": "udp", "ip": "127.0.0.1", "port": port})
        await asyncio.sleep(0.05)
        assert [m["ctrlCode"] for m in seen] == [3013, 4000, 4000, 4000] and robot.driving is None
    finally:
        reporting.cancel()
        globals()["ROBOT"], Remote.__init__.__defaults__ = real, (real,)
        transport.close()
        injected.clear()


if __name__ == "__main__":
    demo()
else:
    addons = [Robot()]
