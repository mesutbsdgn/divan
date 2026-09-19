#!/usr/bin/env bash
# paket-nobetci.sh — bir tur-promptu projesini HEDEFE kadar sürdürür; kapı DUR'larını
# DOĞRULAYARAK temizler, üretim verisini bekçiler.
#
#   paket-nobetci.sh PROJE [kalan_faz]          (varsayılan kalan_faz=10)
#
# NİÇİN: `tur faz` bir tur tavanına/süre sınırına ya da kapı durdurmasına çarpınca durur.
# `tur-nobetci.sh` kapı DUR'unda bilinçli olarak yeniden başlatmaz (insan kararı). Bu betik
# o boşluğu, kararı İNSANIN VERDİĞİ tek bir sınıfla kapatır ve durdurmayı doğrulayarak kaldırır:
#
#   1) HEDEF = TABAN + istenen kalan faz. (Talimat listesi kısa olsa bile hedef DÜŞÜRÜLMEZ;
#      eski hata: HEDEF=TABAN+liste → nöbetçi erken "hedef tamam" deyip çıkıyordu.)
#   2) Başlatılabilir faz yoksa döngü HIÇ başlatılmaz → exit 5 (bağımlılık/engel insan işi).
#   3) Kapı durdurması yalnız şu dar sınıfta temizlenir (fail-closed):
#        «gözetimsiz tur kapıyı değiştirdi: borç listesine satır eklendi: <yol>» +
#        «gözetimsiz turda Kapi-Degisikligi beyanı»
#      ve <yol> yol haritasında bir fazın dosyası olmalı, diskte var olmalı, borç satırı
#      faz + son tarih taşımalı ve `bagsiz` ölçümü temiz olmalı. Başka her bulguda
#      DUR dosyasına DOKUNULMAZ (exit 2).
#   4) Üretim DB'si bekçilenir: TUR_DB_DOSYA verilirse sha256 tabanı yazılır ve koşu
#      boyunca (45 sn'de bir) yeniden ölçülür; değişirse döngü durdurulur (exit 6).
#   5) .tur-DUR (insan durdurması) ve hedef tamamlanması temiz çıkıştır.
#
# Çıkış kodları: 0 hedef/insan duru · 2 doğrulanamayan kapı bulgusu · 3 komut hatası
#                4 ardışık ilerlemesiz koşu · 5 başlatılabilir faz yok · 6 üretim DB değişti
#
# Ortam: TUR_PROFILLER (varsayılan ~/.agents/skills/tur/profiller) · TUR_DB_DOSYA (proje
# köküne göreli yol) · TUR_DB_TABAN (sha taban dosyası; varsayılan proje .tur-db-taban)
#        PAKET_NOBETCI_KOK (profil yerine açık proje kökü) · PAKET_NOBETCI_GUNLUK (günlük yolu)
set -uo pipefail

PROJE="${1:-}"; KALAN="${2:-10}"
[ -n "$PROJE" ] || { echo "kullanım: paket-nobetci.sh PROJE [kalan_faz]" >&2; exit 3; }

PROFILLER="${TUR_PROFILLER:-$HOME/.agents/skills/tur/profiller}"
TUR_BIN="${TUR_BIN:-$HOME/.agents/skills/tur/bin/tur}"
YH="${TUR_YH_BETIK:-$HOME/.agents/skills/tur/scripts/yol-haritasi.py}"

if [ -n "${PAKET_NOBETCI_KOK:-}" ]; then
  K="$PAKET_NOBETCI_KOK"
else
  P="$PROFILLER/$PROJE.env"
  [ -f "$P" ] || { echo "profil yok: $P" >&2; exit 3; }
  set -a; . "$P" >/dev/null 2>&1; set +a
  K="${TUR_KOK/#\$HOME/$HOME}"
fi
[ -d "$K" ] || { echo "proje dizini yok: $K" >&2; exit 3; }

