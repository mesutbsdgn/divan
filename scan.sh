#!/usr/bin/env bash
# Skill-Koru taraması. Varsayılan: yalnız statik analiz (--no-llm); hiçbir içerik dışarı gönderilmez.
#   ./scan.sh                       targets.txt içindeki dizinleri tarar
#   ./scan.sh dizin1 dizin2         verilen dizinleri tarar
#   ./scan.sh --each ~/.agents/skills   verilen dizinin HER alt dizinini ayrı skill olarak tarar
#   ./scan.sh --jobs 8 ...          paralel tarama sayısı (varsayılan 4)
#   ./scan.sh --llm ...             LLM semantik analizini de açar (içerik seçili sağlayıcıya gider)
# Raporlar reports/ altına JSON olarak yazılır (git'e girmez; yerel yolları ve skill içeriğini açığa çıkarabilir).
# Sembolik bağlar çözülür; aynı gerçek dizin bir kez taranır.
set -uo pipefail
cd "$(dirname "$0")"

[[ -x .venv/bin/skillspector ]] || { echo "Önce ./install.sh çalıştırın." >&2; exit 1; }

mode="--no-llm"; each=0; jobs=4; args=()
while (( $# > 0 )); do
  case "$1" in
    --llm) mode="" ;;
    --each) each=1 ;;
    --jobs) shift; jobs="${1:?--jobs bir sayı ister}" ;;
    *) args+=("$1") ;;
  esac
  shift
done

if (( ${#args[@]} == 0 )); then
  [[ -f targets.txt ]] || { echo "targets.txt yok. targets.example.txt dosyasını kopyalayıp düzenleyin veya dizin verin." >&2; exit 1; }
  while IFS= read -r line; do
    line="${line%%#*}"
    line="$(echo "$line" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
    [[ -n "$line" ]] && args+=("${line/#\~/$HOME}")
  done < targets.txt
fi

list="$(mktemp)"; trap 'rm -f "$list"' EXIT
for target in "${args[@]}"; do
  if [[ ! -d "$target" ]]; then echo "ATLANDI (dizin yok): $target" >&2; continue; fi
  if (( each )); then
    for sub in "$target"/*/; do [[ -d "$sub" ]] && (cd "$sub" && pwd -P); done >>"$list"
  else
    (cd "$target" && pwd -P) >>"$list"
  fi
done
sort -u "$list" -o "$list"

mkdir -p reports
total="$(wc -l <"$list" | tr -d ' ')"
echo "Taranacak benzersiz dizin: $total (paralel: $jobs, mod: ${mode:-llm})"
xargs -P "$jobs" -I{} ./scan-one.sh "$mode" reports {} <"$list" | sort | tee reports/scan.log | grep -c '^ok' | xargs -I{} echo "Tamamlanan: {}/$total"
grep '^HATA' reports/scan.log || true

.venv/bin/python summarize.py reports
