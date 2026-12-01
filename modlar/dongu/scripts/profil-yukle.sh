#!/usr/bin/env bash
# source edilen profil kapısı. Değerler/tanı satırları stdout'a yazılmaz.
# zorla (VARSAYILAN, 18 Eki 2026): tüm dosya geçmeden atama yok. 16 canlı profilin hepsi bu kipte geçer.
# uyar: ihlalleri bildir, aynı okunan içeriği eski kabuk davranışıyla yükle (geçiş/kurtarma için).
# kapali: dilbilgisi denetleme; izin/sahiplik uyarısı sürer.
# Geçiş örneği: TUR_PROFIL_KATI=uyar divan dongu yol PROJE

tur_profil_yukle(){
  local _tur_profil_dosya="${1:?profil dosyası gerekli}"
  local _tur_profil_betik _tur_profil_icerik _tur_profil_rc _tur_profil_a=0
  _tur_profil_betik="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/profil-dogrula.py"
  # İçerik yalnız bir kez okunur: doğrulanan baytlar bellekte tutulur; özgün yol
  # tekrar source edilmez. Komut ikamesi sonundaki LF'lerin kırpılması atamayı etkilemez.
  _tur_profil_icerik=$(python3 -I "$_tur_profil_betik" "$_tur_profil_dosya") || return 2
  case "$-" in *a*) _tur_profil_a=1;; esac
  set -a
  . /dev/stdin <<< "$_tur_profil_icerik"
  _tur_profil_rc=$?
  [ "$_tur_profil_a" = 1 ] || set +a
  return "$_tur_profil_rc"
}
