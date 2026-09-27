#!/usr/bin/env bash
# UYGULAYICI adaptörü — OpenCode ile (Claude'a ucuz alternatif).
# Sözleşme: $1=girdi prompt dosyası  $2=yazılacak rapor dosyası
# Çıkış: 0=başarılı  2=kota  5=kimlik  6=süre aşımı  diğer=hata
#
# Model TUR_UYGULAYICI_MODEL ile seçilir (provider/model biçiminde):
#   bailian-cli/qwen3.8-flash   · bailian-cli/qwen3.8-max   · ollama/glm-5.3-flash:cloud
# OpenCode özel sağlayıcılarda maliyet bildirmez (cost=0); fiyat burada hesaplanır.
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_UYGULAYICI_MODEL:-bailian-cli/qwen3.8-flash}"
SURE="${TUR_UYGULAYICI_TIMEOUT:-3600}"      # saniye
TMP=$(mktemp); ERR="$TMP.err"; BASLANGIC=$(date +%s)

[ -s "$GIRDI" ] || { echo "girdi promptu boş: $GIRDI" >&2; exit 3; }

# --- süre nöbetçisi (macOS'ta timeout(1) yok) --------------------------------
. "$(dirname "${BASH_SOURCE[0]}")/../scripts/uyum.sh"
opencode_argv --auto --format json --model "$MODEL"
"${OC_ARGV[@]}" \
  "$(cat "$GIRDI")" >"$TMP" 2>"$ERR" &
PID=$!
( sayac=0
  while kill -0 "$PID" 2>/dev/null; do
    sleep 5; sayac=$((sayac+5))
    if [ "$sayac" -ge "$SURE" ]; then kill -TERM "$PID" 2>/dev/null; sleep 5
      kill -KILL "$PID" 2>/dev/null; touch "$TMP.timeout"; break; fi
  done ) &
BEKCI=$!
wait "$PID"; ORC=$?
kill "$BEKCI" 2>/dev/null; wait "$BEKCI" 2>/dev/null

if [ -f "$TMP.timeout" ]; then
  echo "UYGULAYICI SÜRE AŞIMI: ${SURE}s doldu, süreç öldürüldü" >&2
  rm -f "$TMP" "$ERR" "$TMP.timeout"; exit 6
fi

BASLANGIC="$BASLANGIC" FIY_GIRDI="${TUR_FIYAT_GIRDI:-}" FIY_CIKTI="${TUR_FIYAT_CIKTI:-}" MODEL="$MODEL" ORC="$ORC" \
python3 - "$TMP" "$CIKTI" <<'PY'
import json,os,sys,pathlib

olay_yolu, cikti_yolu = sys.argv[1], sys.argv[2]
model = os.environ.get("MODEL","?")

# 1M token başına USD. Bilinmeyen model → 0 (maliyet raporlanmaz, tavan token'a bakar).
VARSAYILAN = {"qwen3.8-flash": (0.16, 0.47), "qwen3.8-max": (2.00, 6.00),
              # ollama bulut fiyatlari (10 Eyl 2026, kutuphane sayfasindan):
              "glm-5.3": (1.40, 4.40), "glm-5.3-flash": (0.30, 1.10),
              "kimi-k3": (3.00, 15.00), "kimi-k2.7-code": (0.60, 2.50),
              "deepseek-v4-flash": (0.28, 0.88)}
fg = fc = 0.0
# Model adi "saglayici/ad:etiket" gelir (ornek "ollama/glm-5.3:cloud"). endswith
# etiket yuzunden hic tutmuyordu; maliyet sessizce $0,00 basiliyordu (olculdu 10 Eyl).
_cip = model.split("/")[-1].split(":")[0]
for ad,(g,c) in VARSAYILAN.items():
    if _cip == ad or _cip.endswith(ad): fg, fc = g, c
if os.environ.get("FIY_GIRDI"): fg = float(os.environ["FIY_GIRDI"])
if os.environ.get("FIY_CIKTI"): fc = float(os.environ["FIY_CIKTI"])

