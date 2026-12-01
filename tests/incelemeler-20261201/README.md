# Birleşik Divan incelemesi — 1 Aralık 2026

Aynı sistem (Divan 0.1.0), üç modele üç farklı biçimde, salt okunur verildi (`divan dagit …-oku`):

| Model | Biçim | Süre | Girdi / çıktı jetonu | Dosya |
|---|---|---|---|---|
| Claude Opus 5.5 | mimari karar belgesi (düzyazı) | 323 sn | 4.136.043 / 31.582 | `opus-5.5-mimari.md` |
| GPT-6.2 Sol | katı JSON (25 bulgu, P0–P3) | 315 sn | 912.422 / 17.279 | `sol-6.2-hata-guvenlik.json` |
| Gemini 4 Neon | DX listesi + tablo | 285 sn | 139.442 / 31.267 | `gemini-neon-dx.md` |

Gemini 4 Argon istendi ama Antigravity'nin kullanılabilir model listesinde yok (Neon, Carbon, Hydrogen, Orchestrator, Claude var); yerine Neon koştu. Hiçbir model dosya değiştirmedi (git durumu önce/sonra temiz). Çıktılar iddiadır; doğrulama durumu için ana rapora bak. Sol JSON'unun sonundaki "dagit doğrulama" satırları aracın kendi dosya:satır denetimidir (JSON'dan ayrıştırılmalı).
