#!/usr/bin/env bash
# MÜHÜR ÖLÇÜMÜ (YEREL) — muhur-kapili-inceleyici.sh için TUR_MUHUR_OLCUM_KOMUTU. 18 Eyl 2026.
#
#   muhur-olcum-yerel.sh tests/test_a.py tests/test_b.py
#
# ⚠️ NİÇİN VAR. Kapının varsayılan ölçüm komutu (tools/test_uzak.sh) PROJEF'e özgüdür:
# kodu sunucuya itip orada ölçer. PROJEC gibi testleri Mac'te koşan projelerin eşdeğeri
# yoktu; kapı bu projelerde "kabulde pytest yok" diyerek HİÇ ÖLÇMEDEN geçiyordu
# (kabul satırları `test_kos.sh` değil `pytest tests/...` biçiminde — ölçüldü: PROJEC
# defterinde 157 kabul satırı, hiçbiri test_kos.sh değil).
#
# NE YAPAR:
#   1. (isteğe bağlı) TUR_MUHUR_TAM_PAKET_KOMUTU verilmişse tam paketi koşar ve
#      TUR_MUHUR_TAM_PAKET_DOSYASI'na "## Tam paket — HEAD <sha> · N passed / M failed / E error"
#      satırını yazar. Kapı bu satırı okuyup komşu test gerilemesini yakalar.
#   2. Kabul testlerini HEAD'in GEÇİCİ worktree'sinde koşar: çalışma ağacındaki commit'siz
#      değişiklik sonucu boyamaz, git dışı gerçek veri (data/, runtime/) orada yoktur.
#   3. "worktree: <sha>" basar — kapı ölçülen ağacın HEAD olduğunu buradan doğrular.
#      Kabul çıktısı EN SONA basılır: kapı son pytest özet satırını okur.
#
# Yorumlayıcı: projenin .venv'i (worktree'de yoksa ana checkout'unki). Çıplak python3
# eksik paketle sahte kırmızı üretir (ölçüldü 11 Eyl, PROJEC: 39 toplama hatası).
#
# 19 Eyl 2026 — `--yalniz-tam-paket`: yalnız 1. adımı koşar (kabul testi yok). Mühür kapısı her tur
# sonunda bunu çağırır (TUR_MUHUR_HER_TUR_TAM_PAKET=1). Aynı HEAD bu turda zaten ölçüldüyse tam paket
# YENİDEN koşulmaz (dosyanın ilk satırı HEAD'i taşır) — "bitti" turunda çift ~4 dk ödenmez.
set -uo pipefail
YALNIZ_TP=0; [ "${1:-}" = "--yalniz-tam-paket" ] && { YALNIZ_TP=1; shift; }
[ $# -gt 0 ] || [ "$YALNIZ_TP" = 1 ] || { echo "kullanım: muhur-olcum-yerel.sh [--yalniz-tam-paket] tests/<dosya>.py ..." >&2; exit 2; }

kok=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "⛔ git deposu değil: $PWD" >&2; exit 2; }
ana=$(dirname "$(git -C "$kok" rev-parse --path-format=absolute --git-common-dir)")
py="$kok/.venv/bin/python"; [ -x "$py" ] || py="$ana/.venv/bin/python"
[ -x "$py" ] || { echo "⛔ .venv yok ($kok · $ana)" >&2; exit 2; }
sha=$(git -C "$kok" rev-parse --short HEAD)

# 1) Tam paket — önce koşar, çıktısı kapının ayrıştırdığı akışa KARIŞMAZ
tp_ilk=$(head -1 "$kok/${TUR_MUHUR_TAM_PAKET_DOSYASI:-/yok}" 2>/dev/null || true)
if [ -n "${TUR_MUHUR_TAM_PAKET_KOMUTU:-}" ] && [ -n "${TUR_MUHUR_TAM_PAKET_DOSYASI:-}" ] \
   && printf '%s' "$tp_ilk" | grep -q "HEAD ${sha:0:7}"; then
  echo "[muhur-olcum] tam paket bu HEAD'de zaten ölçüldü (${sha:0:7}) — yeniden koşulmadı" >&2
elif [ -n "${TUR_MUHUR_TAM_PAKET_KOMUTU:-}" ] && [ -n "${TUR_MUHUR_TAM_PAKET_DOSYASI:-}" ]; then
  tp_log=$(mktemp)
  ( cd "$kok" && eval "$TUR_MUHUR_TAM_PAKET_KOMUTU" ) >"$tp_log" 2>&1
  ozet=$(grep -E '\bin [0-9.]+s\b' "$tp_log" | grep -E 'passed|failed|error' | tail -1)
  say(){ printf '%s' "$ozet" | grep -oE "[0-9]+ $1" | grep -oE '[0-9]+' || echo 0; }
  mkdir -p "$(dirname "$kok/$TUR_MUHUR_TAM_PAKET_DOSYASI")"
  if [ -n "$ozet" ]; then
    satir="## Tam paket — HEAD $sha · $(say passed) passed / $(say failed) failed / $(say error) error"
  else
    satir="## Tam paket — HEAD $sha · 0 passed / 0 failed / 1 error (özet satırı yok — komut koşmadı)"
  fi
  { echo "$satir"; echo; echo "- ölçüm: $(date '+%F %T') · komut: \`$TUR_MUHUR_TAM_PAKET_KOMUTU\`";
    echo "- özet: ${ozet:-yok}"; echo; echo '```'; tail -20 "$tp_log"; echo '```'; } \
    > "$kok/$TUR_MUHUR_TAM_PAKET_DOSYASI"
  echo "[muhur-olcum] tam paket: ${ozet:-ÖZET YOK}" >&2
  rm -f "$tp_log"
fi

if [ "$YALNIZ_TP" = 1 ]; then
  ilk=$(head -1 "$kok/${TUR_MUHUR_TAM_PAKET_DOSYASI:-/yok}" 2>/dev/null || true)
  printf '%s' "$ilk" | grep -qE "HEAD ${sha:0:7} · [1-9][0-9]* passed / 0 failed / 0 error" && exit 0 || exit 1
fi

# 2) Kabul testleri — HEAD'in geçici worktree'si
# Ağaç ile testlerin TMPDIR'i KARDEŞ dizindir: bazı projeler "canlı DB yolu" reddini "yol sistem
# geçici dizininin altında mı" diye yapar; ağaç $TMPDIR altındaysa data/ yolu geçici sayılır ve
# red testi yanlışlıkla kırmızı olur (ölçüldü 25 Eyl 2026, PROJEC F08:
# test_canli_db_yolu_yapisal_red ana ağaçta yeşil, mühür ağacında kırmızı).
gecici=$(CDPATH='' cd -- "$(mktemp -d "${TMPDIR:-/tmp}/tur-muhur.XXXXXX")" && pwd -P)
agac="$gecici/agac"; mkdir "$gecici/tmp"
temizle(){ git -C "$kok" worktree remove --force "$agac" >/dev/null 2>&1; rm -rf "$gecici"
           git -C "$kok" worktree prune >/dev/null 2>&1; }
trap temizle EXIT
git -C "$kok" worktree add --detach --quiet "$agac" HEAD || { echo "⛔ geçici worktree kurulamadı" >&2; exit 2; }
echo "worktree: $(git -C "$agac" rev-parse HEAD)"
cd "$agac" || exit 2
env -u STOCK_AI_DB_PATH -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE PYTHONDONTWRITEBYTECODE=1 \
  TMPDIR="$gecici/tmp" "$py" -m pytest -q -p no:cacheprovider "$@"
