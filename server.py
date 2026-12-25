"""Independent Windows desktop MCP server; does not use Codex private internals."""
from __future__ import annotations

import re
import time
import uuid
from typing import Any

import pyautogui
import psutil
from mcp.server.fastmcp import FastMCP, Image
from pywinauto import Desktop
from pywinauto.keyboard import send_keys

mcp = FastMCP("windows-desktop-control")

BLOCKED_PROCESSES = {
    "cmd.exe", "powershell.exe", "pwsh.exe", "windowsterminal.exe",
    "credentialuibroker.exe", "lockapp.exe", "securityhealthsystray.exe",
    "msmpeng.exe", "taskmgr.exe", "conhost.exe",
}
SENSITIVE_TITLE = re.compile(
    r"(windows security|credential|password manager|passwords|sign.?in|log.?in|"
    r"verify your identity|two.?factor|security key)", re.I
)
ALLOWED_KEYS = {
    "ENTER": "{ENTER}", "TAB": "{TAB}", "ESC": "{ESC}",
    "BACKSPACE": "{BACKSPACE}", "DELETE": "{DELETE}", "HOME": "{HOME}",
    "END": "{END}", "PAGEUP": "{PGUP}", "PAGEDOWN": "{PGDN}",
    "UP": "{UP}", "DOWN": "{DOWN}", "LEFT": "{LEFT}", "RIGHT": "{RIGHT}",
    "CTRL+A": "^a", "CTRL+S": "^s", "CTRL+Z": "^z",
}
MAX_TEXT_LENGTH = 1200
SNAPSHOT_TTL_SECONDS = 90
_snapshots: dict[str, tuple[float, int, list[Any]]] = {}


def _record(wrapper):
    try:
        title = (wrapper.window_text() or "").strip()
        if (
            not title
            or title.lower() in {"taskbar", "program manager"}
            or not wrapper.is_visible()
            or SENSITIVE_TITLE.search(title)
        ):
            return None
        pid = int(wrapper.process_id())
        process = psutil.Process(pid).name().lower()
        if process in BLOCKED_PROCESSES:
            return None
        return {
            "handle": int(wrapper.handle),
            "title": title[:240],
            "process_id": pid,
            "process_name": process,
        }
    except Exception:
        return None


def _window(handle: int):
    if not isinstance(handle, int) or handle <= 0:
        raise ValueError("A valid window handle is required.")
    wrapper = Desktop(backend="uia").window(handle=handle).wrapper_object()
    record = _record(wrapper)
    if record is None:
        raise PermissionError("Window unavailable or protected by safety filters.")
    return wrapper, record


def _prune():
    now = time.time()
    for key, (created, _, _) in list(_snapshots.items()):
        if now - created > SNAPSHOT_TTL_SECONDS:
            _snapshots.pop(key, None)


@mcp.tool()
def list_windows() -> list[dict]:
    """List visible, non-protected Windows desktop windows and their handles."""
    result = []
    for window in Desktop(backend="uia").windows():
        record = _record(window)
        if record:
            result.append(record)
    return result[:80]


@mcp.tool()
def capture_screen() -> Image:
    """Capture the current desktop as a PNG image."""
    from io import BytesIO

    output = BytesIO()
    pyautogui.screenshot().save(output, format="PNG")
    return Image(data=output.getvalue(), format="png")


@mcp.tool()
def inspect_window(handle: int, max_elements: int = 100) -> dict:
    """Read a window UI Automation tree and create a 90-second snapshot."""
    if not 1 <= max_elements <= 200:
        raise ValueError("max_elements must be 1..200.")
    window, record = _window(handle)
    descendants = window.descendants()
    items = []
    valid_descendants = []
    for item in descendants[:max_elements]:
        try:
            info = item.element_info
            rect = item.rectangle()
            valid_descendants.append(item)
            items.append({
                "index": len(items),
                "name": (info.name or "")[:160],
                "control_type": info.control_type,
                "automation_id": (info.automation_id or "")[:120],
                "enabled": bool(info.enabled),
                "visible": bool(info.visible),
                "is_password": bool(getattr(info, "is_password", False)),
                "rect": {
                    "left": rect.left, "top": rect.top,
                    "right": rect.right, "bottom": rect.bottom,
                },
            })
        except Exception:
            continue
    _prune()
    snapshot_id = uuid.uuid4().hex
    _snapshots[snapshot_id] = (time.time(), record["handle"], valid_descendants)
    return {
        "snapshot_id": snapshot_id,
        "window": record,
        "elements": items,
        "total_elements": len(descendants),
        "expires_in_seconds": SNAPSHOT_TTL_SECONDS,
    }


