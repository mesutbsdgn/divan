#!/usr/bin/env bash
# divan dongu inceleyici-sec <PROJE> <model>   — inceleyici modelini değiştirir
# Örnek: tur-inceleyici-sec PROJEF flash   ·   tur-inceleyici-sec PROJEF max
set -euo pipefail
P="${1:?proje adı}"; M="${2:?model: flash | max | <tam-ad>}"
# Profil klasörü: TUR_PROFILLER (divan başlatıcısı kullanıcı yapılandırmasını verir), yoksa kod içindeki şablon klasörü.
KOKD="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
F="${TUR_PROFILLER:-$KOKD/profiller}/$P.env"
[ -f "$F" ] || { echo "Profil yok: $P" >&2; exit 1; }
case "$M" in
  flash) TAM="bailian-cli/qwen3.8-flash" ;;
  max)   TAM="bailian-cli/qwen3.8-max" ;;
  *)     TAM="$M" ;;
esac
sed -i.divan-bak "s|^TUR_INCELEYICI_MODEL=.*|TUR_INCELEYICI_MODEL=\"$TAM\"|" "$F" && rm -f "$F.divan-bak"   # BSD ve GNU sed ile uyumlu
echo "✓ $P inceleyicisi → $TAM"
grep -E "^TUR_INCELEYICI" "$F" | sed 's/^/  /'
