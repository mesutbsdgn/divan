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
set -uo pipefail
[ $# -gt 0 ] || { echo "kullanım: muhur-olcum-yerel.sh tests/<dosya>.py ..." >&2; exit 2; }

kok=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "⛔ git deposu değil: $PWD" >&2; exit 2; }
ana=$(dirname "$(git -C "$kok" rev-parse --path-format=absolute --git-common-dir)")
py="$kok/.venv/bin/python"; [ -x "$py" ] || py="$ana/.venv/bin/python"
[ -x "$py" ] || { echo "⛔ .venv yok ($kok · $ana)" >&2; exit 2; }
sha=$(git -C "$kok" rev-parse --short HEAD)

# 1) Tam paket — önce koşar, çıktısı kapının ayrıştırdığı akışa KARIŞMAZ
if [ -n "${TUR_MUHUR_TAM_PAKET_KOMUTU:-}" ] && [ -n "${TUR_MUHUR_TAM_PAKET_DOSYASI:-}" ]; then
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

# 2) Kabul testleri — HEAD'in geçici worktree'si
agac=$(mktemp -d "${TMPDIR:-/tmp}/tur-muhur.XXXXXX"); rmdir "$agac"
temizle(){ git -C "$kok" worktree remove --force "$agac" >/dev/null 2>&1; rm -rf "$agac"
           git -C "$kok" worktree prune >/dev/null 2>&1; }
trap temizle EXIT
git -C "$kok" worktree add --detach --quiet "$agac" HEAD || { echo "⛔ geçici worktree kurulamadı" >&2; exit 2; }
echo "worktree: $(git -C "$agac" rev-parse HEAD)"
cd "$agac" || exit 2
env -u STOCK_AI_DB_PATH -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE PYTHONDONTWRITEBYTECODE=1 \
  "$py" -m pytest -q -p no:cacheprovider "$@"
