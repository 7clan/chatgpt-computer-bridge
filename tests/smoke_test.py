"""MCP stdio smoke test. Read-only: lists tools and visible windows."""
import asyncio
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parents[1]
PARAMS = StdioServerParameters(
    command=str(ROOT / ".venv" / "Scripts" / "python.exe"),
    args=[str(ROOT / "server.py")],
    cwd=str(ROOT),
)


async def main() -> None:
    async with stdio_client(PARAMS) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("TOOLS:", ", ".join(tool.name for tool in tools.tools))
            result = await session.call_tool("list_windows", {})
            print("LIST_WINDOWS_RESULT_TYPE:", type(result).__name__)
            screen = await session.call_tool("capture_screen", {})
            image_parts = [
                part for part in screen.content
                if getattr(part, "type", None) == "image"
            ]
            assert image_parts, "capture_screen did not return an MCP image"
            print("CAPTURE_SCREEN: PASS")
            print("SMOKE_TEST: PASS")


if __name__ == "__main__":
    asyncio.run(main())
