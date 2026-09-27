#!/usr/bin/env bash
# İNCELEYİCİ adaptörü — OpenCode ile (claude-inceleyici.sh'ye ucuz alternatif).
# Sözleşme: $1=inceleyici talimatı  $2=yazılacak kısa özet
# Çıkış: 0=tamam  2=kota  4=DUR  5=kimlik  6=süre aşımı  diğer=hata
#
# NİÇİN VAR: uygulayıcı ucuzladıktan sonra pahalı taraf inceleyici oldu — ölçüm
# (9 Eyl 2026): Flash uygulayıcı tur başına ~$0,08; Sonnet inceleyici $1,2-2,0.
# İnceleyicinin işi kod yazmak değil; rapor doğrulamak, durumu sıkıştırmak ve
# sonraki promptu YAZMAKTIR. Bunun için dosya yazma yetkisi şarttır (edit: allow),
# bu yüzden openclaw.sh gibi metin döndüren adaptörler bu rolü üstlenemez.
#
# Model TUR_INCELEYICI_MODEL ile seçilir (provider/model):
#   bailian-cli/qwen3.8-max · bailian-cli/qwen3.8-flash · ollama/glm-5.3-flash:cloud
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_INCELEYICI_MODEL:-bailian-cli/qwen3.8-max}"
SURE="${TUR_INCELEYICI_TIMEOUT:-1800}"
HEDEF="${TUR_SSH_HEDEF:-}"
TMP=$(mktemp); ERR="$TMP.err"; CFG="$TMP.json"; ISTEM="$TMP.prompt"; BASLANGIC=$(date +%s)
KOK_CFG="$HOME/.config/opencode/opencode.json"
AKTIF="prompts/ACTIVE_TURN.md"

[ -s "$GIRDI" ] || { echo "inceleyici talimatı boş: $GIRDI" >&2; exit 3; }
ONCEKI=$(md5 -q "$AKTIF" 2>/dev/null || md5sum "$AKTIF" 2>/dev/null | cut -d' ' -f1 || echo yok)

# Sağlayıcı tanımını koru, üstüne inceleyici izinlerini bindir.
# UYARI: hiçbir izni "ask"ta bırakma — gözetimsiz döngüde sonsuza kadar askıda kalır
# (ölçüldü: 1,5 saat sessiz askı, SKILL §6.D D3).
KOK_CFG="$KOK_CFG" python3 - "$CFG" <<'PY'
import json, os, pathlib, sys
kok = pathlib.Path(os.environ["KOK_CFG"])
c = json.loads(kok.read_text()) if kok.exists() else {}
c["permission"] = {"bash": "allow", "edit": "allow", "external_directory": "allow", "webfetch": "deny", "websearch": "deny"}
pathlib.Path(sys.argv[1]).write_text(json.dumps(c, indent=2, ensure_ascii=False))
PY

# Rol kuralı talimatın ÜSTÜNE bindirilir — inceleyici kod yazmaz.
{ cat <<EOF
İNCELEYİCİ ROLÜ — bunu her şeyin üstünde tut:

Sen İNCELEYİCİSİN. KOD YAZMAZSIN. Ürün kaynak kodunu DEĞİŞTİRMEZSİN.
Yalnız şu köprü dosyalarını yazarsın:
  prompts/   reports/   CURRENT_STATE.md   ACIK_SORUNLAR.md   ARCHIVE_LOG.md
  .tur-faz-sonuc   (yol haritası kararı, varsa)

ZORUNLU ÇIKTI: sonraki turun promptunu HEM adlandırılmış dosyaya HEM
$AKTIF dosyasına yaz. Bunu yapmazsan döngü ilerleyemez ve tur boşa gider.

MUTLAK YASAK: commit atma, deploy etme, main'e push etme, reports/DONGU_GUNLUGU.md
dosyasına yazma (o dosya sürücünündür).
$([ -n "$HEDEF" ] && echo "Doğrulama için 'ssh $HEDEF' ile salt-okunur komut gönderebilirsin.")

ZAMAN VE TEST YÖNETİMİ: Tam test süiti (2000+ test) uzun sürer; tam süiti en fazla BİR kez çalıştır.
Hedefli testleri ve mutasyon testini doğrudan ilgili test dosyasıyla (ör. pytest tests/test_xxx.py -q) doğrula.
Gereksiz döngülerden kaçın; inceleme adımlarını tamamlayıp köprü dosyalarını gecikmeden yaz.

--- TALİMAT ---
EOF
  cat "$GIRDI"
} > "$ISTEM"

# --- süre nöbetçisi (macOS'ta timeout(1) yok) --------------------------------
. "$(dirname "${BASH_SOURCE[0]}")/../scripts/uyum.sh"
opencode_argv --auto --format json --model "$MODEL"
OPENCODE_CONFIG="$CFG" "${OC_ARGV[@]}" \
  "$(cat "$ISTEM")" < /dev/null >"$TMP" 2>"$ERR" &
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
  echo "İNCELEYİCİ SÜRE AŞIMI: ${SURE}s doldu, süreç öldürüldü" >&2
  rm -f "$TMP" "$ERR" "$CFG" "$ISTEM" "$TMP.timeout"; exit 6
