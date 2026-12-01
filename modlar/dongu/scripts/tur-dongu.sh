#!/usr/bin/env bash
# tur-dongu.sh — tur-promptu Özellik 2: gözetimsiz tur döngüsü sürücüsü
#
# Bu betik hiçbir YZ aracını TANIMAZ (Bölüm C: satıcıdan bağımsızlık).
# İki adaptör çağırır; adaptörler runners/ altında ve değiştirilebilir:
#   $TUR_UYGULAYICI_RUNNER  girdi_promptu  yazılacak_rapor
#   $TUR_INCELEYICI_RUNNER  girdi_talimati yazılacak_prompt
# Adaptör çıkış kodları: 0=tamam  2=kota doldu  4=DUR  diğer=hata
set -uo pipefail
_TUR_KAYNAK="${BASH_SOURCE[0]}"
while [ -L "$_TUR_KAYNAK" ]; do
  _TUR_BAG=$(readlink "$_TUR_KAYNAK") || exit 2
  case "$_TUR_BAG" in /*) _TUR_KAYNAK="$_TUR_BAG";;
    *) _TUR_KAYNAK="$(dirname "$_TUR_KAYNAK")/$_TUR_BAG";; esac
done
export TUR_BECERI_KOK="${TUR_BECERI_KOK:-$(cd "$(dirname "$_TUR_KAYNAK")/.." && pwd -P)}"

. "$TUR_BECERI_KOK/scripts/faz-kimlik.sh" || exit 2
RUNNERS="${TUR_RUNNERS:-$TUR_BECERI_KOK/runners}"
KOK="${TUR_KOK:?TUR_KOK gerekli — döngünün koşacağı dizin}"
PROJE="${TUR_PROJE:?TUR_PROJE gerekli — örn. ORNEK_PROJE}"
FAZ="${TUR_FAZ:-Faz1}"
MAX_TUR="${TUR_MAX:-12}"
SURE_DK="${TUR_SURE_DK:-240}"
MOD="${TUR_MOD:-kod}"
TOKEN_TAVANI="${TUR_TOKEN_TAVANI:-0}"   # 0 = sınırsız · örn. 500000
MALIYET_TAVANI="${TUR_MALIYET_TAVANI:-0}" # 0 = sınırsız · örn. 5.00
TOP_TOK=0; TOP_USD=0   # kod = yerelde yazar+commit'ler · kopru = yalnız prompt/rapor taşır
IZINLI_YOLLAR="${TUR_IZINLI_YOLLAR:?TUR_IZINLI_YOLLAR gerekli — git add -A yasağının karşılığı}"
UYG="${TUR_UYGULAYICI_RUNNER:-$RUNNERS/claude.sh}"
INC="${TUR_INCELEYICI_RUNNER:-$RUNNERS/claude-inceleyici.sh}"   # 5.35.0: openclaw.sh dosya yazamaz
# 5.36.0 — GITHUB KİPİ (TUR_GITHUB=1): her faz güncel main'den kendi dalında (tur/<issue>-<faz>),
# kabul GitHub test koşusundan okunur, mühürlenen fazın PR'ı birleştirilir, tur özeti Issue'ya düşer,
# "Tur kontrol" Issue'sundaki /tur komutları okunur. Kapalıyken hiçbir satırı çalışmaz.
GH="${TUR_GITHUB_BETIK:-$TUR_BECERI_KOK/scripts/tur-github.sh}"
GITHUB="${TUR_GITHUB:-0}"
# YOL HARITASI — fazlarin tek gercek kaynagi. Yoksa dongu eskisi gibi calisir.
YOLH="${TUR_YOL_HARITASI:-$KOK/YOL_HARITASI.md}"
YH="${TUR_YH_BETIK:-$TUR_BECERI_KOK/scripts/yol-haritasi.py}"
FAZ_HEDEF="${TUR_FAZ_HEDEF:-0}"   # 0 = faz sayaci kapali, yalniz tur tavani gecerli
export TUR_KOK
# 5.29.0 — GÖZETİMSİZ KOŞU İŞARETİ (17 Eyl 2026 Gemini dersleri). Kapı kiti bu değişkeni
# görünce `Bilincli-Silme:` / `Kapi-Degisikligi:` beyanlarını GEÇERSİZ sayar: tek satırlık
# beyan bütün commit'i muaf tutuyordu ve kapıya takılan ajanın en ucuz çıkışıydı.
# Uygulayıcı adaptörü bu ortamı devralır; ajanın KENDİ commit'i de aynı kancaya girer.
export TUR_GOZETIMSIZ=1
KAPI_KIT="$KOK/tools/tur_kapilari.py"; KAPI_DUR="$KOK/.tur-KAPI-DUR"
ONARIM_DUR="$KOK/.tur-ONARIM-DUR"   # onarım tavanı durdurması (kalıcı; insan siler)

DUR="$KOK/.tur-DUR"; GUNLUK="$KOK/reports/DONGU_GUNLUGU.md"; BAS=$(date +%s)
log(){ printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*" | tee -a "$GUNLUK" >&2; }
RAPOR_ARACI="$TUR_BECERI_KOK/scripts/rapor_rolu.py"
son_no(){ python3 -I "$RAPOR_ARACI" son --proje "$PROJE" --gunluk "$GUNLUK"; }

# Aynı koruma ilk model girdisinde ve DONGU_BITTI dahil her inceleme sonunda.
# Donmuş metin/ayraç değişmez; yerleştirme yalnız mevcut araçtan geçer.
blok_a_geri_yukle(){
  local dos sonuc rc
  dos="${TUR_BLOKA_DOSYASI:-${TUR_PROFILLER:-$TUR_BECERI_KOK/profiller}/${PROJE}.blok-a.md}"
  [ -f "$dos" ] || return 0
  sonuc=$(python3 "$TUR_BECERI_KOK/scripts/blok-a-sabitle.py" --donmus "$dos" --proje "$PROJE" prompts 2>&1); rc=$?
  case "$rc:$sonuc" in
    0:*"geri yüklendi"*) log "Blok A: donmuş dosyadan geri yüklendi · $sonuc" ;;
    0:*) : ;;
    *) log "⚠ Blok A koruması çalışmadı (rc=$rc): $sonuc"; return "$rc" ;;
  esac
}

# Yalnız köprü/defter kayıtları. Günlüğe SONRADAN yazılmaz: final çağrı bütün
# kapanış satırlarını da alır. Olmayan pathspec bütün git add'ı düşürmesin.
kopru_kaydet(){
  [ "$MOD" != kopru ] && [ "${TUR_COMMIT:-1}" != 0 ] || return 0
  local y staged yollar=() gorev_yollari=()
  for y in "$YOLH" ACIK_SORUNLAR.md CURRENT_STATE.md ARCHIVE_LOG.md prompts reports; do
    [ -e "$y" ] || continue
    if [ -n "${TUR_GOREV_DIZINI:-}" ] && [ "$y" = "$YOLH" ]; then
      gorev_yollari+=("$y")
    else yollar+=("$y"); fi
  done
  if [ -n "${TUR_GOREV_DIZINI:-}" ]; then
    for y in GOREV.md kabul.sh ONCEKI_ACTIVE_TURN.md; do
      [ ! -f "$TUR_GOREV_DIZINI/$y" ] || gorev_yollari+=("$TUR_GOREV_DIZINI/$y")
    done
  fi
  # Başka bir ajanın sahnesini kapanış commit'ine katma.
  staged=$(git diff --cached --name-only)
  [ -z "$staged" ] || { echo "Kapanış kaydedilmedi: sahnede dosya var; git diff --cached --name-only ile incele." >&2; return 1; }
  if [ "${#gorev_yollari[@]}" -gt 0 ]; then git add -f -- "${gorev_yollari[@]}" || return 1; fi
  [ "${#yollar[@]}" -gt 0 ] || return 0
  git add -- "${yollar[@]}" || return 1
  git diff --cached --quiet && return 0
  git commit -q -m "docs(Tur${NO:-00}): defter mührü ve köprü kaydı

${KARAR_SATIRI:-kapanış kaydı}
Otomatik — inceleme, mühür ve köprü kayıtları." || {
    echo "Kapanış commit'i reddedildi; git status --short ile incele." >&2; return 1;
  }
  echo "defter mührü ve köprü kaydı commit'lendi ($(git rev-parse --short HEAD))" >&2
}

cd "$KOK" || exit 2
[ -x "$UYG" ] || { echo "uygulayıcı adaptörü çalıştırılabilir değil: $UYG" >&2; exit 2; }
[ -x "$INC" ] || { echo "inceleyici adaptörü çalıştırılabilir değil: $INC" >&2; exit 2; }
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "git deposu değil: $KOK" >&2; exit 2; }
DAL=$(git branch --show-current)
if [ "$MOD" = kod ] && [ "$GITHUB" != 1 ]; then   # GitHub kipinde ilk divan dongu faz dalını kendisi açar
  case "$DAL" in main|master|"") echo "REDDEDİLDİ: '$DAL' üzerinde gözetimsiz döngü koşmaz." >&2; exit 3;; esac
fi
[ -s prompts/ACTIVE_TURN.md ] || { echo "prompts/ACTIVE_TURN.md yok/boş — ilk turu Özellik 1 ile kur." >&2; exit 4; }
# 5.29.0 — Kapı durdurması KALICIDIR: .tur-DUR başta silinir, bu dosya silinmez. Kararı
# (silme mi, geri alma mı, borç mu) insan verir ve dosyayı kendisi kaldırır.
if [ -f "$KAPI_DUR" ]; then
  echo "REDDEDİLDİ: önceki turda kapı kiti döngüyü durdurdu → $KAPI_DUR" >&2
  sed -n '1,12p' "$KAPI_DUR" | sed 's/^/   /' >&2
  echo "İncele (divan dongu kapi beyanlar ${PROJE}), kararı ver, sonra dosyayı sil." >&2
  exit 6
fi
# Onarım tavanı durdurması da KALICIDIR: aynı faz sonsuz onarıma girip durdurulmuşsa,
# insan (fazı böl / kabulü gözden geçir / ortam hatasını düzelt) karar verip dosyayı silmeli.
if [ -f "$ONARIM_DUR" ]; then
  echo "REDDEDİLDİ: önceki koşuda onarım tavanı döngüyü durdurdu → $ONARIM_DUR" >&2
  sed -n '1,12p' "$ONARIM_DUR" | sed 's/^/   /' >&2
  echo "Fazı böl ya da kabul ölçütünü/ortamı düzelt, sonra dosyayı sil." >&2
  exit 6
fi
rm -f "$DUR"; mkdir -p reports prompts
blok_a_geri_yukle || exit 6

log "başladı · dal=$DAL · tavan=$MAX_TUR tur / $SURE_DK dk"
log "mod=$MOD · uygulayıcı=$(basename "$UYG") · inceleyici=$(basename "$INC")"
# Divan güvenlik kapısı (içerik sınıfı + istem sır taraması, fail-closed; dagit ile aynı kural).
# Askeri/mevzuat içerik yalnız Claude/GPT/Gemini runner'ına gider; sır içeren istem modele gitmez. rc 65/66/67.
icerik_kapi() {   # kullanım: icerik_kapi [İSTEM_DOSYASI]
  local _a=(kapi --kok "$KOK" --uyg "$UYG" --inc "$INC"); [ -n "${TUR_ARASTIRMA_RUNNER:-}" ] && _a+=(--arastirma "$TUR_ARASTIRMA_RUNNER")
  [ -n "${1:-}" ] && _a+=(--metin "$1" --sir "$1")
  python3 -I "$TUR_BECERI_KOK/scripts/icerik-kapi.py" "${_a[@]}"; local _r=$?
  if [ "$_r" -ne 0 ]; then log "GÜVENLİK KAPISI durdurdu (rc=$_r) — model çağrılmadı"; exit "$_r"; fi
}
icerik_kapi

# KESILMIS KOSUNUN KARARI — baslangicta, faz taban sayimindan ONCE islenir.
# Olculdu 12 Eyl 2026, PROJEA: inceleyici Tur96'da F60'i bizzat olcup "bitti" yazdi,
# dongu muhurden once kesildi. Yeniden baslayan dongu karar dosyasina hic bakmadi;
# ilk turun inceleyicisinden hemen once "bayat karar" diye SILDI. Olculmus, commit
# edilmis, kabul edilmis bir faz iz birakmadan kayboldu ve dongu F61'e gecti.
# Silmenin korudugu "cift tik" riski yoktu: yol-haritasi.py idempotenttir, ayni
# karar ikinci kez uygulanirsa "zaten bitti — dokunulmadi" der (olculdu). Sayimdan
# ONCE isliyoruz ki onceki kosunun fazi bu kosunun hedefine sayilmasin.
if [ -s .tur-faz-sonuc ] && [ -f "$YOLH" ] && [ -x "$YH" ]; then
  _KK=$(head -1 .tur-faz-sonuc)
  _KNO=$(son_no)
  if "$YH" --dosya "$YOLH" uygula .tur-faz-sonuc --tur "Tur${_KNO:-?}" >/dev/null 2>&1; then
    log "kesilmiş koşudan kalan karar işlendi (Tur${_KNO:-?}): $_KK"
  else
    log "⚠ kesilmiş koşudan kalan karar İŞLENEMEDİ → $_KK"
    log "   bkz. .tur-faz-sonuc.islenemedi — divan dongu tani $PROJE sebebini gösterir"
  fi
fi

# YOL HARITASI KAPISI — varsa taban sayimi al, hedefi dogrula
FAZ_TABAN=0; YOLH_VAR=0
if [ -f "$YOLH" ] && [ -x "$YH" ]; then
  export TUR_YOL_HARITASI="$YOLH"
  if FAZ_TABAN=$("$YH" --dosya "$YOLH" durum --sayi-bitti 2>/dev/null) && [ -n "$FAZ_TABAN" ]; then
    YOLH_VAR=1
    KALAN=$("$YH" --dosya "$YOLH" durum --sayi-kalan 2>/dev/null || echo 0)
    log "yol haritası: $(basename "$YOLH") · bitmiş $FAZ_TABAN faz · açık $KALAN faz"
    if [ "$FAZ_HEDEF" != 0 ]; then
      log "faz hedefi: bu koşuda $FAZ_HEDEF faz kapanınca durulur (tur tavanı $MAX_TUR)"
      [ "$KALAN" -lt "$FAZ_HEDEF" ] && log "UYARI: açık faz ($KALAN) hedeften ($FAZ_HEDEF) az"
    fi
  else
    log "UYARI: yol haritası okunamadı ($YOLH) — faz sayacı kapalı"
    FAZ_TABAN=0
  fi
  _FAZ_SAYISI_BAS=$(grep -c '^## \[' "$YOLH" 2>/dev/null || echo 0)
elif [ "$FAZ_HEDEF" != 0 ]; then
  log "REDDEDİLDİ: TUR_FAZ_HEDEF=$FAZ_HEDEF verildi ama yol haritası yok: $YOLH"
  exit 5
fi

# ACTIVE_TURN.md hangi adlandırılmış promptun kopyası? (yoksa boş döner)
pointer_no(){
  local f n
  for f in prompts/${PROJE}_${FAZ}_Tur*.md; do
    [ -e "$f" ] || continue
    case "$f" in *ACTIVE_TURN.md) continue;; esac
    if cmp -s "$f" prompts/ACTIVE_TURN.md; then
      n=$(printf '%s' "$f" | sed -n "s/.*_Tur0*\\([0-9]\\{1,\\}\\)_.*/\\1/p")
      [ -n "$n" ] && { printf '%s' "$n"; return 0; }
    fi
  done
  return 0
}

