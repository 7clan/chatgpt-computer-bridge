# Windows Desktop Control MCP

An independent local Windows desktop-control server exposed through the Model Context Protocol (MCP). It does **not** copy or depend on Codex's private computer-use runtime.

**Status:** prototype. The MCP stdio smoke test has passed locally. Host integration and end-to-end ChatGPT connectivity must be verified separately.

## Features

- List visible, non-protected application windows
- Capture desktop screenshots
- Inspect Windows UI Automation trees
- Focus a window
- Click an enabled UI Automation element from a short-lived snapshot
- Click and scroll within a selected window
- Type plain text into a verified focused control
- Send a limited allowlist of keys and shortcuts

## Stack

- Official Python MCP SDK
- pywinauto
- PyAutoGUI
- psutil

## Quick start

See [Setup](docs/setup.md).

## Architecture

See [Architecture](docs/architecture.md).

## Security and limitations

This is an experimental prototype and has **not** been security-audited. It blocks several sensitive/system windows and password fields, but those filters are not a complete security boundary. Run it only on a trusted local machine, do not expose it directly to the public internet, and review every action before using it with important data.

The server uses MCP stdio; it does not open an inbound HTTP listener. A compatible MCP host or an officially supported secure tunnel is required for remote access.

No license is granted. All rights reserved unless a license is added.
