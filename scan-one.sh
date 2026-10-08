#!/usr/bin/env bash
# scan.sh tarafından paralel çağrılan tek-skill tarayıcı: scan-one.sh <mod> <rapor-dizini> <hedef>
set -uo pipefail
cd "$(dirname "$0")"

mode="$1"; out_dir="$2"; target="$3"
real="$(cd "$target" 2>/dev/null && pwd -P || echo "$target")"
id="$(printf '%s' "$real" | shasum | cut -c1-8)"
name="$(basename "$real")-${id}"

# shellcheck disable=SC2086
if .venv/bin/skillspector scan "$real" $mode --format json --output "${out_dir}/${name}.json" >/dev/null 2>"${out_dir}/${name}.err"; then
  rm -f "${out_dir}/${name}.err"
fi
# SkillSpector bulgu varsa sıfırdan farklı kodla çıkabilir; rapor dosyası varlığı başarıdır.
[[ -s "${out_dir}/${name}.json" ]] && echo "ok  $real" || echo "HATA $real"
