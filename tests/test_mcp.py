"""Start the MCP server as a separate process and call its tools as a client.   Run:  python tests/test_mcp.py"""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"], cwd=str(ROOT))
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        print("tools:", ", ".join(t.name for t in (await session.list_tools()).tools))

        async def call(name: str, **args) -> str:
            return (await session.call_tool(name, args)).content[0].text

        checks = {
            "query_database": ("IGHM" in await call("query_database", sql="SELECT gene FROM proteins ORDER BY gene")),
            "query_database refuses DELETE": ("read-only" in await call("query_database", sql="DELETE FROM glycans")),
            "compute_glycan_mass": ("2396.18" in await call("compute_glycan_mass", composition="Hex9HexNAc2", permethylated=True)),
            "search_documents": ("glycopost_2021, p. 2" in await call("search_documents", query="jPOST repository GlycoPOST")),
        }
    for name, ok in checks.items():
        print("PASS" if ok else "FAIL", name)
    sys.exit(not all(checks.values()))


asyncio.run(main())
