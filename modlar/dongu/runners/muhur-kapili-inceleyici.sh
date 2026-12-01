#!/usr/bin/env bash
# MÜHÜR KAPILI İNCELEYİCİ — asıl inceleyiciyi sarar, "bitti" mührünü ÖLÇÜMLE doğrular. 18 Eyl 2026.
#
# Adaptör sözleşmesi (inceleyiciyle aynı): $1=talimat dosyası  $2=yazılacak sohbet özeti
# Çıkış: asıl inceleyicinin çıkış kodu (0 · 2 · 3 · 4 · 5 · 6). Kapı çıkış kodunu DEĞİŞTİRMEZ;
# yalnız `.tur-faz-sonuc` satırını düzeltir — döngü durmaz, mühür atılmaz.
#
# ⚠️⚠️ NİÇİN VAR. "Hangi ağaç?" hatası iki yönden ölçüldü:
#   · 10–17 Eyl (Gemini dönemi): kod iki ağaca yazıldı — sunucuda 142, Mac'te 140 bayat
#     kopya; DeepSeek inceleyici OpenClaw'un kendi klasöründe (~/.openclaw/workspace) koştu,
#     "yazdım" dediği işleri kendi özeti "doğrulanamayan" diye işaretledi.
#   · 18 Eyl: kod Mac'e taşınınca inceleyici notu testi sunucunun `main` ağacında
#     koşturuyordu — uygulayıcının kodunu değil ESKİ kodu ölçecekti.
# Kural yazmak ikisini de durdurmadı ("KOD BU MAC'TE DEĞİL" notu büyük harfle yazılıydı).
# Bu kapı mührü inceleyicinin SÖZÜNE değil, betiğin KENDİ ölçümüne bağlar: inceleyici
# `F<n> bitti` yazarsa, fazın `kabul:` satırındaki pytest dosyaları HEAD üzerinde yeniden
# koşulur ve ölçülen ağacın commit'i HEAD'e eşit olmalıdır. Tutmazsa karar `devam`a iner.
#
# Ölçülemeyen durum (kabulde pytest yok) mührü DURDURMAZ ama satıra "yeniden ölçülmedi"
# yazar: görünmez güvence yerine görünür boşluk.
#
# Profil:  TUR_INCELEYICI_RUNNER=<bu dosya>
#          TUR_INCELEYICI_ASIL_RUNNER=<asıl inceleyici adaptörü>   (zorunlu)
#          TUR_MUHUR_OLCUM_KOMUTU="bash tools/test_uzak.sh"        (varsayılan)
#          TUR_YOL_HARITASI=<defter yolu>                          (zorunlu)
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/scripts/faz-kimlik.sh" || exit 2
ASIL="${TUR_INCELEYICI_ASIL_RUNNER:-}"
OLCUM="${TUR_MUHUR_OLCUM_KOMUTU:-bash tools/test_uzak.sh}"
DEFTER="${TUR_YOL_HARITASI:-}"
KARAR=".tur-faz-sonuc"
GUNLUK="reports/muhur-kapisi.log"

[ -n "$ASIL" ] && [ -x "$ASIL" ] || { echo "TUR_INCELEYICI_ASIL_RUNNER yok ya da çalıştırılamaz: '$ASIL'" >&2; exit 3; }
[ -n "$DEFTER" ] && [ -f "$DEFTER" ] || { echo "TUR_YOL_HARITASI yok: '$DEFTER'" >&2; exit 3; }

# Görev kanıtı ilk incelemeye yetişir; model ölçüm yapmak zorunda kalmaz.
if [ -n "${TUR_GOREV_SOZLESME:-}" ]; then
  python3 -I "$(cd "$(dirname "$0")/.." && pwd -P)/scripts/gorev-muhur.py" --olc || exit 3
fi
"$ASIL" "$@"; rc=$?
[ "$rc" -eq 0 ] || exit "$rc"

