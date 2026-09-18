#!/usr/bin/env bash
# İnceleyici adaptörü — CLI'si OLMAYAN uygulamalar için (ChatGPT, Antigravity, Ollama,
# tarayıcıdaki herhangi bir model) ve insan için.
#
# Niçin ayrı bir adaptör: inceleyicinin işi metin üretmek DEĞİL, DOSYA YAZMAKTIR —
# sonraki turun promptunu `prompts/ACTIVE_TURN.md`'ye koymazsa döngü ilerleyemez.
# Metin döndüren bir CLI (openclaw, ollama) bu rolü üstlenemez; bu adaptör aradaki
# yazma işini insana devreder ve döngü beklemeye geçer.
#
# Sözleşme: $1 = inceleyiciye verilecek talimat · $2 = yazılacak kısa özet
# Çıkış:    0 = prompt üretildi · 4 = DUR · 6 = süre doldu
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
BEKLE_DK="${TUR_BEKLE_DK:-45}"
ETIKET="${TUR_BEKLE_ETIKET:-uygulama}"
KOK="${TUR_KOK:-$PWD}"
AKTIF="$KOK/prompts/ACTIVE_TURN.md"

onceki=$(md5 -q "$AKTIF" 2>/dev/null || md5sum "$AKTIF" 2>/dev/null | cut -d' ' -f1 || echo yok)

cat >&2 <<BILGI

╔══ ELLE İNCELEME ═══════════════════════════════════════════════╗
  Uygulama : $ETIKET
  1) Şu dosyayı aç ve içeriğini uygulamaya yapıştır:
       $GIRDI
  2) Uygulamanın ürettiği SONRAKİ TUR PROMPTUNU şuraya kaydet:
       $AKTIF
     (aynı içeriği prompts/{PROJE}_{FAZ}_Tur{NN}_{konu}.md olarak da sakla)
  3) Döngü dosyanın değiştiğini görünce kendiliğinden devam eder.

  Süre     : $BEKLE_DK dk
  Vazgeç   : touch $KOK/.tur-DUR
╚════════════════════════════════════════════════════════════════╝

BILGI
command -v osascript >/dev/null && \
  osascript -e "display notification \"$ETIKET inceleme turu bekleniyor\" with title \"tur\"" 2>/dev/null || true

son=$(( $(date +%s) + BEKLE_DK * 60 ))
while [ "$(date +%s)" -lt "$son" ]; do
  [ -f "$KOK/.tur-DUR" ] && { echo "DUR görüldü — temiz duruş" >&2; exit 4; }
  simdi=$(md5 -q "$AKTIF" 2>/dev/null || md5sum "$AKTIF" 2>/dev/null | cut -d' ' -f1 || echo yok)
  if [ "$simdi" != "$onceki" ] && [ -s "$AKTIF" ]; then
    sleep 2   # yazma bitsin
    printf 'Elle inceleme tamamlandı (%s). Sonraki tur promptu ACTIVE_TURN.md içine yazıldı.\n' \
      "$ETIKET" > "$CIKTI"
    echo "prompt alındı: $AKTIF" >&2
    exit 0
  fi
  sleep 10
done
echo "bekleme süresi doldu ($BEKLE_DK dk) — prompt yazılmadı" >&2
exit 6
