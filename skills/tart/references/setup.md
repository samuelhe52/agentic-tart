# Set up Tart and Computer Use

Check the VM, login session and MCP registration first. Describe what’s missing and which VM you’ll use. Offer to install and configure it all, then wait for approval.

1. **Host.** Follow the [Tart quick start](https://tart.run/quick-start/) as needed. Enable Computer Use in ChatGPT. Create a temporary folder (`$folder`). Copy [guest.py](../cua/guest.py) there and save the output of [runtime.py](../cua/runtime.py) as `runtime.json`.
2. **VM.** Reuse a macOS VM or clone a base image with the Tart Guest Agent. Set `$vm` to its name and share the folder with `tart run --dir="Setup:$folder:ro" "$vm"`. Verify `tart exec` runs as the logged-in user and `/usr/bin/python3` works on both systems.
3. **ChatGPT.** If the VM lacks the matching version, archive the host’s `/Applications/ChatGPT.app` into the shared folder with `ditto -c -k --keepParent`. Extract with `ditto -x -k` into an empty directory in the VM. Verify the app with `codesign --verify --strict` before moving it to `/Applications`. Confirm before replacing an existing app. No ChatGPT login is needed in the VM.
4. **Bridge.** In the VM, create `~/.local/share/tart-cua/` if needed. Copy `guest.py` and `runtime.json` there from `/Volumes/My Shared Files/Setup`. Run `/usr/bin/python3 ~/.local/share/tart-cua/guest.py --install`. Remove temporary copies.
5. **MCP.** Register [tart-cua](../cua/tart-cua) with the VM name. For Codex, run `codex mcp add tart-cua -- "$PWD/cua/tart-cua" "$vm"` from the skill directory on the host. Append `--allow-guest-apps` only if the user explicitly approves routine access to all apps in that VM.
6. **Verify.** In a fresh session, call the VM’s `js` tool with only `await cua.getState()`. Have the user grant screen recording and app control in the VM if prompted. Confirm its apps appear.
