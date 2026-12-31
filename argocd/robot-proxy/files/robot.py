"""mitmproxy addon between the robot vacuum and its cloud, ADR 0043: relays the push channel, logs its commands.

Test for step 3: SIGUSR1 sends the robot to its dock with made-up IDs, SIGUSR2 with the app's last session ID.
"""

import asyncio
import base64
import ipaddress
import json
import os
import re
import secrets
import signal
import time
import uuid

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7

STATE = "/data/state.json"
PUSH_PORT = 8445
# The address the robot already reaches this proxy by; it refuses private ones.
PUSH_ADDRESS = "203.0.113.10:443"
PING, PONG, COMMAND, ACK = 0, 1, 3, 4
PRODUCT = 60008
# The app asks for the map every second or two while it is open.
MAP_POLL = "21011"
# 21006 with mode "backcharge" only reports the state: it follows while the robot is already on its way.
DOCK = "21012"
MAX_FRAME = 1 << 20


def say(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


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


class Robot:
    def __init__(self, state=STATE):
        self.path, self.key, self.servers, self.sn = state, None, [], None
        # The app's last session ID and the cloud's last sequence number: memory only.
        self.usid, self.sequence = None, 0
        # The open push channel, and our own command: its frame, its acknowledgement, when it left.
        self.push, self.outgoing, self.ack, self.sent = None, None, None, 0
        try:
            with open(state) as f:
                saved = json.load(f)
            self.key, self.servers, self.sn = saved["key"], saved["servers"], saved.get("sn")
            say(f"state loaded: key {'present' if self.key else 'missing'}, push servers: {len(self.servers)}")
        except FileNotFoundError:
            say("state: none yet")
        except (OSError, ValueError, KeyError) as e:
            say(f"state unreadable: {type(e).__name__}")

    def save(self):
        try:
            fd = os.open(self.path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as f:
                json.dump({"key": self.key, "servers": self.servers, "sn": self.sn}, f)
            os.replace(self.path + ".new", self.path)
        except OSError as e:
            say(f"state not saved: {type(e).__name__}")

    def tls_clienthello(self, data):
        # The tcp listeners serve the vendor app; without this mitmproxy decrypts them too.
        if data.context.client.proxy_mode.scheme == "tcp":
            data.ignore_connection = True

    def response(self, flow):
        # Paths only: queries and bodies carry the robot's identifiers.
        path = flow.request.path.split("?")[0]
        say(f"{flow.request.method} {flow.request.host}{path} -> {flow.response.status_code}")
        if path == "/clean/dev/register":
            key = push_key(flow.response.get_text(strict=False))
            say(f"registration: key {'missing' if key is None else 'unchanged' if key == self.key else 'new'}")
            if key and key != self.key:
                self.key = key
                self.save()
        elif path.startswith("/list/get"):
            self.redirect_push(flow)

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
                elif kind == ACK and self.ack and header == self.ack:
                    say(f"own command: acknowledged after {(time.time() - self.sent) * 1000:.0f} ms")
                    # The cloud never sent this number.
                    message.content = message.content.replace(frame(ACK, header), b"")
                    self.ack = None
        except Exception as e:
            say(f"push channel: stopped reading along: {type(e).__name__}")
            flow.metadata["buffers"] = self.push = None
            return
        if self.outgoing and not message.from_client and not buffers[False]:
            message.content += self.outgoing
            self.left()

    def left(self):
        self.outgoing, self.sent = None, time.time()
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
            self.usid = data.get("extend", {}).get("usid") or self.usid
            if data.get("sn") and data["sn"] != self.sn:
                self.sn = data["sn"]
                self.save()
        except Exception as e:
            say(f"command: not readable, {type(e).__name__}")

    def running(self):
        loop = asyncio.get_running_loop()
        loop.add_signal_handler(signal.SIGUSR1, self.dock, False)
        loop.add_signal_handler(signal.SIGUSR2, self.dock, True)

    def done(self):
        loop = asyncio.get_running_loop()
        loop.remove_signal_handler(signal.SIGUSR1)
        loop.remove_signal_handler(signal.SIGUSR2)

    def dock(self, app_session):
        known = {
            "key": self.key,
            "serial number": self.sn,
            "sequence number": self.sequence,
            "push channel": self.push,
            "app session": self.usid or not app_session,
        }
        missing = [name for name, value in known.items() if not value]
        if missing or self.outgoing:
            say(f"own command: not sent, {'missing: ' + ', '.join(missing) if missing else 'another one is waiting'}")
            return
        say(f"own command: dock, {'app session' if app_session else 'made-up session'}")
        self.ack = f"ack:{secrets.randbelow(90000) + 10000}".encode()
        # The cloud's numbers grow with the clock, so its next command still comes after ours.
        self.sequence += 1
        self.outgoing = command_frame(
            self.key,
            self.sequence,
            self.ack,
            {
                # Text, not an object: the robot acknowledges an object but ignores it.
                "data": json.dumps({"cmd": "start"}, separators=(",", ":")),
                "extend": {"taskid": str(uuid.uuid4()), "usid": self.usid if app_session else secrets.token_hex(16)},
                "infoType": DOCK,
                "sn": self.sn,
            },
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
            self.push = self.outgoing = self.ack = None


def demo():
    import tempfile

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

        def relay(from_client, content):
            flow.messages.append(Message(from_client, content))
            robot.tcp_message(flow)
            return flow.messages[-1].content

        robot.inject = lambda flow, content: injected.append(relay(False, content))
        injected = []
        robot.dock(False)
        assert "missing: key, serial number" in lines[-1] and not injected
        assert relay(False, command) == command and lines[-1] == "command: not readable, no key"

        robot.key, robot.servers = key, ["8.8.8.8"]
        relay(False, command)
        assert "21005" in lines[-1] and "3000" in lines[-1] and not re.search("SECRET|SESSION|123456789", lines[-1])
        assert os.stat(robot.path).st_mode & 0o777 == 0o600
        again = Robot(robot.path)
        assert (again.key, again.servers, again.sn) == (key, ["8.8.8.8"], "SECRET")

        # Between two cloud commands it leaves at once, and only its own acknowledgement is held back.
        for app_session in (False, True):
            robot.dock(app_session)
            ((kind, ack, body),) = frames(bytearray(injected.pop()))
            sent = decrypt(key, json.loads(body[16:])["data"])
            assert sent["infoType"] == DOCK and sent["data"] == '{"cmd":"start"}' and sent["sn"] == "SECRET"
            assert (sent["extend"]["usid"] == "SESSION") == app_session
            assert int.from_bytes(body[:8]) > 7 << 40
            other = frame(ACK, b"ack:1")
            assert relay(True, other + frame(ACK, ack)) == other and "acknowledged" in lines[-1]

        # In the middle of one it waits for the end.
        relay(False, command[:50])
        robot.dock(False)
        assert injected.pop() == b"" and robot.outgoing
        rest = relay(False, command[50:])
        assert rest.startswith(command[50:]) and len(frames(bytearray(command[:50] + rest))) == 2 and not robot.outgoing

        robot.key = "another key 1234"
        assert relay(False, command) == command and "not readable" in lines[-1]
        relay(False, b"junk junk")
        robot.dock(False)
        assert "missing: push channel" in lines[-1]


if __name__ == "__main__":
    demo()
else:
    addons = [Robot()]
