#!/usr/bin/python3
"""Print the guest runtime configuration from the host's bundled CUA manifest."""
import json
import os
from pathlib import Path
import plistlib

# Transfer only bundled runtime settings. Guest paths are set inside the VM.
SETTINGS = """
NODE_REPL_NATIVE_PIPE_CONNECT_TIMEOUT_MS NODE_REPL_NODE_MODULE_DIRS NODE_REPL_NODE_PATH
BROWSER_USE_AVAILABLE_BACKENDS BROWSER_USE_TINYSKY_ENABLED BROWSER_USE_CODEX_APP_BUILD_FLAVOR
BROWSER_USE_CODEX_APP_VERSION NODE_REPL_TRUSTED_SERVICES CODEX_CLI_PATH NODE_REPL_LAZY_TRUSTED_WORKER
NODE_REPL_INSTRUCTIONS_USE_CASE_COMPUTER_USE SKY_ENABLE_AUDIO NODE_REPL_ENABLE_AUDIO
SKY_AUDIO_MODEL_ALLOWLIST CUA_REPL_CONFIRMATION_POLICY_CONFIG CUA_REPL_OMIT_CONFIRMATION_POLICY
NODE_REPL_UNTRUSTED_ENV_ALLOWLIST NODE_REPL_JS_BANNER NODE_REPL_TOOL_OVERRIDES
""".split()


def runtime():
    info = Path("/Applications/ChatGPT.app/Contents/Info.plist")
    if not info.exists():
        raise SystemExit("Install ChatGPT in /Applications first.")
    version = plistlib.loads(info.read_bytes())["CFBundleShortVersionString"]
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    manifest = home / "plugins/cache/openai-bundled/unified-computer-use" / version / ".mcp.json"
    if not manifest.exists():
        raise SystemExit(f"Enable Computer Use on the host first. Missing {manifest}")
    server = json.loads(manifest.read_text())["mcpServers"]["cua_repl"]
    env = server["env"]
    if "computer" not in env["CUA_REPL_ENABLED_SURFACES"].split(","):
        raise SystemExit("Enable Computer Use on the host first.")
    return json.dumps({"command": server["command"], "args": server["args"],
                       "env": {k: env[k] for k in SETTINGS if k in env}})


if __name__ == "__main__":
    print(runtime())
