#!/usr/bin/env python3
"""MCP stdio adapter exposing the shared research source reader."""
import time

from kaynak_oku import belge_ici_ara, oku
from mcp.types import ToolAnnotations

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    # mcp 2.x renamed FastMCP to MCPServer but retained the tool decorator API.
    from mcp.server.mcpserver import MCPServer as FastMCP

server = FastMCP("tur-kaynak-oku")


_ONBELLEK = {}
_ONBELLEK_SURE = 1800


def _oku_onbellekli(url, arsiv):
    anahtar, simdi = (url, arsiv), time.time()
    kayit = _ONBELLEK.get(anahtar)
    if kayit and simdi - kayit[0] < _ONBELLEK_SURE:
        return kayit[1]
    sonuc = oku(url, arsiv=arsiv)
    if sonuc["durum"] != "canli" or sonuc["metin_uzunlugu"] < 200:
        return sonuc  # başarısız/boş okumayı saklama: dinamik okuma bazen boş döner, tekrar denensin
    if len(_ONBELLEK) >= 32:
        _ONBELLEK.pop(min(_ONBELLEK, key=lambda k: _ONBELLEK[k][0]))
    _ONBELLEK[anahtar] = (simdi, sonuc)
    return sonuc


@server.tool(description=(
    "Web sayfası, PDF ya da ölü bağ için tek okuyucu: HTML ana metin+yayın tarihi, PDF metni, "
    "JavaScript sayfaları, Wayback arşivi. Sayfa okumak için bunu kullan. CAPTCHA aşmaz. "
    "UZUN BELGE (PDF, rapor) için önce `ara` ver: yalnız terimin geçtiği yerlerin çevresi döner, "
    "tüm belge değil ('|' ile birden çok terim, ör. 'Excalibur|hit rate'). Aynı URL 30 dk önbellekte; "
    "farklı `ara` ile tekrar çağırmak ucuzdur."
), annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True,
                                open_world_hint=True))
def kaynak_oku(url: str, azami_karakter: int = 20000, arsiv: bool = True, ara: str = "",
               baglam: int = 500) -> str:
    result = _oku_onbellekli(url, arsiv)
    text = result["metin"]
    if ara:
        parca, adet = belge_ici_ara(text, ara, baglam=max(50, baglam))
        text = (f"[ara: '{ara}' · {adet} isabet · belge {len(result['metin'])} karakter]\n\n" + parca
                if adet else f"[ara: '{ara}' için isabet yok · belge {len(result['metin'])} karakter; "
                             "başka terim dene ya da ara vermeden oku]")
    limit = max(0, azami_karakter)
    omitted = max(0, len(text) - limit)
    text = text[:limit]
    header = [f"Tür: {result['tur']}", f"Durum: {result['durum']}",
              f"Tarih: {result['tarih'] or '—'}", f"Yol: {result['yol']}",
              f"Not: {result['not'] or '—'}"]
    if omitted:
        text += f"\n[kırpıldı: {omitted} karakter]"
    return "\n".join(header) + "\n\n" + text


if __name__ == "__main__":
    server.run(transport="stdio")
