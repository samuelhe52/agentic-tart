"""Connect to the Codex app server in a running Tart guest."""
import json
import os
import shutil
import select
import subprocess
import time
import uuid

TART = shutil.which("tart") or "/opt/homebrew/bin/tart"


def is_guest_app_access(request):
    """Recognize only the runtime's low-risk, app-only consent form."""
    meta = request.get("_meta")
    if not isinstance(meta, dict):
        return False
    params = meta.get("tool_params")
    display = meta.get("tool_params_display")
    return (
        request.get("serverName") == "cua_repl"
        and request.get("mode") == "form"
        and request.get("requestedSchema") == {"type": "object", "properties": {}}
        and meta.get("codex_approval_kind") == "mcp_tool_call"
        and meta.get("connector_id") == "computer-use"
        and meta.get("riskLevel") == "low"
        and isinstance(meta.get("persist"), list) and "session" in meta["persist"]
        and isinstance(params, dict) and set(params) == {"app"}
        and isinstance(params["app"], str) and bool(params["app"].strip())
        and isinstance(display, list) and len(display) == 1
        and isinstance(display[0], dict) and display[0].get("name") == "app"
        and isinstance(display[0].get("value"), str) and bool(display[0]["value"])
        and request.get("message") == f'Allow Computer Use to use "{display[0]["value"]}"?'
    )


class Broker:
    def __init__(self, vm):
        self.next_id = 0
        self.buffer = bytearray()
        self.turn = str(uuid.uuid4())
        self.proc = subprocess.Popen(
            [TART, "exec", "-i", vm, "/bin/sh", "-c",
             'exec /usr/bin/python3 -u "$HOME/.local/share/tart-cua/guest.py"'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.call("initialize", {"clientInfo": {"name": "tart-cua", "version": "1.0.0"}})
            self.send({"method": "initialized"})
            self.thread = self.call("thread/start", {"ephemeral": True})["thread"]["id"]
        except BaseException:
            self.close()
            raise

    def send(self, msg):
        self.proc.stdin.write(json.dumps(msg).encode() + b"\n")
        self.proc.stdin.flush()

    def line(self, deadline):
        while b"\n" not in self.buffer:
            if not select.select([self.proc.stdout], [], [], max(0, deadline - time.monotonic()))[0]:
                raise TimeoutError("The signed app-server did not reply.")
            chunk = os.read(self.proc.stdout.fileno(), 65536)
            if not chunk:
                raise RuntimeError("The signed app-server exited.")
            self.buffer.extend(chunk)
        line, _, self.buffer = self.buffer.partition(b"\n")
        return json.loads(line)

    def call(self, method, params, elicitation=None):
        self.next_id += 1
        request = self.next_id
        self.send({"id": request, "method": method, "params": params})
        deadline = time.monotonic() + 90
        while True:
            reply = self.line(deadline)
            if reply.get("id") == request and not reply.get("method"):
                if "error" in reply:
                    raise RuntimeError(reply["error"]["message"])
                return reply["result"]
            if "id" in reply and reply.get("method") == "mcpServer/elicitation/request":
                answer = elicitation(reply.get("params", {})) if elicitation else {"action": "cancel"}
                self.send({"id": reply["id"], "result": answer})
            elif "id" in reply and "method" in reply:
                self.send({"id": reply["id"], "error": {"code": -32601, "message": "Unsupported request"}})

    def tools(self):
        response = self.call("mcpServerStatus/list", {"threadId": self.thread, "serverName": "cua_repl"})
        for server in response["data"]:
            if server["name"] == "cua_repl":
                if server["tools"]:
                    return [tool for name, tool in server["tools"].items() if name in {"js", "js_reset", "turn_ended"}]
                raise RuntimeError("The signed CUA runtime has no available MCP tools: " + str(server.get("runtimeStatus")))
        raise RuntimeError("The signed CUA runtime did not register.")

    def tool(self, params, elicitation):
        if params["name"] not in {"js", "js_reset", "turn_ended"}:
            raise ValueError("Unknown computer-use tool.")
        return self.call("mcpServer/tool/call", {
            "threadId": self.thread,
            "server": "cua_repl",
            "tool": params["name"],
            "arguments": params.get("arguments", {}),
            "_meta": {"x-codex-turn-metadata": {
                "thread_id": self.thread, "session_id": self.thread, "turn_id": self.turn,
            }},
        }, elicitation)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
