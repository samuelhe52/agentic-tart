# Computer Use for Tart

This unofficial MCP bridge runs on the host and starts ChatGPT’s signed Computer Use runtime inside a macOS VM through `tart exec`.

Follow the [setup guide](../references/setup.md) to connect Codex. The server command is `tart-cua <vm-name>`.

By default, the bridge forwards approval requests to the client. For a trusted test VM, `tart-cua <vm-name> --allow-guest-apps` grants routine access to all guest apps for each session. Separate action confirmations and macOS permissions still apply. Remove the flag and restart the server to revoke this behavior.