# GLOBAL SAYAC SURUMU: tur numarasi fazdan bagimsizdir (F0_Tur01, F2_Tur03, F1_Tur04 ...)
# Rapor adi IKI bicimde olur; ikisi de ayni turu sayar:
#   kanonik : PROJEA_FazB_Tur29_raporu.md
#   konulu  : PROJEA_FazB_Tur29_test_komut_recetesi_raporu.md
# Yalniz kanonigi saymak turlari geriye dusuruyordu (doktor sayiyordu, surucu saymiyordu).
# Inceleyici KOK icinde calisir ve {YOL_HARITASI} adini oradan cozer. Yol KOK
# DISINDAYSA basename vermek onu YANLIS dosyaya goturur — olculdu 11 Eyl 2026,
# PROJED: profil depo kokundeki 45 fazlik haritayi gosteriyordu, inceleyici
# worktree'deki 16 fazlik eski kopyayi okudu, "sira faz kalmadi" deyip DONGU_BITTI
# yazdi ve gece boyu hic tur kosulmadi.
yolh_etiket(){ case "${1#$2/}" in /*) printf '%s' "$1";; *) printf '%s' "${1#$2/}";; esac; }

# son_no yalnız uygulayıcı raporlarını sayar; inceleyicinin yanlış adını onarmaz/silmez.

for (( t=1; t<=MAX_TUR; t++ )); do
  [ "$GITHUB" = 1 ] && bash "$GH" komut 2>/dev/null | while read -r _k _r; do log "GitHub komutu: /tur $_k${_r:+ $_r}"; done
  [ -f "$DUR" ] && { log "DUR dosyası — temiz duruş"; break; }
  gec=$(( ($(date +%s) - BAS) / 60 ))
  [ "$gec" -ge "$SURE_DK" ] && { log "süre bütçesi doldu (${gec}dk)"; break; }

  ONC=$(son_no); ONC=${ONC:-0}; NO=$(printf '%02d' $((ONC+1)))
  RAPOR="reports/${PROJE}_${FAZ}_Tur${NO}_raporu.md"
  log "── tur $t/$MAX_TUR → Tur${NO} (${gec}dk geçti)"

  # 0a) POINTER ÇÖZÜMLEME — ACTIVE_TURN.md kopya mı, işaretçi mi?
  GIRDI_PROMPT="prompts/ACTIVE_TURN.md"
  if [ "$(wc -c < prompts/ACTIVE_TURN.md | tr -d ' ')" -lt 2048 ]; then
    HEDEF=$(grep -oE 'prompts/[A-Za-z0-9_.-]+\.md' prompts/ACTIVE_TURN.md | grep -v ACTIVE_TURN | head -1)
    if [ -n "$HEDEF" ] && [ -s "$HEDEF" ]; then
      GIRDI_PROMPT="$HEDEF"; log "pointer çözüldü → $HEDEF"
    elif [ -n "$HEDEF" ]; then
      log "POINTER KIRIK: ACTIVE_TURN.md '$HEDEF' diyor ama dosya yok. Duruluyor."; break
    fi
  fi

  # 0a-2) FAZI AKTIF PROMPTTAN TURET (global sayac surumu)
  PFAZ=$(basename "$GIRDI_PROMPT" | sed -n "s/^${PROJE}_\([A-Za-z0-9]*\)_Tur[0-9]*_.*/\1/p")
  if [ -n "$PFAZ" ] && [ "$PFAZ" != "$FAZ" ]; then
    log "faz prompttan güncellendi: $FAZ → $PFAZ"
    FAZ="$PFAZ"
    RAPOR="reports/${PROJE}_${FAZ}_Tur${NO}_raporu.md"
  fi

  # 0a-3) FAZ_ID — aktif promptun hangi yol haritasi fazini kapattigini soyler
  # 5.14.1 — Markdown vurgusuna dayanikli. Inceleyici kimligi kalin yazarsa
  # ('FAZ_ID: **F31**') eski desen eslesmiyordu ve FAZ_ID '—' oluyordu; bu da
  # inceleyici talimatina '—' olarak geciyor, faz sayaci ilerlemiyor ve kosu
  # sessizce tavana kadar bosa donuyordu. Olculdu 11 Eyl 2026, PROJED Tur111.
  FAZ_ID=$(grep -m1 -oE 'FAZ_ID:[[:space:]*_`"'"'"']*'"${FAZ_KIMLIK_ERE}" "$GIRDI_PROMPT" 2>/dev/null | grep -oE "${FAZ_KIMLIK_ERE}")
  FAZ_ID="${FAZ_ID:-—}"
  export TUR_FAZ_ID="$FAZ_ID"   # kapı kiti: gözetimsiz çekirdek beyanı etkin fazı göstermeli
  [ "$YOLH_VAR" = 1 ] && log "faz kimliği: $FAZ_ID"

  # ONARIM TAVANI (5.38.0) — OpenResearch deney ağacındaki "cevaplamayan düğümde onarım
  # tavanı" kuralının tur karşılığı: aynı FAZ_ID üst üste N tur açık kalırsa (kabul kapısı
  # kapanmıyor, işaretçi yeni faza geçmiyor) döngü sonsuz onarıma girmesin diye DURUR ve
  # insan kararı ister. Faz kapanınca bir sonraki tur farklı FAZ_ID gösterir, sayaç sıfırlanır.
  # Büyük faz birkaç tur sürebilir; varsayılan 3 iki çalışan tura izin verir, 3.'de durur.
  ONARIM_TAVANI="${TUR_ONARIM_TAVANI:-3}"   # 0 = kapalı
  if [ "$ONARIM_TAVANI" -gt 0 ] && [ "$FAZ_ID" != "—" ]; then
    if [ "$FAZ_ID" = "${_ONCEKI_FAZ_ID:-}" ]; then
      _AYNI_FAZ=$(( ${_AYNI_FAZ:-1} + 1 ))
    else
      _AYNI_FAZ=1
    fi
    _ONCEKI_FAZ_ID="$FAZ_ID"
    if [ "$_AYNI_FAZ" -ge "$ONARIM_TAVANI" ]; then
      log "🔴 ONARIM TAVANI — $FAZ_ID $_AYNI_FAZ turdur açık/kapanmadı; döngü DURDU, insan kararı gerekiyor"
      { printf '# Onarım tavanı — %s\n\n' "$(date '+%F %T')"
        printf 'FAZ %s üst üste %s tur açık kaldı: kabul kapısı kapanmadı, işaretçi yeni faza geçmedi.\n\n' "$FAZ_ID" "$_AYNI_FAZ"
        printf 'Olası sebepler ve karar:\n'
        printf -- '- (a) faz fazla büyük → deftere böl (alt fazlara ayır).\n'
        printf -- '- (b) kabul ölçütü ulaşılamaz/yanlış → kabul satırını gözden geçir.\n'
        printf -- '- (c) ALTYAPI/ORTAM hatası kodu engelliyor (eksik bağımlılık, yanlış yorumlayıcı,\n'
        printf '      port/izin) → bu bir "başarısız faz" DEĞİL, ortamı düzelt; ölçüm ile altyapı hatasını karıştırma.\n\n'
        printf 'Kararı ver, gerekli düzeltmeyi yap, sonra bu dosyayı sil ve döngüyü yeniden başlat.\n'
        printf 'Tavanı bu koşu için gevşetmek istersen: TUR_ONARIM_TAVANI=<N> (0=kapalı).\n'
      } > "$ONARIM_DUR"
      break
    fi
  fi
  if [ "$GITHUB" = 1 ]; then
    if _GD=$(bash "$GH" dal "$FAZ_ID" 2>&1); then
      [ "$_GD" != "$DAL" ] && log "GitHub kipi: faz dalı $(printf '%s' "$_GD" | tail -1)"
      DAL=$(printf '%s' "$_GD" | tail -1)
    else
      log "🔴 GitHub kipi: faz dalı hazırlanamadı — $(printf '%s' "$_GD" | tail -1)"; break
    fi
  fi

  # 0a-4) RAPOR ADI SON ÇARE — etiket faz KİMLİĞİ biçimindeyse ve promptun FAZ_ID'si
  # BAŞKA BİR FAZI gösteriyorsa rapor adı FAZ_ID'den alınır.
  # Niçin: inceleyici kanonik kurala uyup ACTIVE_TURN.md'ye TAM KOPYA yazdığında
  # 0a-2'deki desen basename'de _TurNN_ bulamaz, PFAZ boş kalır ve rapor profildeki
  # ESKİ faz adıyla kaydedilir. Ölçüldü: PROJED'da 51 ardışık turda
  # 'PROJED_F01_TurNNN_raporu.md' üretildi (CURRENT_STATE "harness düzeltmesi
  # bekliyor" diye kayıt düşmüştü). 18 Eyl 2026'da kapatıldı.
  # KAPSAM: yalnız `F<sayı>` biçimli etiketler; serbest etiket (FazB, Sprint3…) ve
  # yalnız yazımı farklı olan aynı numara (F1 ↔ F01) DOKUNULMAZ — adlandırma
  # sözleşmesi bozulmasın.
  if [ -z "${PFAZ:-}" ] && [ "$FAZ_ID" != "—" ]      && printf '%s' "$FAZ" | grep -qE "^${FAZ_KIMLIK_ERE}$"      && [ "$FAZ" != "$FAZ_ID" ]; then
    log "faz rapor adı için FAZ_ID'den alındı: $FAZ → $FAZ_ID (prompt dosya adı taşımıyordu)"
    FAZ="$FAZ_ID"
    RAPOR="reports/${PROJE}_${FAZ}_Tur${NO}_raporu.md"
  fi

  # 0b) BAYAT POINTER KAPISI — pointer geride kalmışsa iş tekrarlanmasın
  PNO=$(printf '%s' "$GIRDI_PROMPT" | sed -n "s/.*_Tur0*\([0-9]\{1,\}\)_.*/\1/p")
  [ -z "$PNO" ] && PNO=$(pointer_no)
  if [ -n "$PNO" ] && [ "$((10#$PNO))" -lt "$((10#$NO))" ]; then
    log "BAYAT POINTER: ACTIVE_TURN.md Tur$PNO promptu, Tur$NO bekleniyor."
    log "  Son rapor Tur$ONC. Aradaki turlar pointer güncellenmeden koşulmuş."
    log "  Düzeltme: inceleyiciyi son rapor üzerinde bir kez çalıştır ya da"
    log "  doğru promptu prompts/ACTIVE_TURN.md'ye kopyala. Duruluyor."
    break
  fi
  [ -n "$PNO" ] && log "pointer taze (Tur$PNO)"

  # 1) UYGULAYICI
  # 5.14.1 — Tur oncesi HEAD. Uygulayici kendi commit'ini atan bir ajansa
  # surucunun 'git add' adimi bos kalir; eski olcut bunu "kod degismedi"
  # sayiyordu. Olculdu 11 Eyl 2026, PROJEA: dort turun dordu de gercekten
  # calisti (4 faz, +2315 satir, test 1125->1207) ama dordunde de yanlis
  # uyari basildi. Yanlis alarm gercek bir bos turu gorunmez kilar.
  _HEAD_BAS=$(git rev-parse HEAD 2>/dev/null || echo yok)
  # 5.33.0 — DEFTER KORUMASI (isteğe bağlı, TUR_DEFTER_KORUMA=1). Tiki yalnız betik atar;
  # uygulayıcı turunda faz işareti değişirse geri alınır (5.34.0: yalnız tik, notlar serbest). Ölçüldü 17 Eyl 2026, PROJEC:
  # Gemini F212'yi inceleyici kararı OLMADAN [x] yaptı ve kanıt satırına kendi "İNCELEYİCİ
  # ONAYI" ifadesini yazdı; .tur-faz-sonuc koruması bu yolu kapsamıyordu.
  _DEFTER_ONCE=""
  if [ "${TUR_DEFTER_KORUMA:-0}" = 1 ] && [ -f "$YOLH" ]; then
    _DEFTER_ONCE=$(mktemp); cp "$YOLH" "$_DEFTER_ONCE"
  fi
  icerik_kapi "$GIRDI_PROMPT"
  "$UYG" "$GIRDI_PROMPT" "$RAPOR"; rc=$?
  if [ -n "$_DEFTER_ONCE" ]; then
    if ! cmp -s "$_DEFTER_ONCE" "$YOLH"; then
      # 5.34.0 — yalnız TİK geri alınır (başlık işareti + `- bitti:` satırı); notlar korunur.
      # Ölçüldü 19 Eyl 2026, PROJEC Tur291: tam geri alma, aynı pencerede yazılan kullanıcı
      # kararı notunu sildi. Yardımcı çalışamazsa güvenli taraf: tam geri alma.
      _IHLAL_KOPYA=$(mktemp); cp "$YOLH" "$_IHLAL_KOPYA"
      _TIK=$(python3 "$(dirname "$YH")/defter-tik-koru.py" "$_DEFTER_ONCE" "$YOLH"); _trc=$?
      case $_trc in
        0)  log "defter: uygulayıcı turunda metin değişti, faz işaretleri aynı — dokunulmadı" ;;
        10) cp "$_IHLAL_KOPYA" "reports/defter-ihlali-Tur${NO}.md" 2>/dev/null || true
            log "⚠ ROL İHLALİ: uygulayıcı turunda faz işareti değişti — yalnız işaretler geri alındı: $_TIK (notlar korundu)" ;;
        *)  cp "$_IHLAL_KOPYA" "reports/defter-ihlali-Tur${NO}.md" 2>/dev/null || true
            cp "$_DEFTER_ONCE" "$YOLH"
            log "⚠ defter tik koruması çalışamadı (rc=$_trc) — güvenli taraf: defter TAMAMEN geri alındı" ;;
      esac
      rm -f "$_IHLAL_KOPYA"
    fi
    rm -f "$_DEFTER_ONCE"
  fi
  case $rc in
    0) : ;;
    2) log "KOTA doldu — temiz duruş"; break ;;
    4) log "DUR — temiz duruş"; break ;;
    *) log "uygulayıcı hata verdi (rc=$rc) — duruluyor"; break ;;
  esac
  [ -s "$RAPOR" ] || { log "rapor boş üretildi — duruluyor"; break; }
  if [ -f .tur-kullanim ]; then
    read -r kg kc kc_usd < .tur-kullanim; rm -f .tur-kullanim
    TOP_TOK=$(( TOP_TOK + kg + kc ))
    TOP_USD=$(python3 -c "print(f'{$TOP_USD + $kc_usd:.4f}')")
    log "kullanım: bu tur $(( kg + kc )) token · toplam $TOP_TOK token / \$$TOP_USD"
  fi
  cp "$RAPOR" reports/ACTIVE_REPORT.md
  log "rapor: $RAPOR ($(wc -c <"$RAPOR"|tr -d ' ') bayt)"

  # 2) COMMIT — yalnız kod modunda (köprü modunda yerelde kod yazılmaz)
  # TUR_COMMIT=0 → otomatik commit KAPALI. Bazı projelerin plan/devir talimatı
  # "stage/commit/push yetkilendirilmez" diyor; sürücü bunu desteklemezse
  # o plan hiç başlatılamaz. Kapalıyken degisiklikler calisma agacinda kalir.
  _KOD_DEGISTI=1
  if [ "${TUR_COMMIT:-1}" = "0" ]; then log "otomatik commit KAPALI (TUR_COMMIT=0) — değişiklikler çalışma ağacında"; else
  if [ "$MOD" = kopru ]; then log "köprü modu — commit yok, kod sunucuda"; else
  # IZIN DISI SAHNE — surucu yalniz izinli yollari ekler, ama `git commit` o an
  # sahnede ne varsa onu da alir. Uygulayici dosyayi kendisi sahnelerse izinli yol
  # korumasi (git add -A yasaginin karsiligi) devre disi kalir. Olculdu 13 Eyl 2026,
  # PROJEA Tur107: uygulayici `git add` yapti, depo kokundeki denetim_izi.py izinli
  # yollarin disinda oldugu halde commit'e girdi. Bu kez defter o dosyayi istiyordu;
  # istemeseydi kilitli bir dosya da ayni yoldan girerdi. ENGELLEMIYORUZ (defter kok
  # dosyasi isteyebilir), GORUNUR kiliyoruz.
  # shellcheck disable=SC2086
  _IZIN_DISI=$(git diff --cached --name-only 2>/dev/null | while IFS= read -r _y; do
      _ok=0
      for _i in $IZINLI_YOLLAR reports prompts YOL_HARITASI.md ACIK_SORUNLAR.md CURRENT_STATE.md ARCHIVE_LOG.md; do
        # (case burada KULLANILMAZ: bash 3.2'de $(...) icindeki case deseninin ")" isareti
        #  ikameyi erken kapatir ve sozdizimi hatasi verir — olculdu)
        if [ "$_y" = "$_i" ] || [ "${_y#"$_i"/}" != "$_y" ]; then _ok=1; break; fi
      done
      [ "$_ok" = 0 ] && printf '%s ' "$_y"
    done)
  if [ -n "$_IZIN_DISI" ]; then
    log "⚠ İZİN DIŞI SAHNE: uygulayıcı izinli yolların dışındaki dosyayı kendisi sahneledi → $_IZIN_DISI"
    log "   commit'e girecek; defterin 'dosyalar' satırı bunu istemiyorsa inceleyici reddetmeli"
  fi
  # shellcheck disable=SC2086
  if [ -n "${TUR_GOREV_DIZINI:-}" ]; then
    # .tur-* gitignore kuralı görev sözleşmesini kayıtsız bırakmasın.
    # Force yalnız görev köprüsü ve uygulayıcının mutasyon manifestine uygulanır.
    for _gf in GOREV.md YOL_HARITASI.md kabul.sh ONCEKI_ACTIVE_TURN.md mutasyon.json; do
      [ ! -f "$TUR_GOREV_DIZINI/$_gf" ] || git add -f -- "$TUR_GOREV_DIZINI/$_gf"
    done
  fi
  git add -- $IZINLI_YOLLAR 2>/dev/null
  if ! git diff --cached --quiet 2>/dev/null; then
    if git commit -q -m "Tur${NO}: gözetimsiz döngü turu

