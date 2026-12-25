# Architecture

## Independent local bridge

This project is an independent Windows MCP server built with:

- The official Python MCP SDK for the stdio server
- pywinauto for Windows UI Automation
- PyAutoGUI for screenshots and pointer/keyboard input
- psutil for process identification

It exposes window discovery, screenshots, UI-tree inspection, and window-scoped input actions. It does not import, impersonate, or connect to private Codex computer-use components.

## Connection model

The server uses MCP stdio and does not expose an inbound HTTP listener. A compatible local MCP host can launch it as a child process. A remote ChatGPT client requires a supported, authenticated MCP transport; local stdio configuration alone does not make the server available to a cloud-hosted chat session.

Do not use an unauthenticated public tunnel or expose the desktop-control service directly to the internet.

## Data flow and limitations

Screenshots, tool arguments, and results are visible to the MCP host and may be transmitted to the connected AI service. Do not assume the workflow is end-to-end local.

## Safety boundaries

- Some shell, credential, lock-screen, and security-related processes are excluded.
- Window titles matching common password/sign-in/credential/security terms are excluded.
- Password fields are not automated.
- UI element indexes are tied to short-lived snapshots.
- Keyboard input is allowlisted.
- Coordinates are relative to a selected window and must remain inside it.

These are prototype safeguards, not a complete security boundary. The project has not undergone a security audit.
