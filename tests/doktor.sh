#!/usr/bin/env bash
# divan doktor — üç modun sağlık denetimi (ağ ve jeton kullanmaz).
ROOT="${DIVAN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
ok=0; bad=0
chk() { if eval "$2" >/dev/null 2>&1; then echo "  ✓ $1"; ok=$((ok+1)); else echo "  ✗ $1"; bad=$((bad+1)); fi; }
echo "Divan $(cat "$ROOT/VERSION") — doktor"
echo "dagit (route):"
chk "dagit.sh çalıştırılabilir" "[ -x '$ROOT/modlar/dagit/dagit.sh' ]"
chk "yönlendirme kuralları JSON geçerli" "python3 -c \"import json;json.load(open('$ROOT/modlar/dagit/references/yonlendirme-kurallari.json'))\""
chk "dagit.sh kullanım çıktısı (rc=64 yardım kodudur)" "'$ROOT/modlar/dagit/dagit.sh' --help 2>&1 | grep -q 'Kullanım'"
chk "bl (Alibaba CLI) kurulu" "command -v bl"
chk "codex kurulu" "command -v codex"
echo "dongu (loop):"
chk "tur giriş betiği" "[ -x '$ROOT/modlar/dongu/bin/tur' ]"
chk "proje profilleri okunur" "'$ROOT/modlar/dongu/bin/tur' liste"
chk "eski yol (skills/tur, skills/dongu) kalmamış" "! grep -rIqE 'skills/(tur|dongu|yonlendir)(/|\"| )' '$ROOT/modlar/dongu/profiller' '$ROOT/modlar/dongu/scripts' '$ROOT/modlar/dongu/bin'"
echo "koru (guard):"
chk "SkillSpector kurulu (.venv)" "[ -x '$ROOT/modlar/koru/.venv/bin/skillspector' ]"
chk "öz-test (zehirli örnek yakalanır)" "'$ROOT/modlar/koru/selftest.sh'"
echo "giriş:"
chk "divan ve diwan çalışır" "'$ROOT/divan' surum && '$ROOT/diwan' surum"
chk "eski ad reddedilir" "! '$ROOT/divan' tur-baslat"
echo "sonuç: $ok geçti, $bad başarısız"
[ "$bad" = 0 ]