@mcp.tool()
def focus_window(handle: int) -> str:
    """Focus a non-protected application window."""
    window, record = _window(handle)
    window.set_focus()
    return f"Focused: {record['title']}"


@mcp.tool()
def click_element(handle: int, snapshot_id: str, element_index: int) -> str:
    """Click an enabled UI element from a recent inspect_window snapshot."""
    _prune()
    snapshot = _snapshots.get(snapshot_id)
    if not snapshot or snapshot[1] != handle:
        raise ValueError("Snapshot missing, expired, or for another window. Inspect again.")
    items = snapshot[2]
    if element_index < 0 or element_index >= len(items):
        raise ValueError("Element index outside snapshot.")
    _window(handle)
    element = items[element_index]
    info = element.element_info
    if not element.is_visible() or not element.is_enabled():
        raise PermissionError("Element hidden or disabled.")
    if bool(getattr(info, "is_password", False)):
        raise PermissionError("Password fields are not automated.")
    element.click_input()
    return "Click sent to the selected UI element."


@mcp.tool()
def click_window_point(handle: int, x: int, y: int) -> str:
    """Click window-relative coordinates after checking they are inside the selected window."""
    window, record = _window(handle)
    rect = window.rectangle()
    if x < 0 or y < 0 or x >= rect.width() or y >= rect.height():
        raise ValueError("Coordinates must be inside the window.")
    window.set_focus()
    pyautogui.click(rect.left + x, rect.top + y)
    return f"Clicked ({x},{y}) in {record['title']}."


@mcp.tool()
def type_text(handle: int, text: str) -> str:
    """Type plain text into the verified focused control; password fields are blocked."""
    if not isinstance(text, str) or not text or len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"text must contain 1..{MAX_TEXT_LENGTH} characters.")
    _, record = _window(handle)
    try:
        focused = Desktop(backend="uia").get_focus()
        info = focused.element_info
        if bool(getattr(info, "is_password", False)):
            raise PermissionError("Password fields are not automated.")
        if int(info.process_id) != record["process_id"]:
            raise PermissionError("Focus is outside the selected window.")
    except PermissionError:
        raise
    except Exception as exc:
        raise RuntimeError("Could not verify focus; refusing to type.") from exc

    escapes = {
        "{": "{{}", "}": "{}}", "+": "{+}", "^": "{^}", "%": "{%}",
        "~": "{~}", "(": "{(}", ")": "{)}",
    }
    escaped = "".join(escapes.get(char, char) for char in text)
    send_keys(escaped, with_spaces=True, pause=0.001)
    return f"Typed {len(text)} characters into the verified foreground window."


@mcp.tool()
def press_key(handle: int, key: str) -> str:
    """Send one allowlisted key or shortcut to the selected foreground window."""
    window, record = _window(handle)
    sequence = ALLOWED_KEYS.get(key.strip().upper())
    if sequence is None:
        raise ValueError("Unsupported key. Allowed: " + ", ".join(sorted(ALLOWED_KEYS)))
    window.set_focus()
    send_keys(sequence)
    return f"Sent {key.strip().upper()} to {record['title']}."


@mcp.tool()
def scroll_window(handle: int, x: int, y: int, amount: int) -> str:
    """Scroll inside the selected window; amount is limited to +/-10 wheel units."""
    window, record = _window(handle)
    rect = window.rectangle()
    if x < 0 or y < 0 or x >= rect.width() or y >= rect.height():
        raise ValueError("Scroll origin must be inside window.")
    if amount == 0 or abs(amount) > 10:
        raise ValueError("amount must be between -10 and 10, excluding zero.")
    window.set_focus()
    pyautogui.moveTo(rect.left + x, rect.top + y)
    pyautogui.scroll(amount)
    return f"Scrolled {amount} units in {record['title']}."


if __name__ == "__main__":
    mcp.run(transport="stdio")
