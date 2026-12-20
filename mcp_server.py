"""MCP server exposing the project's tools (bonus).

Any MCP client (VS Code, an agent...) can use the glycobiology corpus, the read-only
database and the mass calculator. Run:  python mcp_server.py   (stdio transport)
The guardrails are the same as in the agent, because the same functions are called.
"""
from mcp.server.mcpserver import MCPServer

from agent.tools import db_schema, run_documents, run_mass, run_sql

server = MCPServer("glyco-tools")


@server.tool()
def search_documents(query: str) -> str:
    """Search 4 articles on the MIRAGE guidelines, GlycoPOST, UniCarb-DR and CarbArrayART. Query in English.
    Returns passages with their [document, page] label."""
    return run_documents(query, {}).text


@server.tool()
def get_database_schema() -> str:
    """Schema of the glycoprotein database. Read it before calling query_database."""
    return db_schema()


@server.tool()
def query_database(sql: str) -> str:
    """Run one read-only SQLite SELECT on the glycoprotein database (proteins, glycans, glycosylations)."""
    return run_sql(sql, {}).text


@server.tool()
def compute_glycan_mass(composition: str, adduct: str = "Na", charge: int = 1, permethylated: bool = False) -> str:
    """Exact monoisotopic mass and m/z of a glycan, e.g. composition Hex5HexNAc4Fuc1NeuAc2."""
    return run_mass({}, composition, adduct, charge, permethylated).text


if __name__ == "__main__":
    server.run()
