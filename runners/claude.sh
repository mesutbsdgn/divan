#!/usr/bin/env bash
# Adaptör sözleşmesi: $1=girdi prompt dosyası  $2=yazılacak çıktı dosyası
# Çıkış: 0=başarılı  2=kota doldu  diğer=hata
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_UYGULAYICI_MODEL:-sonnet}"
# 19 Eyl 2026 — isteğe bağlı: TUR_CLAUDE_BIN (PATH Homebrew'un eski girişsiz claude 2.0.24'ünü bulabiliyor)
# ve TUR_UYGULAYICI_EFFORT (verilmezse başlatan oturumun CLAUDE_EFFORT=xhigh'ı DEVRALINIR — Opus'ta çok pahalı).
# İkisi de verilmezse davranış ESKİSİ GİBİ.
CLAUDE_BIN="${TUR_CLAUDE_BIN:-claude}"
EFOR_ARG=(); ORTAM=(env)
if [ -n "${TUR_UYGULAYICI_EFFORT:-}" ] && "$CLAUDE_BIN" --help 2>/dev/null | grep -q -- '--effort'; then
  EFOR_ARG=(--effort "$TUR_UYGULAYICI_EFFORT"); ORTAM=(env -u CLAUDE_EFFORT)
fi
IZIN="${TUR_IZIN:-acceptEdits}"
ARAC_ARG=()
if [ -n "${TUR_CLAUDE_IZINLI_ARACLAR+x}" ]; then
  # JSON dizisi yalnız argv olur; eval, kabuk bölme/glob veya görevden kural üretimi yok.
  ARAC_METNI=$(python3 -I - <<'PY'
import json, os, re, sys
try:
    raw = os.environ['TUR_CLAUDE_IZINLI_ARACLAR']
    if len(raw) > 4096: raise ValueError()
    tools = json.loads(raw)
    if not isinstance(tools, list) or not 1 <= len(tools) <= 32: raise ValueError()
    if any(not isinstance(t, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:\([A-Za-z0-9_ ./*?:=\-]+\))?', t) for t in tools):
        raise ValueError()
    print('\n'.join(tools))
except (ValueError, TypeError):
    print('Claude araç listesi geçersiz; JSON araç adları bekleniyor (değer basılmadı).', file=sys.stderr)
    sys.exit(3)
PY
  ) || exit 3
  ARAC_ARG=(--allowedTools)
  while IFS= read -r _arac; do ARAC_ARG+=("$_arac"); done <<< "$ARAC_METNI"
fi
TMP=$(mktemp); BASLANGIC=$(date +%s)
"${ORTAM[@]}" "$CLAUDE_BIN" -p --output-format json --model "$MODEL" --permission-mode "$IZIN" ${EFOR_ARG[@]+"${EFOR_ARG[@]}"} ${ARAC_ARG[@]+"${ARAC_ARG[@]}"} < "$GIRDI" > "$TMP" 2>"$TMP.err"
BASLANGIC="$BASLANGIC" python3 - "$TMP" "$CIKTI" <<'PY'
import json,sys,pathlib
try: d=json.load(open(sys.argv[1]))
except Exception as e: print(f"ayrıştırma hatası: {e}",file=sys.stderr); sys.exit(3)
if d.get("is_error"):
    mesaj = (d.get("result") or json.dumps(d))[:300]
    print(f"UYGULAYICI HATASI: {mesaj}", file=sys.stderr)
    # DİKKAT: json.dumps(d)[:400] kırpması mesajı kesiyordu — mesajın kendisine bak
    s = (mesaj + " " + json.dumps(d)).lower()
    if any(w in s for w in ("quota", "rate limit", "usage limit")):
        sys.exit(2)
    if any(w in s for w in ("authenticate", "oauth", "unauthorized", "login")):
        print("  → Terminalde 'claude login' çalıştır, sonra döngüyü tekrar başlat.", file=sys.stderr)
        sys.exit(5)
    sys.exit(3)
u=d.get("usage",{}) or {}
taze=u.get("input_tokens",0); yaz=u.get("cache_creation_input_tokens",0)
oku=u.get("cache_read_input_tokens",0); cik=u.get("output_tokens",0)
gir=taze+yaz+oku                    # ham toplam (raporda gösterilir)
sayac=taze+yaz+cik                  # TAVAN buna bakar — önbellek okuması sayılmaz
c=d.get("total_cost_usd",0) or 0; n=d.get("num_turns",0)
mdl=next(iter(d.get("modelUsage",{})),"?")
govde=(d.get("result") or "")

# Ajan raporu zaten diske yazdiysa onu EZME; sohbet metni cogu kez kisa ozettir.
# Olculmus vaka (9 Eyl 2026, PROJEA Tur25): kanonik dosyaya 1445 B ozet yazildi,
# ajanin yazdigi asil rapor 6555 B idi; inceleyici kaniti gormeden dogruladi.
import os
p=pathlib.Path(sys.argv[2])
adaylar=[p.read_text(encoding="utf-8") if p.exists() else "", govde]
bas=float(os.environ.get("BASLANGIC","0"))
rd=pathlib.Path("reports")
if rd.is_dir():
    for f in rd.glob("*_raporu.md"):
        try:
            if f.stat().st_mtime >= bas: adaylar.append(f.read_text(encoding="utf-8"))
        except Exception: pass
govde = max(adaylar, key=len)
if not govde.strip():
    print("UYGULAYICI HATASI: ne rapor dosyasi ne sohbet metni uretildi", file=sys.stderr); sys.exit(3)

# raporun sonuna kullanım özeti ekle (kullanıcı her turda görsün)
metin=govde+f"""

---
## Tur kullanımı (otomatik)
| Model | Girdi (önbellek dahil) | Çıktı | İç tur | Maliyet |
|---|---:|---:|---:|---:|
| {mdl} | {gir:,} | {cik:,} | {n} | ${c:.4f} |

Girdi dökümü: taze {taze:,} · önbelleğe yazma {yaz:,} · önbellekten okuma {oku:,}
(Tavan sayacı önbellek okumasını saymaz: {sayac:,})
"""
pathlib.Path(sys.argv[2]).write_text(metin, encoding="utf-8")
pathlib.Path(".tur-kullanim").write_text(f"{sayac} 0 {c}\n", encoding="utf-8")
print(f"kullanım: ham {gir:,} · sayaç {sayac:,} (taze {taze:,}+yazma {yaz:,}+çıktı {cik:,}) · ${c:.4f}", file=sys.stderr)
PY
rc=$?
[ "$rc" -ne 0 ] && [ -s "$TMP.err" ] && sed 's/^/  claude stderr: /' "$TMP.err" >&2
rm -f "$TMP" "$TMP.err"; exit $rc
