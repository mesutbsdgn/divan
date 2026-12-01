#!/usr/bin/env bash
# tur-kapi — evrensel kapı kitinin (kapilar/tur_kapilari.py) proje yüzü. 5.29.0 · 17 Eyl 2026.
#
#   divan dongu kapi kur PROJE [--zorla]      kiti kopyala, kancaları kur, yapılandırma iskeleti yaz
#   divan dongu kapi olc PROJE                bağsız modül taban ölçümünü süreli borç olarak yaz
#   divan dongu kapi guncelle PROJE           projedeki kit kopyasını becerideki sürüme yükselt
#   divan dongu kapi durum [PROJE…]           kit sürümü · kanca · borç · süresi geçen borç
#   divan dongu kapi beyanlar PROJE [--son N] ⚑ kırmızı bayrak defteri (Bilincli-Silme / Kapi- / Cekirdek-)
#   divan dongu kapi bagsiz PROJE [--liste]   bağsız modül ölçümü
#   divan dongu kapi devam PROJE              kapı durdurmasını (.tur-KAPI-DUR) inceledikten sonra kaldır
#   divan dongu kapi sina                     kitin kendini kasten bozarak sınaması
#
# Proje kökü profilden (TUR_KOK) okunur; köprü modundaki proje için kod deposunun yolunu
# TUR_KAPI_KOK ile verin (örn. sunucuda ya da Mac aynasında).
set -uo pipefail
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SKILL/scripts/profil-yukle.sh" || exit 2
KIT="$SKILL/kapilar/tur_kapilari.py"
PROFILLER="${TUR_PROFILLER:-$SKILL/profiller}"
PY="${TUR_PYTHON:-python3}"

kok_bul(){
  local p="$PROFILLER/$1.env"
  [ -f "$p" ] || { echo "Profil yok: $1" >&2; exit 1; }
  ( tur_profil_yukle "$p" || exit 2
    k="${TUR_KAPI_KOK:-${TUR_KOK:-}}"; printf '%s\t%s\n' "${k/#\$HOME/$HOME}" "${TUR_MOD:-kod}" )
}

profil_adlari(){
  local f
  for f in "$PROFILLER"/*.env; do
    case "$f" in *yedek*|*sablon*|*/ZZSINAV.env) continue;; esac
    basename "$f" .env
  done
}

ALT="${1:-}"; [ $# -gt 0 ] && shift
case "$ALT" in
  sina|sınav) exec "$PY" "$KIT" sina ;;
  devam)
    [ -n "${1:-}" ] || { echo "kullanım: divan dongu kapi devam PROJE" >&2; exit 1; }
    _kok_satir=$(kok_bul "$1") || exit 2
    IFS=$'\t' read -r K MOD <<< "$_kok_satir"
    D="$K/.tur-KAPI-DUR"
    [ -f "$D" ] || { echo "$1: kapı durdurması yok (dosya: $D)"; exit 0; }
    echo "── $D"; cat "$D" | head -40
    echo "──"
    printf 'Bu bulguları insan olarak incelediğini onaylıyor musun? (evet/hayır) '
    read -r c
    case "$c" in evet|EVET|e|E|yes|y) rm -f "$D"; echo "durdurma kaldırıldı → divan dongu baslat $1";;
      *) echo "dokunulmadı.";; esac ;;

  kur|olc|guncelle|beyanlar|bagsiz)
    [ -n "${1:-}" ] || { echo "kullanım: divan dongu kapi $ALT PROJE" >&2; exit 1; }
    PROJE="$1"; shift
    _kok_satir=$(kok_bul "$PROJE") || exit 2
    IFS=$'\t' read -r K MOD <<< "$_kok_satir"
    [ -d "$K" ] || { echo "proje dizini yok: $K" >&2; exit 1; }
    if [ "$MOD" = kopru ] && [ -z "${TUR_KAPI_KOK:-}" ]; then
      echo "$PROJE köprü modunda — kod başka depoda. Kod deposunu TUR_KAPI_KOK=/yol ile verin." >&2; exit 1
    fi
    cd "$K" || exit 1
    case "$ALT" in
      kur)      "$PY" "$KIT" kur "$@"; rc=$?
                [ $rc -eq 0 ] && cat <<MSG

Sonraki adımlar ($PROJE):
  1. .tur-kapilar.json → bagsiz.urun_kokleri (ürünün giriş dosyaları), arac_kokleri,
     kaynak_kokleri, kilitli, cekirdek, hizli_test / tam_test doldurun;
     dil desteklenmiyorsa bagsiz.kapali_sebebi yazın.
  2. divan dongu kapi olc $PROJE           (taban bağsız ölçümü süreli borç olur)
  3. git add .tur-kapilar.json tools/tur_kapilari.py tools/faz_kimlik.py .githooks
     git commit -m "chore(kapi): tur kapı kiti" -m "Kapi-Degisikligi: kit kuruldu — kullanıcı kararı $(date +%F)"
  4. Varsa CI'a ekleyin:  python3 tools/tur_kapilari.py ezilme --aralik "\$ONCEKI..HEAD" ;
     python3 tools/tur_kapilari.py bagsiz ; python3 tools/tur_kapilari.py beyanlar --aralik "\$ONCEKI..HEAD"
MSG
                exit $rc ;;
      olc)      exec "$PY" "$KIT" kur --olc ;;
      guncelle) [ -f tools/tur_kapilari.py ] || { echo "kit kurulu değil: divan dongu kapi kur $PROJE" >&2; exit 1; }
                eski=$("$PY" tools/tur_kapilari.py surum); yeni=$("$PY" "$KIT" surum)
                cp "$KIT" tools/tur_kapilari.py
                cp "$SKILL/scripts/faz_kimlik.py" tools/faz_kimlik.py
                echo "kit $eski → $yeni (tools/tur_kapilari.py). Commit gövdesi:"
                echo "  Kapi-Degisikligi: tur kapı kiti $eski → $yeni — beceri güncellemesi $(date +%F)" ;;
      beyanlar) exec "$PY" tools/tur_kapilari.py beyanlar "$@" ;;
      bagsiz)   exec "$PY" tools/tur_kapilari.py bagsiz "$@" ;;
    esac ;;
  durum)
    # (bash 3.2: $(...) içinde case deseninin ")" işareti ikameyi erken kapatır — işlev kullan)
    [ $# -gt 0 ] || set -- $(profil_adlari)
    for PROJE in "$@"; do
      _kok_satir=$(kok_bul "$PROJE") || exit 2
      IFS=$'\t' read -r K MOD <<< "$_kok_satir"
      if [ "$MOD" = kopru ] && [ -z "${TUR_KAPI_KOK:-}" ]; then printf '%-12s köprü modu — kapılar kod deposunda\n' "$PROJE"; continue; fi
      if [ ! -d "$K" ]; then printf '%-12s kurulmamış\n' "$PROJE"; continue; fi
      if [ ! -f "$K/tools/tur_kapilari.py" ]; then printf '%-12s 🔴 kit YOK → divan dongu kapi kur %s\n' "$PROJE" "$PROJE"; continue; fi
      printf '%-12s %s\n' "$PROJE" "$(cd "$K" && "$PY" tools/tur_kapilari.py durum --json)"
    done ;;
  *) sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; [ -z "$ALT" ] && exit 0; exit 1 ;;
esac
