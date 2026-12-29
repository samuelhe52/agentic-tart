"""Launch the signed Computer Use runtime in the logged-in macOS guest."""
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile


def toml(value):
    if isinstance(value, dict):
        return "{ " + ", ".join(json.dumps(k) + " = " + toml(v) for k, v in value.items()) + " }"
    if isinstance(value, list):
        return "[" + ", ".join(toml(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def verify(path):
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict",
                    '-R=anchor apple generic and certificate leaf[subject.OU] = "2DC432GLL2"', path],
                   check=True)


user = output("/usr/bin/id", "-un")
home = Path.home()
if not (output("/usr/sbin/sysctl", "-n", "hw.model").startswith("VirtualMac")
        and output("/bin/launchctl", "managername") == "Aqua"
        and output("/usr/bin/stat", "-f", "%Su", "/dev/console") == user
        and user != "root"):
    sys.exit("Run this through the Tart Guest Agent as the logged-in desktop user.")

config = json.loads(Path(__file__).with_name("runtime.json").read_text())
env = config["env"]
app = Path("/Applications/ChatGPT.app/Contents")
version = env["BROWSER_USE_CODEX_APP_VERSION"]
if not app.exists() or plistlib.loads((app / "Info.plist").read_bytes())["CFBundleShortVersionString"] != version:
    sys.exit(f"Install ChatGPT {version} in the guest's /Applications or rerun setup with matching versions.")

codex = env["CODEX_CLI_PATH"]
helper = home / ".codex/computer-use/Codex Computer Use.app"
for executable in (codex, config["command"], env["NODE_REPL_NODE_PATH"]):
    verify(executable)
installing = sys.argv[1:] == ["--install"]
if installing and not helper.exists():
    source = app / "Resources/cua_node/lib/node_modules/@oai/sky" / helper.name
    verify(source)
    helper.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    subprocess.run(["/usr/bin/ditto", source, helper], check=True)
verify(helper)
if installing:
    sys.exit(0)

env.update(HOME=str(home), CODEX_HOME=str(home / ".codex"),
           NODE_REPL_TRUSTED_CODE_PATHS=f"{home}/.codex:{env['NODE_REPL_NODE_MODULE_DIRS']}",
           CUA_REPL_ENABLED_SURFACES="computer", SKY_CUA_SERVICE_PATH=str(helper),
           SKY_CUA_SERVICE_NATIVE_PIPE_PATH=str(home / ".local/share/tart-cua/computeruse.sock"))
subprocess.run(["/bin/launchctl", "setenv", "SKY_CUA_SERVICE_NATIVE_PIPE_PATH",
                env["SKY_CUA_SERVICE_NATIVE_PIPE_PATH"]], check=True)
with tempfile.TemporaryDirectory(prefix="tart-cua-") as tmp:
    config["cwd"] = tmp
    settings = {
        "model_provider": "disabled",
        "model_providers.disabled": {"name": "Local tools only", "base_url": "http://127.0.0.1:9/v1",
                                     "wire_api": "responses", "requires_openai_auth": False},
        "model": "disabled",
        "mcp_servers": {"cua_repl": config},
        "features.plugins": False,
        "features.shell_tool": False,
        "features.unified_exec": False,
        "analytics.enabled": False,
        "web_search": "disabled",
    }
    command = [codex]
    for key, value in settings.items():
        command.extend(["-c", key + "=" + toml(value)])
    command.extend(["app-server", "--stdio"])
    sys.exit(subprocess.call(command, cwd=tmp, env={"HOME": tmp, "CODEX_HOME": tmp,
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "USER": user, "LOGNAME": user}))
