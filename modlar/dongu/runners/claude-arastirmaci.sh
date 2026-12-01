#!/usr/bin/env bash
# Araştırmacı / plancı adaptörü — web erişimli, kod yazmaz.
# Adaptör sözleşmesi: $1=girdi prompt dosyası  $2=yazılacak sohbet özeti
# Çıkış: 0=başarılı  2=kota  3=hata  5=kimlik
#
# TUR_ARASTIRMA_ROL=arastirmaci → web araması + okuma + kendi eksen dosyasını yazma
# TUR_ARASTIRMA_ROL=planci      → web yok, eksen dosyalarını okur, yeni fazları yazar
set -uo pipefail
_TUR_KAYNAK="${BASH_SOURCE[0]}"
while [ -L "$_TUR_KAYNAK" ]; do
  _TUR_BAG=$(readlink "$_TUR_KAYNAK") || exit 2
  case "$_TUR_BAG" in /*) _TUR_KAYNAK="$_TUR_BAG";;
    *) _TUR_KAYNAK="$(dirname "$_TUR_KAYNAK")/$_TUR_BAG";; esac
done
export TUR_BECERI_KOK="${TUR_BECERI_KOK:-$(cd "$(dirname "$_TUR_KAYNAK")/.." && pwd -P)}"
GIRDI="$1"; CIKTI="$2"
ROL="${TUR_ARASTIRMA_ROL:-arastirmaci}"
MODEL="${TUR_ARASTIRMA_MODEL:-sonnet}"
TMP=$(mktemp)

[ -s "$GIRDI" ] || { echo "girdi promptu boş: $GIRDI" >&2; rm -f "$TMP"; exit 3; }

EK="Sen ARAŞTIRMACISIN, kod yazmazsın. Ürün kaynak kodunu DEĞİŞTİRME.
Yol haritasına, prompts/ ve reports/ altına YAZMA. Commit atma, push etme, deploy etme.
Yazma iznin yalnız sana adı verilen çıktı dosyası içindir.
Kaynaksız iddia yazma: eriştiğin sayfayı yazarsın, erişemediğini yazmazsın.
Parola, anahtar, kimlik DEĞERİ hiçbir çıktıya girmez; varlığı yazılabilir."

ARACLAR=(Read Grep Glob Write)
if [ "$ROL" = "arastirmaci" ]; then
  ARACLAR+=(WebSearch WebFetch)
else
  EK="$EK
Bu oturumda web araması YOK. Yalnız eksen dosyalarındaki adayları eler ve yazarsın."
fi
ARACLAR+=("Bash(git log:*)" "Bash(git show:*)" "Bash(git diff:*)" "Bash(git status:*)" "Bash(ls:*)" "Bash(wc:*)")
for _k in ${TUR_ARASTIRMA_OLCUM:-rg grep find}; do ARACLAR+=("Bash($_k:*)"); done
for _v in .venv venv; do
  [ -x "$_v/bin/python" ] && ARACLAR+=("Bash($_v/bin/python:*)" "Bash($_v/bin/pytest:*)") && break
done
ARACLAR+=("Bash($TUR_BECERI_KOK/scripts/yol-haritasi.py:*)")

# Calisma dizini depo disinda (~/.tur-arastirma/...). Ajanin oraya yazabilmesi icin
# dizin acikca yetkilendirilmeli; yoksa Write reddedilir ve eksen ciktisi hic olusmaz.
# macOS bash 3.2: `set -u` altinda BOS dizi genisletmesi "unbound variable" verir;
# ${A[@]+"${A[@]}"} kalibi tek tasiyan yoldur. Satir devaminin ("\\") ardina yorum YAZILMAZ.
EKDIZIN=()
[ -n "${TUR_ARASTIRMA_IS:-}" ] && EKDIZIN=(--add-dir "$TUR_ARASTIRMA_IS")

claude -p --output-format json --model "$MODEL" --permission-mode acceptEdits \
  ${EKDIZIN[@]+"${EKDIZIN[@]}"} \
  --append-system-prompt "$EK" --allowed-tools "${ARACLAR[@]}" \
  < "$GIRDI" > "$TMP" 2>"$TMP.err"

python3 - "$TMP" "$CIKTI" <<'PY'
import json,sys,pathlib
try: d=json.load(open(sys.argv[1]))
except Exception as e: print(f"ayrıştırma hatası: {e}",file=sys.stderr); sys.exit(3)
if d.get("is_error"):
    mesaj=(d.get("result") or json.dumps(d))[:300]
    print(f"ARAŞTIRMACI HATASI: {mesaj}",file=sys.stderr)
    s=(mesaj+" "+json.dumps(d)).lower()
    if any(w in s for w in ("quota","rate limit","usage limit")): sys.exit(2)
    if any(w in s for w in ("authenticate","oauth","unauthorized","login")):
        print("  → Terminalde 'claude login' çalıştır.",file=sys.stderr); sys.exit(5)
    sys.exit(3)
u=d.get("usage",{}) or {}
taze=u.get("input_tokens",0); yaz=u.get("cache_creation_input_tokens",0)
oku=u.get("cache_read_input_tokens",0); cik=u.get("output_tokens",0)
c=d.get("total_cost_usd",0) or 0
govde=(d.get("result") or "").strip() or "(sohbet özeti boş)"
pathlib.Path(sys.argv[2]).write_text(govde+"\n",encoding="utf-8")
pathlib.Path(sys.argv[2]+".kullanim").write_text(f"{taze+yaz+cik} {c}\n",encoding="utf-8")
print(f"kullanım: sayaç {taze+yaz+cik:,} · ${c:.4f}",file=sys.stderr)
PY
rc=$?
[ "$rc" -ne 0 ] && [ -s "$TMP.err" ] && sed 's/^/  claude stderr: /' "$TMP.err" | head -20 >&2
rm -f "$TMP" "$TMP.err"; exit $rc
