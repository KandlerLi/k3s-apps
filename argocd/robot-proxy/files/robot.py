"""mitmproxy addon between the robot vacuum and its cloud, step 1 of ADR 0043: changes nothing, logs what arrives."""

import json
import time


def say(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def push_key(body):
    """The command key from a registration answer, or None."""
    try:
        return json.loads(body)["data"]["pushKey"] or None
    except (ValueError, KeyError, TypeError):
        return None


class Robot:
    key = None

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
            state = "missing" if key is None else "unchanged" if key == self.key else "new"
            self.key = key or self.key
            say(f"registration: key {state}")
        elif path.startswith("/list/get"):
            servers = flow.response.get_text(strict=False).split()
            say(f"push servers: {len(servers)}, with port: {sum(':' in s for s in servers)}")

    def error(self, flow):
        say(f"{flow.request.host}: {flow.error.msg}")

    def tls_failed_client(self, data):
        say(f"robot refused the TLS handshake: {data.conn.error}")

    def server_connect_error(self, data):
        say(f"cloud unreachable: {data.server.address[0]}: {data.server.error}")


addons = [Robot()]

if __name__ == "__main__":
    assert push_key('{"errno": 0, "data": {"pushKey": "k"}}') == "k"
    assert push_key('{"errno": 1, "data": null}') is None
    assert push_key("<html>") is None
