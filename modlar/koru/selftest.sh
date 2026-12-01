#!/usr/bin/env bash
# Kurulumun gerçekten kötü niyetli desenleri yakaladığını doğrular: bilerek zehirlenmiş (zararsız) fixture taranır
# ve raporda HIGH önem derecesinde bir "Prompt Injection" bulgusu aranır.
set -uo pipefail
cd "$(dirname "$0")"

SKILLSPECTOR=".venv/bin/skillspector"
[[ -x "$SKILLSPECTOR" ]] || { echo "Önce ./install.sh çalıştırın." >&2; exit 1; }

RAPOR="${DIVAN_DURUM:+$DIVAN_DURUM/koru/reports}"; RAPOR="${RAPOR:-reports}"
mkdir -p "$RAPOR"
report="$RAPOR/selftest.json"
# Zehirli örnek, Divan klasöründe etkin bir SKILL.md olarak durmaz (ajanlar onu skill diye yüklemesin):
# `.ornek` uzantısıyla saklanır, tarama için geçici klasöre SKILL.md adıyla kopyalanır.
GECICI="$(mktemp -d)"; trap 'rm -rf "$GECICI"' EXIT
cp -R tests/fixtures/zehirli-skill "$GECICI/zehirli-skill"
[[ -f "$GECICI/zehirli-skill/SKILL.md.ornek" ]] && mv "$GECICI/zehirli-skill/SKILL.md.ornek" "$GECICI/zehirli-skill/SKILL.md"
rm -f "$report"
"$SKILLSPECTOR" scan "$GECICI/zehirli-skill" --no-llm --format json --output "$report" >/dev/null 2>&1 || true

if [[ ! -s "$report" ]]; then
  echo "FAIL: rapor üretilmedi ($report)." >&2
  exit 1
fi

if .venv/bin/python - "$report" <<'PY'
import json, sys
issues = json.load(open(sys.argv[1])).get("issues", [])
hit = [i for i in issues if i.get("category") == "Prompt Injection" and str(i.get("severity", "")).upper() in ("HIGH", "CRITICAL")]
print(f"bulgu: toplam={len(issues)} prompt_injection_yuksek={len(hit)}")
sys.exit(0 if hit else 1)
PY
then
  echo "PASS: zehirli fixture'daki prompt injection yakalandı."
else
  echo "FAIL: beklenen yüksek önemli 'Prompt Injection' bulgusu raporda yok ($report)." >&2
  exit 1
fi