# Görev sözleşmesi genel bir kabul komutudur; pytest çıktısına bağımlı değildir.
# Eski faz yolu ve ölçüm sözleşmesi olduğu gibi kalır.
if [ -n "${TUR_GOREV_SOZLESME:-}" ]; then
  exec python3 -I "$(cd "$(dirname "$0")/.." && pwd -P)/scripts/gorev-muhur.py" "$2"
fi

# 19 Eyl 2026 — HER TUR TAM PAKET (isteğe bağlı, TUR_MUHUR_HER_TUR_TAM_PAKET=1). Tam paket yalnız
# "bitti" kararında ölçülüyordu. Ölçüldü (PROJEC F06, Tur290/291): "devam" turları beyansız iki
# skip ekledi, 3 test kırmızıya döndü, birkaç tur kimse fark etmedi; push kancası yakaladı.
# Artık her tur sonunda HEAD ölçülür (aynı HEAD ikinci kez koşulmaz). Kırmızıysa ACIK_SORUNLAR.md'ye
# en üst öncelik yazılır; art arda TUR_MUHUR_KIRMIZI_DUR (varsayılan 2) tur kırmızı kalırsa .tur-DUR
# konur — kırmızı ağaç üstüne iş yığılmasın. Kararı ve çıkış kodunu DEĞİŞTİRMEZ.
if [ "${TUR_MUHUR_HER_TUR_TAM_PAKET:-0}" = 1 ] && [ -n "${TUR_MUHUR_TAM_PAKET_DOSYASI:-}" ] \
   && [ -n "${TUR_MUHUR_TAM_PAKET_KOMUTU:-}" ]; then
  mkdir -p reports
  bash "$(cd "$(dirname "$0")/.." && pwd)/scripts/muhur-olcum-yerel.sh" --yalniz-tam-paket >/dev/null 2>&1; ht_rc=$?
  HT_SHA="$(git rev-parse --short HEAD)"
  HT_SATIR="$(grep -m1 -E '^## Tam paket — HEAD' "$TUR_MUHUR_TAM_PAKET_DOSYASI" 2>/dev/null || true)"
  HT_SAYAC=".tur-tam-paket-kirmizi"
  if [ "$ht_rc" -eq 0 ]; then
    rm -f "$HT_SAYAC"
    printf '%s · tur sonu tam paket ✓ · %s\n' "$(date '+%F %T')" "${HT_SATIR#\#\# }" >> "$GUNLUK"
  else
    HT_N=$(( $(cat "$HT_SAYAC" 2>/dev/null || echo 0) + 1 )); echo "$HT_N" > "$HT_SAYAC"
    printf '%s · tur sonu tam paket ✗ (%s. ardışık) · %s\n' "$(date '+%F %T')" "$HT_N" "${HT_SATIR:-özet yok}" >> "$GUNLUK"
    printf '\n## ⚠ TAM PAKET KIRMIZI — HEAD `%s` (%s, %s. ardışık tur)\n\n- %s\n- Sonraki tur ÖNCE bunu onarmalı: kırmızı ağaç üstüne yeni iş yığılmaz. Ayrıntı `%s`.\n' \
      "$HT_SHA" "$(date '+%F %R')" "$HT_N" "${HT_SATIR:-tam paket özeti yok — ölçüm koşmadı}" "$TUR_MUHUR_TAM_PAKET_DOSYASI" >> ACIK_SORUNLAR.md
    if [ "$HT_N" -ge "${TUR_MUHUR_KIRMIZI_DUR:-2}" ]; then
      touch .tur-DUR
      printf -- '- ⛔ %s tur üst üste kırmızı → `.tur-DUR` kondu; döngü bu turdan sonra temiz durur. İnsan bakmalı.\n' "$HT_N" >> ACIK_SORUNLAR.md
      echo "mühür kapısı: tam paket $HT_N tur üst üste kırmızı → .tur-DUR" >&2
    fi
  fi
