#!/usr/bin/env bash
# ARAŞTIRMACI / PLANCI adaptörü — OpenCode ile (herhangi bir sağlayıcı).
#
# Adaptör sözleşmesi: $1=girdi prompt dosyası  $2=yazılacak sohbet özeti
# Çıkış: 0=tamam  2=kota  3=hata  5=kimlik  6=süre aşımı
#
# Ajan kendi çıktı dosyasını (eksen-<slug>.md ya da yeni-fazlar.md) prompt içinde
# adı geçen yola KENDİSİ yazar. Bu adaptör yalnız ajanı çağırır.
#
# Model: TUR_ARASTIRMA_MODEL (sağlayıcı/model biçiminde, örn. bailian-cli/qwen3.8-max).
# DİKKAT: araştırmacı rolü WEB ERİŞİMİ ister. Sağlayıcının arama yeteneği yoksa bu
# adaptörü yalnız PLANCI rolünde kullan (TUR_ARASTIRMA_ROL=planci); o rol web istemez.
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
ROL="${TUR_ARASTIRMA_ROL:-arastirmaci}"
MODEL="${TUR_ARASTIRMA_MODEL:?TUR_ARASTIRMA_MODEL gerekli — ör. bailian-cli/qwen3.8-max}"
SURE="${TUR_ARASTIRMA_TIMEOUT:-3600}"
TMP=$(mktemp); ERR="$TMP.err"

[ -s "$GIRDI" ] || { echo "girdi promptu boş: $GIRDI" >&2; exit 3; }

EK="Sen ARAŞTIRMACISIN, kod yazmazsın. Ürün kaynak kodunu DEĞİŞTİRME.
Yol haritasına, prompts/ ve reports/ altına YAZMA. Commit atma, push etme, deploy etme.
Yazma iznin yalnız promptta adı verilen çıktı dosyası içindir.
Kaynaksız iddia yazma. Parola/anahtar DEĞERİ hiçbir çıktıya girmez."
[ "$ROL" = "planci" ] && EK="$EK
Bu oturumda web araması YOK. Yalnız eksen dosyalarındaki adayları eler ve yazarsın."

# macOS'ta timeout(1) yok; nöbetçi burada kurulur (bkz. opencode.sh aynı desen).
opencode run --dir "$PWD" --auto --format json --model "$MODEL" \
  "$EK

$(cat "$GIRDI")" >"$TMP" 2>"$ERR" &
PID=$!
( sayac=0
  while kill -0 "$PID" 2>/dev/null; do
    sleep 5; sayac=$((sayac+5))
    if [ "$sayac" -ge "$SURE" ]; then kill -TERM "$PID" 2>/dev/null; sleep 5
      kill -KILL "$PID" 2>/dev/null; touch "$TMP.timeout"; break; fi
  done ) >/dev/null 2>&1 &
BEKCI=$!
wait "$PID"; ORC=$?
{ kill "$BEKCI"; wait "$BEKCI"; } >/dev/null 2>&1

if [ -f "$TMP.timeout" ]; then
  echo "ARAŞTIRMACI SÜRE AŞIMI: ${SURE}s doldu" >&2
  rm -f "$TMP" "$ERR" "$TMP.timeout"; exit 6
fi

ORC="$ORC" python3 - "$TMP" "$CIKTI" <<'PY'
import json, os, sys, pathlib

# OpenCode olay akisi: satir basina bir JSON. Hata olaylari da ayni akista gelir.
# OLCULDU 12 Eyl 2026: "No API-key provided" (401) donen kosuda eski ayristirici
# ham metni icerik sanip rc=0 verdi; boru hatti o cop metni eksen dosyasi olarak
# yazacakti. Bu yuzden HAM METNE GERI DUSMEK YASAK: metin yoksa hata verilir.
metin, hatalar = "", []
for satir in open(sys.argv[1], encoding="utf-8", errors="replace"):
    satir = satir.strip()
    if not satir.startswith("{"):
        continue
    try: o = json.loads(satir)
    except Exception: continue
    if o.get("type") == "error" or "error" in o and isinstance(o.get("error"), dict):
        hatalar.append(json.dumps(o.get("error", o))[:400])
        continue
    for anahtar in ("text", "content", "message"):
        d = o.get(anahtar)
        if isinstance(d, str):
            metin += d

if hatalar:
    h = " ".join(hatalar).lower()
    print("ARAŞTIRMACI HATASI: " + hatalar[0][:200], file=sys.stderr)
    if any(w in h for w in ("quota", "rate limit", "usage limit", "429")): sys.exit(2)
    # 401 kimlik, 403 ise bu kurulumda süresi dolmuş sağlayıcı oturumu veya
    # modele/aboneliğe erişim reddi olarak ölçüldü. İkisi de otomatik yeniden
    # denemeyle düzelmez; kullanıcı sağlayıcı erişimini yenilemelidir.
    if any(w in h for w in (
        "api-key", "api key", "401", "403", "unauthorized", "authenticate",
        "access to model denied", "eligible for using the model",
    )):
        sys.exit(5)
    sys.exit(3)

metin = metin.strip()
if not metin:
    print("ARAŞTIRMACI HATASI: ajan metin üretmedi", file=sys.stderr)
    sys.exit(3)
if int(os.environ.get("ORC", "0")) != 0:
    print(f"ARAŞTIRMACI HATASI: opencode rc={os.environ['ORC']}", file=sys.stderr)
    sys.exit(3)

pathlib.Path(sys.argv[2]).write_text(metin + "\n", encoding="utf-8")
pathlib.Path(sys.argv[2] + ".kullanim").write_text("0 0\n", encoding="utf-8")

PY
rc=$?
[ "$rc" -ne 0 ] && [ -s "$ERR" ] && sed 's/^/  opencode stderr: /' "$ERR" | head -10 >&2
rm -f "$TMP" "$ERR"; exit $rc