metinler=[]; hatalar=[]
taze=yaz=oku=cik=akil=0
for satir in open(olay_yolu, encoding="utf-8"):
    satir=satir.strip()
    if not satir: continue
    try: o=json.loads(satir)
    except Exception: continue
    t=o.get("type"); p=o.get("part",{}) or {}
    if t=="error":
        h=o.get("error",{}) or {}
        hatalar.append(f"{h.get('name','?')}: {(h.get('data') or {}).get('message','')}")
    elif t=="text" and p.get("text"):
        metinler.append(p["text"])
    elif t=="step_finish":
        tk=p.get("tokens",{}) or {}; ch=tk.get("cache",{}) or {}
        taze+=tk.get("input",0); cik+=tk.get("output",0); akil+=tk.get("reasoning",0)
        yaz+=ch.get("write",0); oku+=ch.get("read",0)

if hatalar:
    m=" | ".join(hatalar)
    print(f"UYGULAYICI HATASI: {m[:300]}", file=sys.stderr)
    s=m.lower()
    if any(w in s for w in ("quota","rate limit","usage limit","insufficient","arrears")): sys.exit(2)
    if any(w in s for w in ("unauthorized","api key","apikey","authentication","forbidden")):
        print("  → DASHSCOPE_API_KEY / ollama oturumunu denetle.", file=sys.stderr); sys.exit(5)
    sys.exit(3)

if int(os.environ.get("ORC","0")) != 0:
    print(f"UYGULAYICI HATASI: opencode rc={os.environ['ORC']} (olay akışında hata yok)", file=sys.stderr)
    sys.exit(3)

metin="\n".join(metinler).strip()
gir   = taze+yaz+oku                 # ham toplam (raporda gösterilir)
sayac = taze+yaz+cik+akil            # TAVAN buna bakar — önbellek okuması sayılmaz
usd   = (taze+yaz)/1e6*fg + (cik+akil)/1e6*fc

# Ajan raporu zaten diske yazdıysa onu ezme; sohbet metni çoğu kez tek satırlık özet olur.
# DİKKAT: inceleyicinin ürettiği promptlar rapora çoğu zaman KONULU ad verir
# (PROJEA_FazB_Tur24_claude_md_bayatlik_duzeltme_raporu.md), döngü ise sabit
# PROJEA_FazB_Tur24_raporu.md bekler. O yüzden bu koşuda yazılmış raporları da tara.
p=pathlib.Path(cikti_yolu)
adaylar=[p.read_text(encoding="utf-8") if p.exists() else "", metin]
bas=float(os.environ.get("BASLANGIC","0"))
rd=pathlib.Path("reports")
if rd.is_dir():
    for f in rd.glob("*_raporu.md"):
        try:
            if f.stat().st_mtime >= bas: adaylar.append(f.read_text(encoding="utf-8"))
        except Exception: pass
govde = max(adaylar, key=len)
if not govde.strip():
    print("UYGULAYICI HATASI: ne rapor dosyası ne sohbet metni üretildi", file=sys.stderr); sys.exit(3)

fiyat_notu = "" if (fg or fc) else "  ⚠ bu model için fiyat tanımlı değil — maliyet 0 gösterilir"
p.write_text(govde + f"""

---
## Tur kullanımı (otomatik)
| Model | Girdi (önbellek dahil) | Çıktı | Maliyet |
|---|---:|---:|---:|
| {model} | {gir:,} | {cik+akil:,} | ${usd:.4f} |

Girdi dökümü: taze {taze:,} · önbelleğe yazma {yaz:,} · önbellekten okuma {oku:,}
Çıktı dökümü: metin {cik:,} · akıl yürütme {akil:,}
(Tavan sayacı önbellek okumasını saymaz: {sayac:,}){fiyat_notu}
""", encoding="utf-8")
pathlib.Path(".tur-kullanim").write_text(f"{sayac} 0 {usd:.6f}\n", encoding="utf-8")
print(f"kullanım: ham {gir:,} · sayaç {sayac:,} (taze {taze:,}+yazma {yaz:,}+çıktı {cik+akil:,}) · ${usd:.4f}", file=sys.stderr)
PY
rc=$?
[ "$rc" -ne 0 ] && [ -s "$ERR" ] && sed 's/^/  opencode stderr: /' "$ERR" >&2
rm -f "$TMP" "$ERR"; exit $rc