fi
[ -s "$KARAR" ] || exit 0                       # karar yok → kapılanacak mühür yok

SATIR="$(head -1 "$KARAR")"
FID="$(printf '%s' "$SATIR" | grep -oE "^${FAZ_KIMLIK_ERE}" || true)"
HUKUM="$(printf '%s' "$SATIR" | awk '{print $2}')"
[ -n "$FID" ] && [ "$HUKUM" = "bitti" ] || exit 0   # yalnız "bitti" kapılanır

# Fazın kabul satırından pytest dosyalarını çıkar (defterden — tek kaynak)
# 18 Eyl 2026 — TUR_MUHUR_KABUL_DESENI: kabulde test dosyalarından önce gelen komut deseni.
# Varsayılan `test_kos\.sh` (PROJEF). PROJEC kabulleri `pytest tests/...` yazar; desen
# verilmezse kapı orada HİÇ ÖLÇMEDEN geçerdi ("kabulde pytest yok"). Diğer projeler etkilenmez.
TESTLER="$(FID="$FID" DESEN="${TUR_MUHUR_KABUL_DESENI:-test_kos\.sh}" python3 - "$DEFTER" <<'PY'
import os, re, sys
t = open(sys.argv[1], encoding="utf-8").read()
fid = os.environ["FID"]
m = re.search(r"^## \[.\] " + re.escape(fid) + r" .*?(?=^## \[|\Z)", t, re.M | re.S)
if not m:
    sys.exit(0)
kabul = next((s for s in m.group(0).splitlines() if s.startswith("- kabul:")), "")
yollar = []
for grup in re.findall(r"(?:" + os.environ["DESEN"] + r")((?:\s+tests/[\w/.\-]+\.py(?:::[\w\[\]\-]+)?)+)", kabul):
    yollar += grup.split()
print(" ".join(dict.fromkeys(yollar)))
PY
)"

HEAD_SHA="$(git rev-parse --short HEAD)"
DAMGA="$(date '+%F %T')"
mkdir -p reports

if [ -z "$TESTLER" ]; then
  printf '%s · mühür kapısı: kabul satırında pytest yok — HEAD %s yeniden ölçülmedi\n' \
    "$SATIR" "$HEAD_SHA" > "$KARAR"
  printf '%s · %s · bitti · ÖLÇÜLMEDİ (kabulde pytest yok) · HEAD %s\n' "$DAMGA" "$FID" "$HEAD_SHA" >> "$GUNLUK"
  exit 0
fi

CIKTI="$(mktemp)"; trap 'rm -f "$CIKTI"' EXIT
# shellcheck disable=SC2086
$OLCUM $TESTLER >"$CIKTI" 2>&1; olcum_rc=$?

read -r GECEN DUSEN HATA OLCULEN <<EOF2
$(python3 - "$CIKTI" <<'PY'
import re, sys
t = open(sys.argv[1], encoding="utf-8", errors="replace").read()
ozet = [s for s in t.splitlines() if re.search(r"\bin [\d.]+s\b", s) and re.search(r"passed|failed|error|no tests ran", s)]
son = ozet[-1] if ozet else ""
say = lambda k: int((re.search(r"(\d+) " + k, son) or [0, 0])[1])
wt = re.findall(r"worktree:\s*([0-9a-f]{7,40})", t)
print(say("passed"), say("failed"), say("error"), wt[-1] if wt else "yok")
PY
)
EOF2

