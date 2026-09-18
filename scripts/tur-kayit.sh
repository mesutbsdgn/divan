#!/usr/bin/env bash
# tur-kayit — ortak tur skill'inin bütün ajan uygulamalarında aynı kaynağa bağlı
# olduğunu salt-okunur biçimde doğrular.
set -uo pipefail

KANONIK="${TUR_SKILL:-$HOME/.agents/skills/tur}"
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
denetle "Claude"       "$HOME/.claude/skills/tur"
denetle "Codex/GPT"    "$HOME/.codex/skills/tur"
denetle "Antigravity"  "$HOME/.gemini/config/skills/tur"
denetle "OpenCode"     "$HOME/.config/opencode/skills/tur"
denetle "OpenClaw"     "$HOME/.openclaw/skills/tur"

[ "$HATA" -eq 0 ] || { echo "$HATA bağlantı hatalı." >&2; exit 1; }
echo "Tek kaynak doğrulandı: bir uygulamadaki içerik değişikliği hepsinde görünür."
