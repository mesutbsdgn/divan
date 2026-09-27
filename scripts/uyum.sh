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
