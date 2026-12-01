#!/usr/bin/env bash
# CLI'si olmayan uygulamalar için: istek dosyaya yazılır, cevap dosyası beklenir.
# Sen ChatGPT / Antigravity / hangi uygulamaysa orada işi yapar, çıktıyı $2'ye kaydedersin.
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
BEKLE_DK="${TUR_BEKLE_DK:-45}"
ETIKET="${TUR_BEKLE_ETIKET:-uygulama}"
rm -f "$CIKTI"
printf '\n╔══ ELLE TUR ══╗\n  Uygulama : %s\n  Oku      : %s\n  Yaz      : %s\n  Süre     : %s dk\n╚══════════════╝\n' \
  "$ETIKET" "$GIRDI" "$CIKTI" "$BEKLE_DK" >&2
command -v osascript >/dev/null && osascript -e "display notification \"$ETIKET turu bekleniyor\" with title \"tur\"" 2>/dev/null || true

# YANLIS ADLI RAPOR — elle calisan uygulama raporu kendi sectigi adla yazabilir.
# Olculdu 13 Eyl 2026, PROJED Tur147: uygulayici raporu "..._Tur147_raporu.md"
# yerine prompt adiyla "..._F66_Tur147_ai_security_audit_bulgu.md" olarak yazdi.
# Bu betik yalniz kanonik adi bekliyordu; 480 dk bosuna bekledi, dongu kapandi ve
# yapilmis bir faz yedi saat sahipsiz kaldi. Artik ayni TUR NUMARASINI tasiyan ve
# kutu acildiktan SONRA yazilmis bir rapor bulunursa kanonik ada TASINIR (ikiz
# birakilmaz) ve bu gorunur bicimde loglanir. Kutudan once var olan dosyaya dokunulmaz.
_ISARET=$(mktemp); trap 'rm -f "$_ISARET"' EXIT
_TURNO=$(printf '%s' "$CIKTI" | sed -n 's/.*_\(Tur[0-9][0-9]*\)_.*/\1/p')
_RDIZIN=$(dirname "$CIKTI")
yanlis_adli(){
  [ -n "$_TURNO" ] && [ -d "$_RDIZIN" ] || return 1
  local f
  for f in "$_RDIZIN"/*_"$_TURNO"_*.md; do
    [ -s "$f" ] || continue
    [ "$f" = "$CIKTI" ] && continue
    [ "$f" -nt "$_ISARET" ] || continue
    printf '%s' "$f"; return 0
  done
  return 1
}

son=$(( $(date +%s) + BEKLE_DK*60 ))
while [ "$(date +%s)" -lt "$son" ]; do
  [ -f "$TUR_KOK/.tur-DUR" ] && { echo "DUR görüldü" >&2; exit 4; }
  [ -s "$CIKTI" ] && { sleep 2; echo "cevap alındı: $CIKTI" >&2; exit 0; }
  if _Y=$(yanlis_adli); then
    sleep 5   # uygulama hala yaziyor olabilir
    if mv "$_Y" "$CIKTI" 2>/dev/null && [ -s "$CIKTI" ]; then
      echo "⚠ RAPOR ADI YANLIŞ: $_Y → $CIKTI taşındı (uygulayıcı 'Yaz' satırındaki adı kullanmadı)" >&2
      echo "cevap alındı: $CIKTI" >&2; exit 0
    fi
  fi
  sleep 10
done
# Sozlesme: 5=oturum yok, 6=zaman asimi. Once 5 donuyordu; surucu bunu
# "oturum acilmali" diye loglar, oysa sorun surenin dolmasidir.
echo "bekleme süresi doldu ($BEKLE_DK dk)" >&2; exit 6
