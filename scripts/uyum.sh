#!/usr/bin/env bash
# uyum.sh — macOS / Linux uyum katmanı. Kaynak olarak yüklenir (. uyum.sh).
# Her işlev yalnız ilgili komut varsa onu çağırır; hiçbiri yoksa sessizce geçer.

# tur_bildir BASLIK MESAJ [ALTBASLIK] — masaüstü bildirimi
tur_bildir() {
  local b="$1" m="$2" a="${3:-}"
  if command -v osascript >/dev/null 2>&1; then
    osascript -e "display notification \"$m\" with title \"$b\"${a:+ subtitle \"$a\"}" >/dev/null 2>&1
  elif command -v notify-send >/dev/null 2>&1; then
    notify-send "$b${a:+ · $a}" "$m" >/dev/null 2>&1
  fi
  return 0
}

# tur_uyanik KOMUT [ARG…] — komut koşarken sistemin uykuya dalmasını engelle
tur_uyanik() {
  if command -v caffeinate >/dev/null 2>&1; then
    exec caffeinate -is "$@"
  elif command -v systemd-inhibit >/dev/null 2>&1; then
    exec systemd-inhibit --what=sleep:idle --who=tur --why="tur paket" "$@"
  else
    exec "$@"
  fi
}

# Türkçe yerel ayarda (tr_TR) GNU grep/sed/awk'ın [a-z] aralığı 'i' harfini dışarıda bırakır:
# 'akademik' → 'akadem' (ölçüldü 27 Eyl 2026, Kali: araştırma eksenlerinin 7'sinden 6'sı düştü).
# Yalnız sıralama C'ye alınır; karakter kümesi UTF-8 kalır, Türkçe metin bozulmaz.
[ -z "${LC_ALL:-}" ] && export LC_COLLATE=C.UTF-8

# opencode_argv ARG… — `opencode run` argümanlarını kurulu sürüme uyarlar, sonucu OC_ARGV dizisine yazar.
# Adaptörler v1 sözdizimiyle yazar (--dir, --variant, --log-level INFO). OpenCode v2'de --dir ve
# --variant yok (dizin = çalışma dizini, varyant = model#varyant) ve run varsayılan olarak arka
# plandaki ortak servise bağlanır; OPENCODE_CONFIG ile anahtar ortamı servise ulaşmaz → --standalone.
opencode_argv() {
  if [ -z "${_OC_V2:-}" ]; then
    opencode run --help 2>&1 | grep -q -- '--standalone' && _OC_V2=1 || _OC_V2=0
  fi
  OC_ARGV=(opencode run)
  if [ "$_OC_V2" = 0 ]; then OC_ARGV+=("$@"); return 0; fi
  local mdl="" var="" a kalan=()
  while [ $# -gt 0 ]; do
    a="$1"; shift
    case "$a" in
      --dir) shift ;;
      --variant) var="$1"; shift ;;
      --model|-m) mdl="$1"; shift ;;
      --log-level) kalan+=(--log-level "$(printf '%s' "$1" | LC_ALL=C tr 'A-Z' 'a-z')"); shift ;;
      *) kalan+=("$a") ;;
    esac
  done
  OC_ARGV+=(--standalone)
  [ -n "$mdl" ] && OC_ARGV+=(--model "$mdl${var:+#$var}")
  OC_ARGV+=("${kalan[@]+"${kalan[@]}"}")
  return 0
}
