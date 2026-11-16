#!/usr/bin/env bash
# tur-nobetci.sh — bir projenin döngüsünü hedef tur sayısına kadar AYAKTA TUTAR.
#
# Niçin var: döngü kendi tavanına, süre sınırına ya da geçici bir aksaklığa
# çarpınca temiz durur. İnsan başında değilse iş orada kalır. Nöbetçi durmayı
# görür, SEBEBİNE bakar ve YALNIZ kurtarılabilir sebeplerde yeniden başlatır.
#
#   tur-nobetci.sh PROJE --tur 5 [--bekle-pid 123] [--deneme 3]
#   tur-nobetci.sh PROJE --faz 5            (hedef: 5 faz kapansin)
#
# ASLA yeniden başlatmaz: DUR dosyası · kota · kimlik · adaptör hatası ·
# kırık pointer · boş rapor. Bunlar insan kararıdır; nöbetçi not düşüp çıkar.
# Bir kez onarır: işaretçi hizasızsa `devral` koşturur (kısır döngü sebebi).
set -uo pipefail

KOK_SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$KOK_SKILL/scripts/profil-yukle.sh" || exit 2
TUR="$KOK_SKILL/bin/tur"
PROJE=""; HEDEF=5; BEKLE_PID=""; MAX_DENEME=3; KIP="tur"; TABAN_VER=""
while [ $# -gt 0 ]; do
  case "$1" in
    --tur) HEDEF="$2"; KIP="tur"; shift 2;;
    --faz) HEDEF="$2"; KIP="faz"; shift 2;;
    --bekle-pid) BEKLE_PID="$2"; shift 2;;
    --deneme) MAX_DENEME="$2"; shift 2;;
    --taban) TABAN_VER="$2"; shift 2;;
    -*) echo "bilinmeyen bayrak: $1" >&2; exit 1;;
    *) PROJE="$1"; shift;;
  esac
done
[ -n "$PROJE" ] || { echo "kullanım: tur-nobetci.sh PROJE --tur N" >&2; exit 1; }

tur_profil_yukle "$KOK_SKILL/profiller/$PROJE.env" || exit 2
KOK="${TUR_KOK/#\$HOME/$HOME}"
[ -d "$KOK" ] || { echo "dizin yok: $KOK" >&2; exit 2; }
GUNLUK="$KOK/reports/nobetci-$(date +%Y%m%d-%H%M%S).log"
not(){ printf '[%s] %s\n' "$(date '+%H:%M:%S')" "$*" | tee -a "$GUNLUK"; }

YOLH="${TUR_YOL_HARITASI/#\$HOME/$HOME}"; YOLH="${YOLH:-$KOK/YOL_HARITASI.md}"
# Kip 'tur' ise olculen son tur numarasi, 'faz' ise kapanmis faz sayisidir.
sayac(){
  if [ "$KIP" = faz ]; then
    local n; n=$(grep -c '^## \[x\]' "$YOLH" 2>/dev/null); echo "${n:-0}"
  else
    ls -1 "$KOK/reports" 2>/dev/null \
    | sed -n "s/^${TUR_PROJE}_[A-Za-z0-9]*_Tur0*\([0-9]\{1,\}\)_[A-Za-z0-9_]*raporu\.md$/\1/p" \
    | sort -n | tail -1
  fi; }

not "nöbetçi başladı · proje=$PROJE hedef=$HEDEF $KIP · deneme tavanı=$MAX_DENEME"

if [ -n "$BEKLE_PID" ]; then
  not "önce koşan iş bekleniyor (pid $BEKLE_PID)"
  while kill -0 "$BEKLE_PID" 2>/dev/null; do sleep 20; done
  not "beklenen iş bitti"
  sleep 5
fi

# --taban: hedef ZATEN koşan bir işe aitse taban ondan ÖNCEKİ değerdir;
# yoksa nöbetçi aynı hedefi bir kez daha koşturur.
TABAN=${TABAN_VER:-$(sayac)}; TABAN=${TABAN:-0}
not "taban $KIP: $TABAN → hedef: $((TABAN + HEDEF))"

# Ayni dizinde ZATEN bir dongu VEYA devral kosuyorsa nobetci ikincisini baslatmaz;
# iki surucu ayni koprü dosyalarina yazarsa turlar birbirini ezer.
kosan_var(){
  local pid
  for pid in $(pgrep -f 'scripts/tur-dongu|bin/tur-baslat' 2>/dev/null); do
    [ "$pid" = "$$" ] && continue
    [ "$(lsof -a -d cwd -p "$pid" -Fn 2>/dev/null | sed -n 's/^n//p' | head -1)" = "$KOK" ] && return 0
  done
  return 1; }

if kosan_var; then
  not "bu dizinde zaten bir döngü koşuyor — bitmesi bekleniyor"
  while kosan_var; do sleep 20; done
  not "koşan döngü bitti"; sleep 5
fi