fi

MODEL="$MODEL" ORC="$ORC" FIY_GIRDI="${TUR_FIYAT_INC_GIRDI:-}" FIY_CIKTI="${TUR_FIYAT_INC_CIKTI:-}" \
python3 - "$TMP" "$CIKTI" <<'PY'
import json, os, pathlib, sys

olay_yolu, cikti_yolu = sys.argv[1], sys.argv[2]
model = os.environ.get("MODEL", "?")

VARSAYILAN = {"qwen3.8-flash": (0.16, 0.47), "qwen3.8-max": (2.00, 6.00),
              # ollama bulut fiyatlari (10 Eyl 2026, kutuphane sayfasindan):
              "glm-5.3": (1.40, 4.40), "glm-5.3-flash": (0.30, 1.10),
              "kimi-k3": (3.00, 15.00), "kimi-k2.7-code": (0.60, 2.50),
              "deepseek-v4-flash": (0.28, 0.88)}
fg = fc = 0.0
# Model adi "saglayici/ad:etiket" gelir (ornek "ollama/glm-5.3:cloud"). endswith
# etiket yuzunden hic tutmuyordu; maliyet sessizce $0,00 basiliyordu (olculdu 10 Eyl).
_cip = model.split("/")[-1].split(":")[0]
for ad, (g, c) in VARSAYILAN.items():
    if _cip == ad or _cip.endswith(ad): fg, fc = g, c
if os.environ.get("FIY_GIRDI"): fg = float(os.environ["FIY_GIRDI"])
if os.environ.get("FIY_CIKTI"): fc = float(os.environ["FIY_CIKTI"])

metinler, hatalar = [], []
taze = yaz = oku = cik = akil = 0
for satir in open(olay_yolu, encoding="utf-8"):
    satir = satir.strip()
    if not satir: continue
    try: o = json.loads(satir)
    except Exception: continue
    t = o.get("type"); p = o.get("part", {}) or {}
    if t == "error":
        h = o.get("error", {}) or {}
        hatalar.append(f"{h.get('name','?')}: {(h.get('data') or {}).get('message','')}")
    elif t == "text" and p.get("text"):
        metinler.append(p["text"])
    elif t == "step_finish":
        tk = p.get("tokens", {}) or {}; ch = tk.get("cache", {}) or {}
        taze += tk.get("input", 0); cik += tk.get("output", 0); akil += tk.get("reasoning", 0)
        yaz += ch.get("write", 0); oku += ch.get("read", 0)

if hatalar:
    m = " | ".join(hatalar)
    print(f"İNCELEYİCİ HATASI: {m[:300]}", file=sys.stderr)
    s = m.lower()
    if any(w in s for w in ("quota", "rate limit", "usage limit", "insufficient", "arrears")):
        sys.exit(2)
    if any(w in s for w in ("unauthorized", "api key", "apikey", "authentication", "forbidden")):
        print("  → DASHSCOPE_API_KEY / ollama oturumunu denetle.", file=sys.stderr); sys.exit(5)
    sys.exit(3)

if int(os.environ.get("ORC", "0")) != 0:
    print(f"İNCELEYİCİ HATASI: opencode rc={os.environ['ORC']}", file=sys.stderr); sys.exit(3)

ozet = "\n".join(metinler).strip()
if not ozet:
    ozet = "(inceleyici sohbete özet yazmadı — dosyalara bak)"
sayac = taze + yaz + cik + akil
usd = (taze + yaz) / 1e6 * fg + (cik + akil) / 1e6 * fc
pathlib.Path(cikti_yolu).write_text(ozet, encoding="utf-8")
pathlib.Path(".tur-kullanim-inceleyici").write_text(f"{sayac} 0 {usd:.6f}\n", encoding="utf-8")
print(f"inceleyici: sayaç {sayac:,} · ${usd:.4f}", file=sys.stderr)
PY
rc=$?

# Rolün asıl çıktısı metin değil DOSYADIR: prompt yazılmadıysa bunu görünür kıl.
if [ "$rc" = 0 ]; then
  SONRA=$(md5 -q "$AKTIF" 2>/dev/null || md5sum "$AKTIF" 2>/dev/null | cut -d' ' -f1 || echo yok)
  if [ "$SONRA" = "$ONCEKI" ]; then
    echo "İNCELEYİCİ UYARISI: $AKTIF değişmedi — sonraki tur promptu üretilmemiş olabilir." >&2
    echo "  Sürücü bunu kısır döngü kapısında yakalar ve durur." >&2
  fi
fi

[ "$rc" -ne 0 ] && [ -s "$ERR" ] && sed 's/^/  opencode stderr: /' "$ERR" >&2
rm -f "$TMP" "$ERR" "$CFG" "$ISTEM"; exit $rc
