#!/usr/bin/env bash
# Divan kurulumu (macOS · Linux · Windows Git Bash/WSL). Tek satır:
#   curl -fsSL https://raw.githubusercontent.com/mesutbsdgn/divan/main/install.sh | bash
# Seçenekler:  --dir YOL (varsayılan ~/.agents/skills/divan) · --ref DAL|ETİKET · --no-link (ajan/PATH bağlantısı yok) · --check (yalnız ön koşulları denetle)
# Ortam: DIVAN_REPO (varsayılan https://github.com/mesutbsdgn/divan.git; yerel yol da olur)
set -euo pipefail
REPO="${DIVAN_REPO:-https://github.com/mesutbsdgn/divan.git}"
DIR="${DIVAN_HOME:-$HOME/.agents/skills/divan}"; REF="main"; LINK=1; CHECK=0
while [ $# -gt 0 ]; do case "$1" in
  --dir) DIR="$2"; shift 2;; --ref) REF="$2"; shift 2;; --no-link) LINK=0; shift;; --check) CHECK=1; shift;;
  -h|--help) sed -n 2,7p "$0"; exit 0;; *) echo "install.sh: bilinmeyen seçenek $1" >&2; exit 64;; esac; done

yok=0
need() { command -v "$1" >/dev/null 2>&1 && printf '  ✓ %s\n' "$1" || { printf '  ✗ %s YOK — %s\n' "$1" "$2"; yok=1; }; }
echo "Divan ön koşulları:"
need git "git gerekir (https://git-scm.com)"
need bash "bash gerekir (Windows: Git for Windows ya da WSL)"
PY=""; for c in python3 python; do command -v "$c" >/dev/null 2>&1 && PY="$c" && break; done
if [ -n "$PY" ] && "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'; then
  printf '  ✓ %s (%s)\n' "$PY" "$("$PY" -c 'import sys; print(sys.version.split()[0])')"
else printf '  ✗ Python 3.9+ YOK — https://www.python.org\n'; yok=1; fi
echo "İsteğe bağlı (yalnız kullanacağın modeller için): claude · codex · agy (Antigravity) · opencode · bl (Alibaba) — eksik olması kurulumu engellemez."
for c in claude codex agy opencode bl; do { command -v "$c" >/dev/null 2>&1 || [ -x "$HOME/.gemini/bin/$c" ]; } && printf '  · %s bulundu\n' "$c" || printf '  · %s yok\n' "$c"; done
[ "$yok" = 0 ] || { echo "Zorunlu bileşen eksik; kurulum yapılmadı." >&2; exit 1; }
[ "$CHECK" = 1 ] && { echo "Ön koşullar tamam."; exit 0; }

mkdir -p "$(dirname "$DIR")"
if [ -d "$DIR/.git" ]; then
  echo "Mevcut kurulum güncelleniyor: $DIR"
  git -C "$DIR" fetch --quiet --tags origin && git -C "$DIR" checkout --quiet "$REF" && { git -C "$DIR" pull --ff-only --quiet origin "$REF" 2>/dev/null || true; }
elif [ -e "$DIR" ]; then
  echo "install.sh: $DIR var ve git deposu değil; başka --dir ver ya da sil." >&2; exit 1
else
  echo "İndiriliyor: $REPO → $DIR"
  git clone --quiet "$REPO" "$DIR"
  git -C "$DIR" checkout --quiet "$REF"
fi
chmod +x "$DIR/divan" "$DIR/diwan" "$DIR/kur.sh" 2>/dev/null || true
if [ "$LINK" = 1 ]; then "$DIR/kur.sh"; else "$DIR/divan" surum; fi
echo; echo "Kuruldu: $("$DIR/divan" surum). Dene:  divan doktor   ·   divan hedefler   ·   divan yardim"