deneme=0
while :; do
  [ -f "$KOK/.tur-DUR" ] && { not "DUR dosyası var — insan durdurmuş, çekiliyorum"; exit 0; }
  # Her turda yeniden yokla: insan bu arada elle bir kosu baslatmis olabilir.
  if kosan_var; then not "dizinde bir iş koşuyor — bekliyorum"; while kosan_var; do sleep 20; done
    not "bitti, devam"; sleep 5; fi

  SIMDI=$(sayac); SIMDI=${SIMDI:-0}
  YAPILAN=$((SIMDI - TABAN)); KALAN=$((HEDEF - YAPILAN))
  if [ "$KALAN" -le 0 ]; then not "HEDEF TAMAM · $YAPILAN $KIP ($TABAN → $SIMDI)"; exit 0; fi
  not "durum: $YAPILAN/$HEDEF $KIP · kalan $KALAN"

  # Uçuş öncesi: yalnız 'işaretçi hizasız' onarılır, gerisi insan işidir.
  set +e; TANI=$("$TUR" tani "$PROJE" 2>&1); TRC=$?; set -e
  if [ "$TRC" != 0 ]; then
    if printf '%s' "$TANI" | grep -q 'işaretçi hizasız'; then
      if kosan_var; then
        not "işaretçi hizasız ama dizinde bir iş koşuyor — onu bekliyorum"
        while kosan_var; do sleep 20; done
        continue
      fi
      not "işaretçi hizasız → devral koşturuluyor"
      "$TUR" devral "$PROJE" >>"$GUNLUK" 2>&1
      set +e; TANI=$("$TUR" tani "$PROJE" 2>&1); TRC=$?; set -e
    fi
    if [ "$TRC" != 0 ]; then
      not "EL GEREKİYOR — denetim hatası, yeniden başlatmıyorum:"
      printf '%s\n' "$TANI" | sed -n '/^HATA (/,$p' | tee -a "$GUNLUK"
      exit 3
    fi
    not "onarıldı, denetim temiz"
  fi

  [ "$KIP" = faz ] && _K="faz" || _K="baslat"
  not "── koşu başlıyor: tur $_K $PROJE $KALAN"
  if [ "$KIP" = faz ]; then "$TUR" faz "$PROJE" "$KALAN" >>"$GUNLUK" 2>&1
  else "$TUR" baslat "$PROJE" "$KALAN" >>"$GUNLUK" 2>&1; fi
  SEBEP=$(grep -oE 'DUR dosyası|KOTA doldu|POINTER KIRIK|rapor boş üretildi|kısır döngü riski|hata verdi \(rc=[0-9]+\)|tavan|süre' \
          "$KOK/reports/DONGU_GUNLUGU.md" 2>/dev/null | tail -1)
  # Onarım tavanı / kapı kiti durdurması KALICI dosyayla işaretlidir; günlükteki "son sözcük"
  # taramasına güvenilmez (5 Eki 2026: ONARIM TAVANI satırından sonra yol haritası tablosu
  # basılıyor ve "veri süresi" yüzünden SEBEP "süre" sanıldı, kurtarılabilir diye yeniden denendi).
  [ -f "$KOK/.tur-ONARIM-DUR" ] && SEBEP="ONARIM TAVANI"
  [ -f "$KOK/.tur-KAPI-DUR" ] && SEBEP="KAPI KİTİ DURDURMASI"
  not "koşu bitti · son sebep: ${SEBEP:-(tavan/hedef)}"

  case "$SEBEP" in
    "DUR dosyası"|"KOTA doldu"|POINTER*|"rapor boş üretildi"|"ONARIM TAVANI"|"KAPI KİTİ DURDURMASI")
      not "EL GEREKİYOR — '$SEBEP' kurtarılabilir değil, çekiliyorum"; exit 4;;
    *"hata verdi"*)
      # Adaptor hatasi GECICI olabilir: saglayici "Unexpected server error" doner,
      # model birkac dakika sonra calisir. Olculdu 11 Eyl 2026, PROJEA: rc=3, 0 token,
      # 4 dakikada dustu; ayni model hemen sonra yoklandiginda sorunsuz yanit verdi.
      # Bu yuzden BIR kez daha denenir; ust uste ikinci kez gelirse kalicidir.
      if [ "${_ARDISIK_HATA:-0}" -ge 1 ]; then
        not "EL GEREKİYOR — '$SEBEP' üst üste 2. kez, kalıcı sayıyorum, çekiliyorum"; exit 4
      fi
      _ARDISIK_HATA=1
      not "adaptör hatası — geçici olabilir, bir kez daha denenecek";;
    *) _ARDISIK_HATA=0;;
  esac

  deneme=$((deneme+1))
  if [ "$deneme" -ge "$MAX_DENEME" ]; then
    not "deneme tavanı ($MAX_DENEME) doldu — çekiliyorum"; exit 5
  fi
  not "yeniden başlatılacak (deneme $deneme/$MAX_DENEME) · 30 sn"
  sleep 30
done