YOLH="$K/YOL_HARITASI.md"
DUR="$K/.tur-KAPI-DUR"; INSAN_DUR="$K/.tur-DUR"
TABAN_DOSYA="${TUR_DB_TABAN:-$K/.tur-db-taban}"
GUNLUK="${PAKET_NOBETCI_GUNLUK:-${TUR_PAKET_GUNLUK_DIR:-$HOME/.tur-paket/$PROJE}/nobetci-$(date +%Y%m%d-%H%M%S).log}"
mkdir -p "$(dirname "$GUNLUK")"
SONUC_DOSYA="$(dirname "$GUNLUK")/son-cikis.txt"
say(){ printf '[%s] %s\n' "$(date '+%H:%M:%S')" "$*" | tee -a "$GUNLUK"; }
cikis(){ printf 'rc=%s %s · %s\n' "$1" "$(date '+%Y-%m-%d %H:%M:%S')" "${2:-—}" >"$SONUC_DOSYA"
  if [ "$1" != "0" ]; then
    osascript -e "display notification \"rc=$1 · ${2:-durdu}\" with title \"tur paket nobetcisi: $PROJE\"" >/dev/null 2>&1 || true
  fi
  exit "$1"; }

sayac(){ grep -c '^## \[x\]' "$YOLH" 2>/dev/null || echo 0; }
# Başlatılabilir (bağımlılığı/engeli olmayan) faz var mı? Yoksa döngü iş üretemez.
uygun_var(){ "$YH" --dosya "$YOLH" sonraki -n 1 --liste 2>/dev/null | grep -q '^F[0-9]'; }
# Aynı dizinde başka bir sürücü koşuyorsa ikinci döngüyü başlatma (tur-nobetci.sh kalıbı).
kosan_var(){
  local pid
  for pid in $(pgrep -f 'scripts/tur-dongu|bin/tur-baslat' 2>/dev/null); do
    [ "$pid" = "$$" ] && continue
    [ "$(lsof -a -d cwd -p "$pid" -Fn 2>/dev/null | sed -n 's/^n//p' | head -1)" = "$K" ] && return 0
  done
  return 1; }

# ── üretim DB bekçisi ────────────────────────────────────────────────────────
db_sha(){ [ -n "${TUR_DB_DOSYA:-}" ] && [ -f "$K/$TUR_DB_DOSYA" ] && shasum -a 256 "$K/$TUR_DB_DOSYA" | cut -d' ' -f1; }
db_kontrol(){
  [ -n "${TUR_DB_DOSYA:-}" ] || return 0
  [ -f "$K/$TUR_DB_DOSYA" ] || { say "DB dosyası yok: $TUR_DB_DOSYA (bekçi atlandı)"; return 0; }
  local sha; sha=$(db_sha)
  if [ ! -f "$TABAN_DOSYA" ]; then
    printf '%s\n' "$sha" >"$TABAN_DOSYA"; say "üretim DB tabanı yazıldı: ${sha:0:16}… ($TUR_DB_DOSYA)"; return 0
  fi
  local bek; bek=$(head -1 "$TABAN_DOSYA" | tr -d ' ')
  [ "$sha" = "$bek" ] || { say "🔴 ÜRETİM DB DEĞİŞTİ: ${bek:0:16}… → ${sha:0:16}… — döngü DURUYOR (insan incelemesi)"; return 1; }
  return 0; }

# ─ kapı durdurmasını doğrula (yalnız izinli sınıf) ──────────────────────────
dogrula(){
  [ -f "$DUR" ] || return 1
  grep -q 'borç listesine satır eklendi:' "$DUR" || { say "doğrulama: 'borç satırı' bulgusu yok"; return 1; }
  local yabanci
  yabanci=$(grep '^  🔴' "$DUR" | grep -v -e 'gözetimsiz turda Kapi-Degisikligi beyanı' \
                                          -e 'borç listesine satır eklendi:')
  [ -z "$yabanci" ] || { say "doğrulama: izinli sınıf dışı bulgu var: $yabanci"; return 1; }
  local yol
  yol=$(grep -o 'borç listesine satır eklendi: .*' "$DUR" | head -1 | sed 's/^borç listesine satır eklendi: //' | tr -d ' ')
  [ -n "$yol" ] || { say "doğrulama: modül yolu okunamadı"; return 1; }
  [ -f "$K/$yol" ] || { say "doğrulama: $yol diskte yok"; return 1; }
  grep -q -- "$yol" "$YOLH" || { say "doğrulama: $yol yol haritasında bir fazın dosyası değil"; return 1; }
  ( cd "$K" && python3 - "$yol" <<'PY'
import json, sys
yol = sys.argv[1]
d = json.load(open(".tur-kapilar.json", encoding="utf-8"))
b = d["bagsiz"]["bilinen"].get(yol)
assert isinstance(b, dict), b
assert str(b.get("faz", ".")).startswith("F"), b
assert str(b.get("son_tarih", "")).startswith("20"), b
print("satir-ok", yol, b["faz"], b.get("dalga"), b["son_tarih"])
PY
  ) >>"$GUNLUK" 2>&1 || { say "doğrulama: borç satırı beklenen biçimde değil ($yol)"; return 1; }
  ( cd "$K" && python3 tools/tur_kapilari.py bagsiz >/dev/null 2>&1 ) || { say "doğrulama: bagsiz ölçümü temiz değil"; return 1; }
  return 0; }

