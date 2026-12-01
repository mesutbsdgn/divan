#!/usr/bin/env bash
# tur-kayit — ortak Divan skill'inin bütün ajan uygulamalarında aynı kaynağa bağlı
# olduğunu salt-okunur biçimde doğrular.
set -uo pipefail
_TUR_KAYNAK="${BASH_SOURCE[0]}"
while [ -L "$_TUR_KAYNAK" ]; do
  _TUR_BAG=$(readlink "$_TUR_KAYNAK") || exit 2
  case "$_TUR_BAG" in /*) _TUR_KAYNAK="$_TUR_BAG";;
    *) _TUR_KAYNAK="$(dirname "$_TUR_KAYNAK")/$_TUR_BAG";; esac
done
export TUR_BECERI_KOK="${TUR_BECERI_KOK:-$(cd "$(dirname "$_TUR_KAYNAK")/.." && pwd -P)}"

# Divan: kanonik kök modların üstündeki klasördür (modlar/dongu → ../..)
KANONIK="${TUR_SKILL:-$(cd "$TUR_BECERI_KOK/../.." && pwd -P)}"
[ -d "$KANONIK" ] || { echo "kanonik skill dizini yok: $KANONIK" >&2; exit 1; }
KANONIK_GERCEK=$(cd "$KANONIK" && pwd -P)

if [ -L "$KANONIK" ]; then
  echo "HATA  kanonik yol sembolik bağ olmamalı: $KANONIK" >&2
  exit 1
fi

HATA=0
denetle(){
  ad="$1"; yol="$2"
  if [ ! -e "$yol" ]; then
    printf 'HATA  %-12s eksik: %s\n' "$ad" "$yol"
    HATA=$((HATA+1)); return
  fi
  gercek=$(cd "$yol" 2>/dev/null && pwd -P || true)
  if [ "$gercek" != "$KANONIK_GERCEK" ]; then
    printf 'HATA  %-12s farklı kaynak: %s\n' "$ad" "$gercek"
    HATA=$((HATA+1)); return
  fi
  printf 'TAMAM %-12s %s -> %s\n' "$ad" "$yol" "$gercek"
}

echo "kanonik: $KANONIK_GERCEK"
denetle "Claude"       "$HOME/.claude/skills/divan"
denetle "Codex/GPT"    "$HOME/.codex/skills/divan"
denetle "Antigravity"  "$HOME/.gemini/config/skills/divan"
denetle "OpenCode"     "$HOME/.config/opencode/skills/divan"
denetle "OpenClaw"     "$HOME/.openclaw/skills/divan"

[ "$HATA" -eq 0 ] || { echo "$HATA bağlantı hatalı." >&2; exit 1; }
echo "Tek kaynak doğrulandı: bir uygulamadaki içerik değişikliği hepsinde görünür."