Rapor: $RAPOR · adaptör: $(basename "$UYG")
Otomatik commit — insan incelemesi bekliyor."; then log "commit $(git log -1 --format=%h)"
    else
      # 5.29.0 — Kanca reddetti. Eskiden sonuç hiç loglanmıyor, değişiklik sahnede kalıyor ve
      # SONRAKİ tur onun üstüne yazıyordu — ezilmenin tam kaynağı. Artık döngü durur.
      log "🔴 COMMIT KAPIDA DURDU — kanca turun değişikliğini reddetti; değişiklik sahnede bekliyor"
      printf 'Tur%s · %s · sürücü commit'"'"'i kancada reddedildi\nsahnedeki dosyalar:\n%s\n' \
        "$NO" "$(date '+%F %T')" "$(git diff --cached --name-only)" > "$KAPI_DUR"
      break
    fi
  elif [ "$(git rev-parse HEAD 2>/dev/null || echo yok)" != "$_HEAD_BAS" ]; then
    log "uygulayıcı kendi commit'ini attı — sürücü commit'i gereksiz"
  else _KOD_DEGISTI=0; log "kod değişikliği yok — commit atlandı"; fi
  fi
  fi

  # 2b) TUR SONU KAPISI (5.29.0) — kanca `--no-verify` ile atlanabilir ve uygulayıcı kendi
  # commit'ini atabilir; aynı hükümler burada turun TAMAMINA gözetimsiz kipte yeniden uygulanır.
  # Kırmızıysa inceleyici KOŞMAZ (fazı mühürleyemez) ve döngü kalıcı olarak durur.
  # Projenin kendi eşdeğer kapısı (TUR_KAPI_TUR_SONU) kiti geçersiz kılar; komut TUR_ARALIK'i okur.
  if [ "$MOD" != kopru ] && { [ -n "${TUR_KAPI_TUR_SONU:-}" ] || [ -f "$KAPI_KIT" ]; } && [ "$_HEAD_BAS" != yok ]; then
    if [ -n "${TUR_KAPI_TUR_SONU:-}" ]; then
      _KAPI_CIKTI=$(TUR_ARALIK="$_HEAD_BAS..HEAD" bash -c "$TUR_KAPI_TUR_SONU" 2>&1); _krc=$?
    else
      _KAPI_CIKTI=$(TUR_KAPI_KOK="$KOK" "${TUR_PYTHON:-python3}" "$KAPI_KIT" tur-sonu --aralik "$_HEAD_BAS..HEAD" 2>&1); _krc=$?
    fi
    if [ "$_krc" -ne 0 ]; then
      log "🔴 TUR SONU KAPISI (rc=$_krc) — döngü DURDU, insan incelemesi gerekiyor"
      printf '%s\n' "$_KAPI_CIKTI" | grep -E '🔴|⚑|⛔' | head -20 | while IFS= read -r _s; do log "   $_s"; done
      { printf 'Tur%s · %s · rc=%s · aralık %s..%s\n\n' "$NO" "$(date '+%F %T')" "$_krc" \
          "$_HEAD_BAS" "$(git rev-parse HEAD)"; printf '%s\n' "$_KAPI_CIKTI"; } > "$KAPI_DUR"
      printf '\n## 🔴 Tur%s — kapı kiti döngüyü durdurdu (%s)\n\n- ayrıntı: `.tur-KAPI-DUR`\n- insan kararı: ezilme / beyan / bağsız modül / kilit; karar sonrası dosyayı sil\n' \
        "$NO" "$(date +%F)" >> ACIK_SORUNLAR.md
      break
    fi
    log "tur sonu kapısı temiz"
  fi

  # 3) İNCELEYİCİ
  # 23 Eyl 2026 — `divan dongu dur` "koşan tur bitince" der; eskiden uygulayıcı kod yazmış olsa da inceleyici
  # atlanıyordu → incelenmemiş, mühürsüz iş kalıyordu (PROJEG Tur03'te zararsız yakalandı).
  # Artık yalnız turda hiçbir değişiklik yoksa atlanır; varsa inceleyici koşar, döngü sonra durur (131).
  if [ -f "$DUR" ]; then
    if [ "$(git rev-parse HEAD 2>/dev/null)" = "$_HEAD_BAS" ] && [ -z "$(git status --porcelain --untracked-files=no 2>/dev/null)" ]; then
      log "DUR — bu turda değişiklik yok, inceleyici atlandı"; break
    fi
    log "DUR — turda değişiklik var: yarım iş kalmasın diye inceleyici koşuyor, ardından durulacak"
  fi
  SON=$(printf '%02d' $((10#$NO + 1)))
  SABLON="${TUR_TALIMAT_SABLON:-$TUR_BECERI_KOK/resources/inceleyici_talimat.md}"
  [ -f "$SABLON" ] || { log "inceleyici şablonu yok: $SABLON"; break; }
  [ -f ACIK_SORUNLAR.md ] || printf '# Açık Sorunlar\n\n_(henüz yok)_\n' > ACIK_SORUNLAR.md
  sed -e "s|{KOK}|$KOK|g" -e "s|{DAL}|$DAL|g" -e "s|{MOD}|$MOD|g" \
      -e "s|{RAPOR}|$RAPOR|g" -e "s|{PROJE}|$PROJE|g" -e "s|{FAZ}|$FAZ|g" \
      -e "s|{NO}|$NO|g" -e "s|{SONRAKI}|$SON|g" -e "s|{IZINLI_YOLLAR}|$IZINLI_YOLLAR|g" \
      -e "s|{FAZ_ID}|$FAZ_ID|g" -e "s|{YOL_HARITASI}|$(yolh_etiket "$YOLH" "$KOK")|g" \
      -e "s|{HEAD_BAS}|$([ "$_HEAD_BAS" = yok ] && echo HEAD~1 || echo "${_HEAD_BAS:0:12}")|g" \
      "$SABLON" > .tur-inceleyici.md
  # Projeye özgü inceleyici notu talimata tam bir kez eklenir. Çift ekleme aynı
  # 4.8 KB'lık PROJEC notunu her inceleme promptunda iki kez taşıyordu.
  _INOT="${TUR_PROFILLER:-$TUR_BECERI_KOK/profiller}/$PROJE.inceleyici-not.md"
  [ -f "$_INOT" ] && { printf '\n## 7. Proje notu — %s (bağlayıcı)\n\n' "$PROJE"; cat "$_INOT"; } >> .tur-inceleyici.md

  # 5.14.0 — BAYAT ACIK SORUN, UYARI DEGIL GOREV. Doktor bunlari sayiyordu ama
  # uyariyi kimse okumuyordu: olculdu 11 Eyl 2026'da PROJEA 17, PROJEF 76,
  # PROJEC 3 madde, en eskisi 45 turdur duruyordu. Defter kendi daliyla
  # celisirken dongu uzerinde kosmayi surduruyor. Uyariyi her turda
  # inceleyicinin onune koyuyoruz; kapatma karari yine olcume dayanir.
  _BAYAT=$(python3 - "$NO" <<'PY' 2>/dev/null
import sys, re, pathlib
son = int(sys.argv[1])
p = pathlib.Path("ACIK_SORUNLAR.md")
if not p.exists():
    sys.exit(0)
lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
c = 0
for line in lines:
    s = line.strip()
    if s.startswith("- [Tur") and "SÜREGELEN" not in s:
        m = re.search(r"Tur(\d+)", s)
        if m:
            n = int(m.group(1))
            if son - n > 5:
                print(f"  - Tur{n}: {s[:100]}")
                c += 1
                if c >= 12:
                    break
PY
)
  if [ -n "$_BAYAT" ]; then
    { echo
      echo "## ⚠ BU TURUN ZORUNLU DEFTER HİJYENİ"
      echo
      echo "\`ACIK_SORUNLAR.md\` içinde beş turdan uzun süredir duran ve \`⚠ SÜREGELEN\`"
      echo "damgası taşımayan maddeler var. Her biri için ÜÇ seçenekten birini uygula:"
      echo
      echo "1. **Ölç ve kapandığını gör** → maddeyi SİL, kanıtı \`ARCHIVE_LOG.md\`'ye yaz."
      echo "2. **Hâlâ açık** → satır başına \`⚠ SÜREGELEN\` ekle ve neden kapanmadığını yaz."
      echo "3. **Ölçemiyorsun** → maddeye \`⚠ SÜREGELEN (ölçülemedi: <sebep>)\` yaz."
      echo
      echo "Hiçbirini yapmadan geçme. Rapordaki duruma inanma, kapıyı kendin ölç."
      echo
      echo "$_BAYAT"
    } >> .tur-inceleyici.md
    log "defter hijyeni: $(printf '%s\n' "$_BAYAT" | grep -c '^  - ') bayat madde inceleyiciye bildirildi"
  fi

  ONCEKI_HASH=$(md5 -q prompts/ACTIVE_TURN.md 2>/dev/null || md5sum prompts/ACTIVE_TURN.md | cut -d' ' -f1)
  ONCEKI_BLOKA=$(awk '/^=== BLOK B/{exit} {print}' prompts/ACTIVE_TURN.md 2>/dev/null \
                 | { md5 -q 2>/dev/null || md5sum | cut -d' ' -f1; })
  # Bu noktada (uygulayicidan SONRA, inceleyiciden ONCE) karar dosyasi varsa onu
  # UYGULAYICI yazmistir: onceki turun karari muhurde tuketildi, kesilmis kosunun
  # karari baslangicta islendi. Faz karari inceleyicinin hukmudur — uygulayici
  # kendi isini "bitti" diye muhurleyemez. Silinir, ama sessizce degil.
  # Olculdu 12 Eyl 2026, PROJEF: uygulayici (Gemini) raporuyla birlikte
  # "F58 bitti" karari yazdi ve bunu ozetinde "yazıldı" diye bildirdi.
  if [ -s .tur-faz-sonuc ]; then
    log "⚠ ROL İHLALİ: uygulayıcı faz kararı yazdı → $(head -1 .tur-faz-sonuc | cut -c1-100)"
    log "   karar inceleyicinin hükmüdür; dosya siliniyor, mühür ATILMAYACAK"
  fi
  rm -f .tur-faz-sonuc
  # 23 Eyl 2026 — KASTEN BOZMA İZİ (PROJEG Tur01): uygulayıcı kasten bozmayı geri almadan bitirdi,
  # sürücü commit'i bozuk kodu kaydetti. Turun eklediği satırlarda bozma işareti aranır (test dosyaları hariç).
  if [ "$_HEAD_BAS" != yok ]; then
    _BOZ=$(git diff "$_HEAD_BAS" HEAD -- . ':(exclude)*test*' ':(exclude)*.md' 2>/dev/null \
      | grep -E '^\+[^+]' | grep -iE 'kasten[ _-]?bozma|KASTEN|mutation[ _-]?test|geçici olarak (kaldırıldı|yorumlandı)' | head -3)
    if [ -n "$_BOZ" ]; then
      log "⚠ KASTEN BOZMA İZİ turun commit'inde: $(printf '%s' "$_BOZ" | head -1 | cut -c1-110)"
      printf '\n## ⚠ Tur%s — kasten bozma izi commit'"'"'te (%s)\n\n- Turun eklediği üründe bozma işareti var; geri alınmamış olabilir. Sonraki tur ÖNCE bunu doğrulamalı.\n```\n%s\n```\n' \
        "$NO" "$(date +%F)" "$_BOZ" >> ACIK_SORUNLAR.md
    fi
  fi
  _HEAD_INC=$(git rev-parse HEAD 2>/dev/null || echo yok)
  _RAPOR_ONCE=$(python3 -I "$RAPOR_ARACI" anlik --proje "$PROJE")
  icerik_kapi .tur-inceleyici.md
  "$INC" .tur-inceleyici.md .tur-ozet.md; rc=$?
  # Başlığı yanlış/eksik olsa da bu aralıkta yazılan raporun tarafı bellidir.
  printf '%s' "$_RAPOR_ONCE" | python3 -I "$RAPOR_ARACI" kaydet --proje "$PROJE" --gunluk "$GUNLUK"
  # 23 Eyl 2026 — İNCELEYİCİ ROL SINIRI (PROJEG Tur01: Codex inceleyici ürün kodunu kendisi düzeltip
  # commit'ledi). Geri alınmaz — düzeltme doğru olabilir — ama görünür kılınır; insan karar verir.
  if [ "$_HEAD_INC" != yok ] && [ "$(git rev-parse HEAD 2>/dev/null)" != "$_HEAD_INC" ]; then
    _URUN=$(git diff --name-only "$_HEAD_INC" HEAD 2>/dev/null | grep -vE '^(prompts/|reports/|docs/YOL_HARITASI|CURRENT_STATE|ACIK_SORUNLAR|ARCHIVE_LOG|TUR_KARTI)' | head -5)
    if [ -n "$_URUN" ]; then
      log "⚠ ROL İHLALİ: inceleyici ürün dosyası commit'ledi → $(printf '%s' "$_URUN" | tr '\n' ' ' | cut -c1-120)"
      printf '\n## ⚠ Tur%s — inceleyici ürün kodu değiştirdi (%s)\n\n- Dosyalar: %s\n- İnceleyici kod yazmaz; değişikliği insan gözden geçirmeli (`git log %s..HEAD`).\n' \
        "$NO" "$(date +%F)" "$(printf '%s' "$_URUN" | tr '\n' ' ')" "${_HEAD_INC:0:12}" >> ACIK_SORUNLAR.md
    fi
  fi
  case $rc in
    0) : ;;
    4) log "DUR — temiz duruş"; break ;;
    *) log "inceleyici hata verdi (rc=$rc) — köprü yarım kalmasın diye duruluyor"; break ;;
  esac

  if [ -f .tur-kullanim-inceleyici ]; then
    read -r ig _ iusd < .tur-kullanim-inceleyici; rm -f .tur-kullanim-inceleyici
    TOP_TOK=$(( TOP_TOK + ig ))
    TOP_USD=$(python3 -c "print(f'{$TOP_USD + $iusd:.4f}')")
    log "inceleyici kullanımı: $ig token · toplam $TOP_TOK / \$$TOP_USD"
  fi
  OZET=$(head -c 800 .tur-ozet.md 2>/dev/null)
  { echo; echo "### Tur${NO} — inceleyici özeti"; echo "$OZET"; } >> "$GUNLUK"
  blok_a_geri_yukle || break
  # DONGU_BITTI: inceleyici kosunun bittigine hukmetti. AMA once MUHUR atilir.
  # Olculdu 12 Eyl 2026, PROJED: inceleyici F43'u 16/16 ve tam paket 1960/1960 ile
  # dogruladi, ".tur-faz-sonuc" dosyasina "F43 bitti · kanit" yazdi VE ayni ozette
  # DONGU_BITTI dedi. Eski akis burada kirilip cikiyordu; muhur asagida, 3b blogunda
  # oldugu icin hic atilmadi ve faz defterde ACIK kaldi. Kanit uretildiyse mühür
  # her kosulda islenir — kararin islenmesi, kosunun devam etmesinden bagimsizdir.
  case "$OZET" in *DONGU_BITTI*)
    if [ "$YOLH_VAR" = 1 ] && [ -s .tur-faz-sonuc ]; then
      _K=$(head -1 .tur-faz-sonuc)
      if "$YH" --dosya "$YOLH" uygula .tur-faz-sonuc --tur "Tur${NO}" >/dev/null 2>&1; then
        log "yol haritası (duruş öncesi mühür): $_K"
      else
        log "yol haritası: karar işlenemedi → $_K"
      fi
      rm -f .tur-faz-sonuc
    fi
    # "Is bitti" bir hukumdur, olcum degil. Deftere bak: acik ve engelsiz faz varsa
    # inceleyici yanilmistir; sessizce durmak insani "bitti" sanip birakmaya iter.
    # grep -c sifir eslesmede rc=1 verir; "|| echo 0" ikinci satir basar ve
    # sayi karsilastirmasi patlar. Tek satir al.
    _KALAN=$("$YH" --dosya "$YOLH" sonraki -n 99 --liste 2>/dev/null | grep -c '·' | tail -1)
    _KALAN=${_KALAN:-0}
    if [ "${_KALAN:-0}" -gt 0 ]; then
      log "⚠ inceleyici 'iş bitti' dedi AMA defterde $_KALAN koşulabilir faz var — yanlış okuma olabilir"
      log "  özet: .tur-ozet.md · yeniden hizalamak için: divan dongu devral $PROJE"
    else
      log "inceleyici: iş bitti — temiz duruş"
    fi
    break;; esac

  YENI_HASH=$(md5 -q prompts/ACTIVE_TURN.md 2>/dev/null || md5sum prompts/ACTIVE_TURN.md | cut -d' ' -f1)
  [ "$ONCEKI_HASH" = "$YENI_HASH" ] && { log "ACTIVE_TURN.md değişmedi — kısır döngü riski, duruluyor"; break; }
  log "inceleyici tamam → Tur${SON} promptu hazır"

  # ── TUR SAĞLIK KONTROLÜ ────────────────────────────────────────────────
  # Bir tur "başarılı" (rc=0) dönüp yine de HİÇBİR İŞ YAPMAMIŞ olabilir: adaptör
  # sözleşmesi yalnız "süreç hatasız bitti" der, "iş yapıldı" demez. Bu blok o
  # farkı görünür kılar; döngüyü durdurmaz ama günlüğe ⚠ basar ve bildirim atar.
  # Kapatmak icin: TUR_SAGLIK=0
  if [ "${TUR_SAGLIK:-1}" != 0 ]; then
    _SU=""
    _RB=$(wc -c <"$RAPOR" 2>/dev/null | tr -d ' '); _RB=${_RB:-0}
    [ "$_RB" -lt "${TUR_RAPOR_ASGARI:-800}" ] && _SU="$_SU rapor-çok-kısa(${_RB}B)"
    [ "${_KOD_DEGISTI:-1}" = 0 ] && _SU="$_SU kod-değişmedi"
    _YENI_BLOKA=$(awk '/^=== BLOK B/{exit} {print}' prompts/ACTIVE_TURN.md 2>/dev/null \
                  | { md5 -q 2>/dev/null || md5sum | cut -d' ' -f1; })
    if ! grep -qm1 '^=== BLOK B' prompts/ACTIVE_TURN.md 2>/dev/null; then
      _SU="$_SU blokB-ayracı-yok"
    elif [ -n "$ONCEKI_BLOKA" ] && [ "$ONCEKI_BLOKA" != "$_YENI_BLOKA" ]; then
      _SU="$_SU blokA-değişti(girdi-bütünlüğü; önbellek-kullanımı-ölçülmedi)"
    fi
    _BB=$(awk 'f{print} /^=== BLOK B/{f=1}' prompts/ACTIVE_TURN.md 2>/dev/null | wc -c | tr -d ' ')
    [ "${_BB:-0}" -gt "${TUR_BLOKB_TAVAN:-6144}" ] && _SU="$_SU blokB-büyük(${_BB}B)"
    # DIKKAT: bu blok faz muhrunden ONCE kosar; .tur-faz-sonuc henuz yerinde
    # durur (muhur onu okuyup siler). O yuzden bayrak degil dosya sinanir.
    if [ "$YOLH_VAR" = 1 ] && [ "$FAZ_ID" != "—" ] && [ ! -s .tur-faz-sonuc ]; then
      _SU="$_SU faz-kararı-yazılmadı"
    fi
    # Faz hedefli kosuda FAZ_ID yoksa faz sayaci HIC ilerlemez ve kosu sessizce
    # tur tavanina kadar baska is yapar. Olculdu 10 Eyl 2026, PROJEC: dokuz tur,
    # her birinde "faz kimliği: —", hedef F02 hic kosulmadi, ~$21 harcandi.
    if [ "$FAZ_HEDEF" != 0 ] && [ "$FAZ_ID" = "—" ]; then
      _SU="$_SU faz-kimliği-yok(hedef-ilerlemiyor)"
    fi
    # ÖLÇEMEDIM İTİRAFI — inceleyici kapiyi kosamadigini yazip yine de mühürlerse
    # faz "bitti" görünür ama ÖLÇÜLMEMİŞTİR. Olculdu 11 Eyl 2026, PROJED:
    # 26 tur üst üste "canlı pytest reddedildi", her seferinde kaynak okumaya
    # düşülmüş, fazlar yine kapanmış. Sayac dosyada tutulur; üst üste arttikca
    # uyari sertlesir.
    if [ -s .tur-ozet.md ] && grep -qiE 'reddedildi|izin reddi|permission denied|koşamadı|calistiramadi|çalıştıramadı' .tur-ozet.md 2>/dev/null; then
      _OS=$(cat .tur-olcemedim 2>/dev/null || echo 0); _OS=$((_OS+1)); printf '%s\n' "$_OS" > .tur-olcemedim
      _SU="$_SU inceleyici-ölçemedi(${_OS}.ardışık)"
      [ "$_OS" -ge 3 ] && log "⚠⚠ İNCELEYİCİ $_OS TURDUR KAPIYI ÖLÇEMİYOR — mühürler kaynak okumasına dayanıyor. TUR_INCELEYICI_OLCUM ile gerekli komuta izin ver."
    else
      rm -f .tur-olcemedim
    fi
    # Yol haritasi defterdir; imleri betik yazar, faz EKLEMEK modelin isi degil.
    if [ "$YOLH_VAR" = 1 ] && [ -n "${_FAZ_SAYISI_BAS:-}" ]; then
      _FS=$(grep -c '^## \[' "$YOLH" 2>/dev/null || echo 0)
      [ "$_FS" -gt "$_FAZ_SAYISI_BAS" ] && \
        _SU="$_SU yol-haritası-büyüdü(${_FAZ_SAYISI_BAS}→${_FS})"
    fi
    if [ -n "$_SU" ]; then
      log "⚠ TUR SAĞLIK UYARISI (Tur${NO}):$_SU"
      log "   bu tur hatasız bitti ama yukarıdakiler işin boşa gitmiş olabileceğini gösterir"
      command -v osascript >/dev/null && osascript -e \
        "display notification \"Tur${NO}:$_SU\" with title \"tur · sağlık uyarısı\"" 2>/dev/null
    else
      log "tur sağlık: temiz"
    fi
  fi

  # 3b) YOL HARITASI MÜHRÜ — tiki BETIK atar, model degil.
  # Inceleyici .tur-faz-sonuc dosyasina tek satir yazar: "F03 bitti · kanit".
  # Dosya yoksa hicbir sey isaretlenmez; tik atmamak guvenli varsayilandir.
  if [ "$YOLH_VAR" = 1 ]; then
    if [ -s .tur-faz-sonuc ]; then
      KARAR_SATIRI=$(head -1 .tur-faz-sonuc)
      # 23 Eyl 2026: aracin hata ciktisi >/dev/null'a gidiyordu. F246 tiki dustu,
      # gunlukte yalnizca "sebep: bilinmiyor" kaldi ve neden olculemedi (elle ayni
      # komut saniyeler sonra GECTI). Cikti artik gunluge dusuyor.
      _UYG_CIKTI=$("$YH" --dosya "$YOLH" uygula .tur-faz-sonuc --tur "Tur${NO}" 2>&1); _UYG_RC=$?
      if [ "$_UYG_RC" = 0 ]; then
        log "yol haritası: $KARAR_SATIRI"
      else
        log "yol haritası: karar işlenemedi (rc=$_UYG_RC) → $KARAR_SATIRI"
        printf '%s\n' "$_UYG_CIKTI" | tail -6 | while IFS= read -r _satir; do
          [ -n "$_satir" ] && log "   araç: $_satir"
        done
        # DUSEN "BITTI" KARARI BIR DURUS SEBEBIDIR, LOG SATIRI DEGIL.
        # Olculdu 12 Eyl 2026, PROJEF: F43 ve F44 icin inceleyici bagimsiz ssh
        # ile olcup "bitti" dedi; ikisi de bagimlisi F42 kapanmadigi icin dustu ve
        # .tur-faz-sonuc.islenemedi'ye yazildi. Dongu tek satir loglayip devam etti.
        # Sonuc: 4 turda 0 faz kapandi, sayac 0/2'de cakili kaldi, inceleyiciler
        # ~15,70 $ yaktı ve ayni fazlar tekrar tekrar dogrulandi. Bagimlilik kilidini
        # SONRAKI TUR COZEMEZ — cozumu insan kararidir. O yuzden burada duruyoruz.
        _ISL=".tur-faz-sonuc.islenemedi"
        _SEBEP=$( { head -1 "$_ISL" 2>/dev/null || true; } | sed 's/^# islenemedi: *//' )
        case "$KARAR_SATIRI" in
          *" bitti"*)
            log "⛔ DURUŞ: kapanması gereken faz kapanamadı — sebep: ${_SEBEP:-bilinmiyor}"
            log "   bu turun işi ölçüldü ve kabul edildi, ama defter tiki reddedildi."
            log "   sonraki tur bunu çözemez; her tur aynı duvara çarpar ve para yakar."
            log "   karar dosyası: $KOK/$_ISL"
            log "   çözüm insan kararıdır: engeli açıp kararı yeniden işle —"
            log "     divan dongu harita $PROJE isaretle <engelleyen faz> bitti --kanit '…'"
            log "     divan dongu harita $PROJE uygula $_ISL --tur Tur${NO}"
            command -v osascript >/dev/null && osascript -e \
              "display notification \"$PROJE: faz mührü reddedildi — döngü durdu\" with title \"tur · duruş\"" 2>/dev/null
            break ;;
          *)
            # 23 Eyl 2026 (ölçüldü, PROJEC Tur335–342): inceleyici karar satırını sözlük
            # DIŞI bir sözcükle yazdı ("F244 kaldi · …"). Ayrıştırıcı reddetti, bu dal onu
            # 'devam' sanıp sessizce devam etti: sekiz tur aynı faza harcandı, 1,28M token
            # gitti, 0 faz kapandı. Çözülemeyen karar bir 'devam' DEĞİLDİR — kararın ne
            # olduğu bilinmiyor demektir. Bilinmeyen kararla devam etmek para yakıyor.
            case "$_SEBEP" in
              *"çözülemedi"*|*"cozulemedi"*)
                log "⛔ DURUŞ: karar satırı çözülemedi — geçerli sözcükler yalnız 'bitti', 'devam', 'engelli'"
                log "   yazılan satır: $KARAR_SATIRI"
                log "   karar dosyası: $KOK/$_ISL"
                log "   sonraki tur bunu kendiliğinden düzeltmez; satır elle düzeltilip yeniden işlenmeli:"
                log "     divan dongu harita $PROJE uygula $_ISL --tur Tur${NO}"
                command -v osascript >/dev/null && osascript -e \
                  "display notification \"$PROJE: karar satırı çözülemedi — döngü durdu\" with title \"tur · duruş\"" 2>/dev/null
                break ;;
              *)
                log "   ('devam' kararı tik istemez; duruş gerekmiyor)" ;;
            esac ;;
        esac
      fi
    else
      log "yol haritası: bu tur için karar yazılmadı — tik atılmadı"
      rm -f .tur-faz-sonuc
    fi
    # MÜHÜR COMMIT'İ — kod commit'i inceleyiciden ONCE atiliyor, muhur ise SONRA
    # basiliyor. Yani muhur hicbir zaman onayladigi commit'in icinde olmuyor; ortada
    # kaliyor ve ancak biri elle toplu commit atinca tarihe giriyor. Olculdu 11 Eyl
    # 2026, PROJEA: bagimsiz denetim dal ucuna (b633973) inip F33-F40'i "GEÇTİ ama
    # MÜHÜRSÜZ" gordu — kapilar yesildi, defter o commit'te hala [ ] diyordu.
    # Artik muhur kendi commit'ini aliyor: tarih kendi icinde tutarli kaliyor.
    kopru_kaydet || break

    # 5.36.0 — GitHub kipi: faz bu turda mühürlendiyse PR'ı birleştir (ya da bekle ve dur)
    if [ "$GITHUB" = 1 ] && [ "$FAZ_ID" != "—" ] && grep -qE "^## \[x\] $FAZ_ID " "$YOLH" 2>/dev/null; then
      if _GB=$(bash "$GH" birlestir "$FAZ_ID" 2>&1); then
        log "GitHub kipi: $(printf '%s' "$_GB" | tail -1)"
      else
        log "⏸ GitHub kipi: $(printf '%s' "$_GB" | tail -1) — döngü duruyor"
        [ "$GITHUB" = 1 ] && bash "$GH" ozet "$NO" "$FAZ_ID" >/dev/null 2>&1
        break
      fi
    fi
    FAZ_SIMDI=$("$YH" --dosya "$YOLH" durum --sayi-bitti 2>/dev/null || echo "$FAZ_TABAN")
    FAZ_KAPANAN=$(( FAZ_SIMDI - FAZ_TABAN ))
    if [ "$FAZ_HEDEF" != 0 ]; then
      log "faz sayacı: $FAZ_KAPANAN/$FAZ_HEDEF kapandı (tur $t/$MAX_TUR)"
      if [ "$FAZ_KAPANAN" -ge "$FAZ_HEDEF" ]; then
        log "FAZ HEDEFİ doldu — temiz duruş (Tur${SON} promptu hazır)"; break; fi
    else
      log "faz sayacı: bu koşuda $FAZ_KAPANAN faz kapandı"
    fi
    if ! "$YH" --dosya "$YOLH" sonraki -n 1 --liste >/dev/null 2>&1; then
      log "yol haritasında uygun faz kalmadı — temiz duruş"; break; fi
  fi

  # 5.36.0 — tur özeti GitHub'a (Tur günlüğü + faz Issue'su)
  [ "$GITHUB" = 1 ] && bash "$GH" ozet "$NO" "$FAZ_ID" >/dev/null 2>&1

  # BÜTÇE KAPISI — inceleyiciden SONRA: sonraki tur promptu daima üretilmiş olur
  if [ "$TOKEN_TAVANI" != 0 ] && [ "$TOP_TOK" -ge "$TOKEN_TAVANI" ]; then
    log "TOKEN TAVANI doldu ($TOP_TOK/$TOKEN_TAVANI) — temiz duruş (Tur${SON} promptu hazır)"; break; fi
  if [ "$MALIYET_TAVANI" != 0 ] && [ "$(python3 -c "print(1 if $TOP_USD>=$MALIYET_TAVANI else 0)")" = 1 ]; then
    log "MALİYET TAVANI doldu (\$$TOP_USD/\$$MALIYET_TAVANI) — temiz duruş (Tur${SON} promptu hazır)"; break; fi
done

rm -f .tur-inceleyici.md .tur-ozet.md
if [ "${YOLH_VAR:-0}" = 1 ]; then
  log "yol haritası durumu:"
  "$YH" --dosya "$YOLH" durum 2>&1 | sed 's/^/    /' | tee -a "$GUNLUK" >&2
fi
log "bitti · $(( ($(date +%s)-BAS)/60 ))dk · dal=$DAL · toplam $TOP_TOK token / \$$TOP_USD"
log "incele: git log --oneline $DAL   ·   günlük: $GUNLUK"
kopru_kaydet || exit 6
command -v osascript >/dev/null && osascript -e "display notification \"Döngü bitti — $DAL\" with title \"tur-promptu\"" 2>/dev/null