TABAN=$(sayac); HEDEF=$(( TABAN + KALAN ))
say "nöbetçi başladı · proje=$PROJE · taban faz=$TABAN · istenen kalan=$KALAN · hedef=$HEDEF"
say "günlük: $GUNLUK"
DURUS=0
db_kontrol || cikis 6 "başlangıçta üretim DB tabanı doğrulanamadı"

while :; do
  if [ -f "$INSAN_DUR" ]; then say "insan durdurması var (.tur-DUR) — çekiliyorum"; cikis 0 "insan durdurması"; fi
  SIMDI=$(sayac)
  if [ "$SIMDI" -ge "$HEDEF" ]; then say "hedef tamam: $SIMDI/$HEDEF faz bitti"; cikis 0 "hedef tamam ($SIMDI/$HEDEF)"; fi
  if [ -f "$DUR" ]; then
    if dogrula; then
      say "DUR doğrulandı (paket borç satırı) → temizleniyor: $(grep -o 'borç listesine satır eklendi: .*' "$DUR" | head -1)"
      printf 'evet\n' | "$TUR_BIN" kapi devam "$PROJE" >>"$GUNLUK" 2>&1 || cikis 3 "tur kapi devam başarısız"
    else
      say "DUR DOĞRULANAMADI — dokunmuyorum. İnsan kararı gerekli: $DUR"
      cikis 2 "doğrulanamayan kapı bulgusu"
    fi
  fi
  KALAN_SIMDI=$(( HEDEF - SIMDI )); [ "$KALAN_SIMDI" -gt 0 ] || cikis 0 "kalan faz yok"
  if kosan_var; then say "bu dizinde başka bir iş koşuyor — 60 sn bekliyorum"; sleep 60; continue; fi
  if ! uygun_var; then
    say "başlatılabilir faz YOK (bağımlılık/engel) — döngü iş üretemez, insan kararı bekliyor"
    "$YH" --dosya "$YOLH" sonraki -n 1 --liste 2>&1 | head -4 | sed 's/^/    /' >>"$GUNLUK"
    cikis 5 "başlatılabilir faz yok"
  fi
  say "döngü başlatılıyor: tur faz $PROJE $KALAN_SIMDI"
  "$TUR_BIN" faz "$PROJE" "$KALAN_SIMDI" >>"$GUNLUK" 2>&1 &
  DRV=$!
  while kill -0 "$DRV" 2>/dev/null; do
    sleep 45
    db_kontrol || { say "DB bekçisi: döngü durduruluyor (.tur-DUR kondu)"; touch "$INSAN_DUR"
                    for _ in 1 2 3 4 5 6; do kill -0 "$DRV" 2>/dev/null || break; sleep 10; done
                    kill "$DRV" 2>/dev/null; cikis 6 "üretim DB değişti"; }
  done
  wait "$DRV"; RC=$?
  if grep -q 'hiçbiri başlatılabilir değil\|açık faz kalmadı' "$GUNLUK" 2>/dev/null && [ "$RC" -ne 0 ]; then
    say "sürücü başlatılabilir faz bulamadı (rc=$RC)"; cikis 5 "başlatılabilir faz yok"
  fi
  YENI=$(sayac)
  say "döngü döndü (rc=$RC) · faz=$SIMDI→$YENI"
  if [ "$YENI" -le "$SIMDI" ]; then
    DURUS=$(( DURUS + 1 )); say "ilerleme yok (ardışık $DURUS)"
    [ "$DURUS" -ge 3 ] && cikis 4 "ardışık 3 koşuda faz kapanmadı"
  else DURUS=0; fi
  sleep 20
done