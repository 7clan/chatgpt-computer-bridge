# Setup

## Requirements

- Windows 10 or 11 in an unlocked interactive desktop session
- Python 3.11+
- Git
- A compatible local MCP host

## Install

Open PowerShell:

```powershell
git clone https://github.com/7clan/chatgpt-computer-bridge.git
cd chatgpt-computer-bridge
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run locally

```powershell
python server.py
```

The server uses MCP stdio. Use an MCP Inspector or compatible local MCP host to discover its tools. Do not run multiple instances controlling the same desktop.

## Configure a local MCP host

Configure the host to launch the virtual-environment Python executable with the absolute path to `server.py` as its argument. For example, in a Codex-style TOML configuration:

```toml
[mcp_servers.windows_desktop_control]
command = 'C:\\path\\to\\chatgpt-computer-bridge\\.venv\\Scripts\\python.exe'
args = ['C:\\path\\to\\chatgpt-computer-bridge\\server.py']
```

Restart or reload the host, then verify that `list_windows` and `capture_screen` are available before testing any input tools.

## Remote access

A local stdio server is not directly reachable by a cloud-hosted chat. Use only an officially supported, authenticated MCP transport if remote access is available in your account and workspace. Follow the current provider documentation for setup and permissions.

Never paste API keys into chat, commit them, or store them in this repository.
