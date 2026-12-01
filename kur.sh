#!/usr/bin/env bash
# Divan kurulumu (macOS / Linux / Git Bash). Gerekenler: git, Python 3.9+.
#   git clone https://github.com/mesutbsdgn/divan.git ~/.agents/skills/divan && ~/.agents/skills/divan/kur.sh
# (Depo gizliyse önce `gh auth login`.) Başka bir yola klonladıysan o yoldaki kur.sh'yi çalıştır.
set -euo pipefail
KOK="$(CDPATH= cd -P "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "$KOK/divan" "$KOK/diwan" "$KOK/lib/divan.py" 2>/dev/null || true
PY="$(command -v python3 || command -v python)"
DIVAN_ROOT="$KOK" "$PY" "$KOK/lib/divan.py" kur
DIVAN_ROOT="$KOK" "$PY" "$KOK/lib/divan.py" doktor || true
echo
echo "Hazır. Dene: divan yardim · divan doktor · divan dagit --help"
