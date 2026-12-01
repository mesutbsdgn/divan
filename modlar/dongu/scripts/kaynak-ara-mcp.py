#!/usr/bin/env python3
"""Read-only MCP adapter for scholarly metadata search."""
from kaynak_ara import ara
from mcp.types import ToolAnnotations

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    from mcp.server.mcpserver import MCPServer as FastMCP


server = FastMCP("tur-kaynak-ara")


@server.tool(
    description=(
        "Akademik/hakemli kaynak arama (OpenAlex, Crossref, PubMed, arXiv, Europe PMC), "
        "anahtarsız. Hakemli makale, DOI, ön baskı, ölçüt kümesi ararken kullan; "
        "sonra kaynak_oku ile tam metne inip alıntıla."
    ),
    annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False,
                                idempotent_hint=True, open_world_hint=True),
)
def kaynak_ara(sorgu: str, kaynaklar: str = "openalex,crossref,arxiv", adet: int = 5) -> str:
    results = ara(sorgu, kaynaklar, adet)
    if not results:
        return "Akademik kaynak bulunamadı."
    return "\n".join(
        f"[{item['kaynak']}] {item['yil'] or 'Yıl yok'} · {item['tur']} · {item['baslik']} — "
        f"{', '.join(item['yazarlar']) or 'yazar bilinmiyor'} · {item['url']}"
        for item in results
    )


if __name__ == "__main__":
    server.run(transport="stdio")
