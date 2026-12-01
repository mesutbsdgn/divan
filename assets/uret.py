#!/usr/bin/env python3
"""README görsellerini üretir (yerel SVG; dış servis yok). Kullanım: python3 assets/uret.py SURUM TEST_SAYISI"""
import sys, pathlib

KOK = pathlib.Path(__file__).resolve().parent
SURUM = sys.argv[1] if len(sys.argv) > 1 else "0.2.0"
TEST = sys.argv[2] if len(sys.argv) > 2 else "0"


def rozet(ad, sol, sag, renk, genislik_sol=None, genislik_sag=None):
    gs = genislik_sol or 12 + 7 * len(sol)
    gg = genislik_sag or 12 + 7 * len(sag)
    w = gs + gg
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="30" viewBox="0 0 {w} 30" role="img" aria-label="{sol} {sag}">
  <title>{sol} {sag}</title>
  <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".18"/><stop offset="1" stop-opacity=".12"/></linearGradient></defs>
  <rect width="{gs}" height="30" rx="6" fill="#2b2d42"/><rect x="{gs}" width="{gg}" height="30" rx="6" fill="{renk}"/><rect x="{gs - 6}" width="12" height="30" fill="{renk}"/>
  <rect width="{w}" height="30" rx="6" fill="url(#g)"/>
  <g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="12" text-anchor="middle">
    <text x="{gs / 2}" y="19.5">{sol}</text><text x="{gs + gg / 2}" y="19.5" font-weight="bold">{sag}</text></g>
</svg>
'''
    (KOK / "badges" / ad).write_text(svg, encoding="utf-8")


rozet("surum.svg", "sürüm", f"v{SURUM}", "#6c5ce7")
rozet("testler.svg", "testler", f"{TEST} geçti", "#00b894")
rozet("platform.svg", "platform", "macOS · Linux · Windows*", "#0984e3", genislik_sag=170)
rozet("ajanlar.svg", "ajan", "Claude · Codex · Gemini · OpenCode", "#e17055", genislik_sag=235)
rozet("guvenlik.svg", "güvenlik", "fail-closed", "#d63031")
rozet("lisans.svg", "license", "Apache-2.0", "#0984e3")

banner = f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="260" viewBox="0 0 900 260" role="img" aria-label="Divan (Diwan)">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1e1b4b"/><stop offset=".55" stop-color="#4338ca"/><stop offset="1" stop-color="#0ea5e9"/></linearGradient>
    <linearGradient id="a" x1="0" x2="1"><stop offset="0" stop-color="#f59e0b"/><stop offset="1" stop-color="#ef4444"/></linearGradient>
  </defs>
  <rect width="900" height="260" rx="22" fill="url(#bg)"/>
  <g opacity=".12" fill="#fff"><circle cx="780" cy="40" r="120"/><circle cx="60" cy="250" r="90"/></g>
  <text x="48" y="104" font-family="Georgia,'Times New Roman',serif" font-size="64" fill="#fff" font-weight="700">Divan</text>
  <text x="48" y="140" font-family="Verdana,DejaVu Sans,sans-serif" font-size="22" fill="#c7d2fe">EN · Diwan — one council for all your AI agents</text>
  <rect x="48" y="160" width="86" height="5" rx="2.5" fill="url(#a)"/>
  <g font-family="Verdana,DejaVu Sans,sans-serif" font-size="15" fill="#fff" font-weight="bold">
    <rect x="48" y="188" width="236" height="46" rx="12" fill="#ffffff22"/><text x="66" y="217">🧭 dagit · route · devret</text>
    <rect x="300" y="188" width="236" height="46" rx="12" fill="#ffffff22"/><text x="318" y="217">🔁 dongu · loop · döngü</text>
    <rect x="552" y="188" width="236" height="46" rx="12" fill="#ffffff22"/><text x="570" y="217">🛡️ koru · guard · tara</text>
  </g>
  <text x="852" y="60" font-family="Verdana,DejaVu Sans,sans-serif" font-size="15" fill="#e0e7ff" text-anchor="end">v{SURUM}</text>
</svg>
'''
(KOK / "banner.svg").write_text(banner, encoding="utf-8")
print("assets güncellendi:", SURUM, TEST)