# TAM PAKET (18 Eyl 2026, isteğe bağlı): TUR_MUHUR_TAM_PAKET_DOSYASI verilirse o dosyadaki
# "## Tam paket — HEAD <sha> · N passed / M failed / E error" satırı okunur. Aynı HEAD'de kırmızıysa
# faz "bitti" olamaz — kendi testi yeşil olsa bile komşu testleri kırmıştır (ölçüldü: F55/F56/F235/F242).
TP_NOT=""; TP_KIRMIZI=0
if [ -n "${TUR_MUHUR_TAM_PAKET_DOSYASI:-}" ]; then
  TP_SATIR="$(grep -m1 -E '^## Tam paket — HEAD' "$TUR_MUHUR_TAM_PAKET_DOSYASI" 2>/dev/null || true)"
  TP_SHA="$(printf '%s' "$TP_SATIR" | grep -oE 'HEAD [0-9a-f]{7,40}' | awk '{print $2}')"
  TP_D="$(printf '%s' "$TP_SATIR" | grep -oE '[0-9]+ failed' | grep -oE '[0-9]+')"
  TP_E="$(printf '%s' "$TP_SATIR" | grep -oE '[0-9]+ error' | grep -oE '[0-9]+')"
  if [ -z "$TP_SHA" ] || [ "${TP_SHA:0:7}" != "${HEAD_SHA:0:7}" ]; then
    TP_NOT=" · tam paket HEAD'de ölçülmedi (paket: ${TP_SHA:-yok})"
  elif [ "${TP_D:-0}" -gt 0 ] || [ "${TP_E:-0}" -gt 0 ]; then
    TP_KIRMIZI=1
  else
    TP_NOT=" · tam paket ✓ (${TP_D:-0} failed)"
  fi
fi

if [ "$olcum_rc" -eq 0 ] && [ "${DUSEN:-1}" -eq 0 ] && [ "${HATA:-1}" -eq 0 ] \
   && [ "${GECEN:-0}" -gt 0 ] && [ "${OLCULEN:0:7}" = "${HEAD_SHA:0:7}" ] && [ "$TP_KIRMIZI" -eq 0 ]; then
  printf '%s · mühür kapısı ✓ HEAD %s yeniden ölçüldü: %s passed/0 failed%s\n' \
    "$SATIR" "$HEAD_SHA" "$GECEN" "$TP_NOT" > "$KARAR"
  printf '%s · %s · bitti ✓ · HEAD %s · ölçülen %s · %s passed/0 failed\n' \
    "$DAMGA" "$FID" "$HEAD_SHA" "$OLCULEN" "$GECEN" >> "$GUNLUK"
  exit 0
fi

SEBEP="rc=$olcum_rc · ${GECEN:-?} passed/${DUSEN:-?} failed/${HATA:-?} error · ölçülen ağaç ${OLCULEN:-yok}, HEAD $HEAD_SHA"
[ "$TP_KIRMIZI" -eq 1 ] && SEBEP="$SEBEP · TAM PAKET KIRMIZI: ${TP_D:-0} failed/${TP_E:-0} error (komşu testler kırıldı)"
printf '%s devam · mühür kapısı ✗ — inceleyici "bitti" dedi ama kabul testi HEAD üzerinde yeniden koşulunca tutmadı (%s); ayrıntı %s\n' \
  "$FID" "$SEBEP" "$GUNLUK" > "$KARAR"
{
  printf '%s · %s · bitti → DEVAM ✗ · %s · testler: %s\n' "$DAMGA" "$FID" "$SEBEP" "$TESTLER"
  grep -E "passed|failed|error|Error|worktree:|UZAK TEST|⛔|⚠️" "$CIKTI" | tail -15 | sed 's/^/    /'
} >> "$GUNLUK"
printf '\n## ⚠ MÜHÜR KAPISI — %s (%s)\n\n- İnceleyici `bitti` dedi; kabul testi HEAD `%s` üzerinde yeniden koşuldu ve tutmadı: %s.\n- Faz `devam`da kaldı. Sonraki tur önce bu fazı onarmalı. Ayrıntı: `%s`.\n' \
  "$FID" "$(date +%F)" "$HEAD_SHA" "$SEBEP" "$GUNLUK" >> ACIK_SORUNLAR.md
echo "mühür kapısı: $FID bitti → devam ($SEBEP)" >&2
exit 0
