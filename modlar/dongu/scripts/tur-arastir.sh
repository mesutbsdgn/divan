#!/usr/bin/env bash
# tur-arastir — yol haritasını araştırmayla genişleten tek komut.
#
#   tur-arastir PROJEC --hedef 40
#   tur-arastir PROJEA --eksen akademik,guvenlik --kuru
#   tur-arastir --liste
#
# Dört aşama: kanıt (betik) → eksenler (paralel ajan, web) → süzgeç (ajan) → kapı (betik).
# Canlı yol haritası yalnız son aşamada, tüm denetimler geçerse değişir.
set -uo pipefail
_TUR_KAYNAK="${BASH_SOURCE[0]}"
while [ -L "$_TUR_KAYNAK" ]; do
  _TUR_BAG=$(readlink "$_TUR_KAYNAK") || exit 2
  case "$_TUR_BAG" in /*) _TUR_KAYNAK="$_TUR_BAG";;
    *) _TUR_KAYNAK="$(dirname "$_TUR_KAYNAK")/$_TUR_BAG";; esac
done
export TUR_BECERI_KOK="${TUR_BECERI_KOK:-$(cd "$(dirname "$_TUR_KAYNAK")/.." && pwd -P)}"
KOKDIZ="${TUR_SKILL:-$TUR_BECERI_KOK}"
. "$KOKDIZ/scripts/faz-kimlik.sh" || exit 2
. "$KOKDIZ/scripts/profil-yukle.sh" || exit 2
PROFILLER="${TUR_PROFILLER:-$KOKDIZ/profiller}"
RES="$KOKDIZ/resources"; SCR="$KOKDIZ/scripts"

listele(){ echo "Tanımlı profiller ($PROFILLER):"
  for f in "$PROFILLER"/*.env; do [ -e "$f" ] || continue
    case "$f" in *.yedek*|*.sablon) continue;; esac
    printf '  %-14s %s\n' "$(basename "${f%.env}")" "$(grep -m1 '^TUR_KOK=' "$f" | cut -d'"' -f2)"
  done; }
[ "${1:-}" = "--liste" ] && { listele; exit 0; }
[ $# -eq 0 ] && { echo "kullanım: tur-arastir <PROJE> [--aile F|G|UX-AI] [--hedef N] [--eksen a,b] [--aday N] [--sur DİZİN] [--kuru]" >&2; listele; exit 1; }

PROJE="$1"; shift
HEDEF=""; EKSENLER=""; ADAY=20; KURU=0; SUR=""; FAZ_AILE_ARG=""
# Adaptor disaridan degistirilebilir (Bolum C: saticidan bagimsizlik). Sinav bunu
# sahte bir adaptorle degistirip agsiz, ucretsiz kosar.
RUNNER="${TUR_ARASTIRMA_RUNNER:-$KOKDIZ/runners/claude-arastirmaci.sh}"
# Model secimi profil YUKLENDIKTEN SONRA cozulur (asagida). Olculdu 18 Eyl 2026: bu iki satir
# profilden once okunuyordu; profile TUR_PLANCI_MODEL=sonnet yazmak etkisizdi, planci opus kaldi.
ARZ_MODEL=""; PLAN_MODEL=""
while [ $# -gt 0 ]; do case "$1" in
  --aile) FAZ_AILE_ARG="${2:-}"; [ -n "$FAZ_AILE_ARG" ] || { echo "--aile değer ister" >&2; exit 1; }; shift 2;;
  --hedef) HEDEF="$2"; shift 2;;
  --eksen) EKSENLER="$2"; shift 2;;
  --aday) ADAY="$2"; shift 2;;
  --model) ARZ_MODEL="$2"; shift 2;;
  --planci-model) PLAN_MODEL="$2"; shift 2;;
  --sur) SUR="$2"; shift 2;;
  --kuru) KURU=1; shift;;
  *) echo "bilinmeyen seçenek: $1" >&2; exit 1;; esac; done

P="$PROFILLER/$PROJE.env"
[ -f "$P" ] || { echo "profil yok: $P" >&2; listele; exit 1; }
tur_profil_yukle "$P" || exit 2
# oncelik: bayrak > profil/ortam > varsayilan
ARZ_MODEL="${ARZ_MODEL:-${TUR_ARASTIRMA_MODEL:-sonnet}}"
PLAN_MODEL="${PLAN_MODEL:-${TUR_PLANCI_MODEL:-opus}}"
# Divan güvenlik kapısı (askeri içerik → yalnız Claude/GPT/Gemini; istemde sır → durur). rc 65/66/67.
export TUR_ARASTIRMA_MODEL="$ARZ_MODEL" TUR_PLANCI_MODEL="$PLAN_MODEL"
ark_kapi() {   # kullanım: ark_kapi [İSTEM_DOSYASI]
  local _a=(kapi --kok "${TUR_KOK:-$PWD}" --arastirma "$RUNNER"); [ -n "${1:-}" ] && _a+=(--metin "$1" --sir "$1")
  python3 -I "$TUR_BECERI_KOK/scripts/icerik-kapi.py" "${_a[@]}" || { echo "tur-arastir: GÜVENLİK KAPISI durdurdu — model çağrılmadı" >&2; exit 67; }
}
ark_kapi
TUR_ARASTIRMA_FAZ_AILE="${FAZ_AILE_ARG:-${TUR_ARASTIRMA_FAZ_AILE:-F}}"
if ! printf '%s' "$TUR_ARASTIRMA_FAZ_AILE" | grep -Eq '^[A-Z]{1,3}(-[A-Z]{1,3})?$'; then
  echo "geçersiz faz ailesi: $TUR_ARASTIRMA_FAZ_AILE (örnek: F, G, UX-AI)" >&2
  exit 1
fi
export TUR_ARASTIRMA_FAZ_AILE

# ── ARAŞTIRMA MOTORU BANNERI (19 Eyl 2026) ─────────────────────────────────
# Ölçüldü: bir orkestratör (Gemini/Antigravity/Claude Code/OpenClaw) düz
# `divan dongu arastir` koşunca araştırma SESSİZCE profil varsayılanı Sonnet ile koştu ve
# ~$35 Claude kotası harcadı — kullanıcı "$0/Gemini ile yaptım" sandı. Orkestratör
# ajan araştırma LLM'i DEĞİLDİR; hangi model koşuyorsa BURADA açıkça yazılır,
# Claude modeliyse kota uyarısı basılır. "Tüm uygulamalar doğru olanı görsün."
_ARZ_RUNNER_AD=$(basename "${RUNNER:-claude-arastirmaci.sh}" .sh)
{
  echo "──────────────────────────────────────────────────────────────"
  echo "ARAŞTIRMA MOTORU · adaptör: $_ARZ_RUNNER_AD"
  echo "  araştırmacı: $ARZ_MODEL   ·   plancı: $PLAN_MODEL"
  case " $ARZ_MODEL $PLAN_MODEL " in
    *" "sonnet*|*opus*|*haiku*|*claude*|*sonnet" "*)
      echo "  ⚠ CLAUDE MODELİ — bu koşu CLAUDE KOTASI harcar (ölçüldü: 40 faz ≈ \$35)."
      echo "    \$0 için: TUR_ARASTIRMA_RUNNER + TUR_ARASTIRMA_MODEL/TUR_PLANCI_MODEL ver."
      echo "    (ölçüldü: GLM bulut oturum kotası ağır araştırmayı kaldırmıyor;"
      echo "     Antigravity araştırmacı adaptörü YOK — orkestratör ≠ araştırma modeli.)" ;;
    *) echo "  (Claude-dışı model — Claude kotası harcamaz.)" ;;
  esac
  echo "──────────────────────────────────────────────────────────────"
} >&2
KOK="${TUR_KOK:?profilde TUR_KOK yok}"
HARITA="${TUR_YOL_HARITASI:-$KOK/YOL_HARITASI.md}"
[ -d "$KOK" ] || { echo "proje kökü yok: $KOK" >&2; exit 1; }
[ -f "$HARITA" ] || { echo "yol haritası yok: $HARITA" >&2; exit 1; }

# Eksen adlarini ONCE dogrula. Olculdu 12 Eyl 2026: yazim hatali tek bir eksen adiyla
# calistirilan komut butun kanit asamasini kosup ("hiçbir eksen üretmedi") duruyordu —
# dakikalar ve bir tam test toplamasi bosa gidiyordu. Kapi en basa alindi.
GECERLI=$(grep -oE '^### [a-z-]+' "$RES/arastirma_eksenleri.md" | awk '{print $2}')
if [ -n "$EKSENLER" ]; then
  for _e in $(echo "$EKSENLER" | tr ',' ' '); do
    echo "$GECERLI" | grep -qx "$_e" || {
      echo "eksen tanımsız: $_e" >&2
      echo "tanımlı eksenler: $(echo "$GECERLI" | tr '\n' ' ')" >&2
      exit 1; }
  done
fi

DAMGA=$(date '+%Y%m%d-%H%M')
# Calisma dizini DEPONUN DISINDA durur: icinde ajan loglari, ham eksen ciktilari ve
# yedekler var. Depoya koysak her kosu ya commit kirletirdi ya .gitignore degistirmeyi
# gerektirirdi; ikisi de bu aracin isi degil.
IS="${TUR_ARASTIRMA_DIZIN:-$HOME/.tur-arastirma}/$PROJE/$DAMGA"
# --sur: arastirma zaten yapilmis, yalniz suzgec ve kapi yeniden kosar. Eksen asamasi
# maliyetin cogudur; plancinin tokezlemesi yuzunden onu yeniden yakmak israftir.
if [ -n "$SUR" ]; then
  case "$SUR" in /*) IS="$SUR";; *) IS="${TUR_ARASTIRMA_DIZIN:-$HOME/.tur-arastirma}/$PROJE/$SUR";; esac
  [ -d "$IS" ] || { echo "sürdürülecek dizin yok: $IS" >&2; exit 1; }
fi
mkdir -p "$IS"
LOG="$IS/kosu.log"
log(){ printf '[%s] %s\n' "$(date '+%H:%M:%S')" "$*" | tee -a "$LOG"; }

# --- ES ZAMANLILIK KAPISI ---------------------------------------------------
# Defteri ayni anda iki yazici degistirirse biri otekinin isini ezer. Iki tehlike var:
#   (a) ayni proje icin ikinci bir tur-arastir
#   (b) o sirada kosan tur dongusu — dongu her turda defteri okur ve faz muhru atar
# Ikisi de sessizce bozar; bu yuzden kosu baslamadan once reddedilir.
KILIT="${TUR_ARASTIRMA_DIZIN:-$HOME/.tur-arastirma}/$PROJE/.kilit"
mkdir -p "$(dirname "$KILIT")"
if [ -f "$KILIT" ] && kill -0 "$(cat "$KILIT" 2>/dev/null)" 2>/dev/null; then
  echo "$PROJE için başka bir tur-arastir koşuyor (pid $(cat "$KILIT")). Önce onu bekle." >&2
  exit 1
fi
echo $$ > "$KILIT"
kilidi_birak(){ rm -f "$KILIT"; }
trap kilidi_birak EXIT INT TERM

# Kosan dongunun PROJESINI ad'dan anlayamayiz: tur-dongu.sh argüman almaz, projeyi
# ortamdan okur. Bu yuzden her surucu surecinin CALISMA DIZINI okunur ve bu projenin
# kokuyle karsilastirilir. (Olculdu 12 Eyl 2026: "pgrep -f tur-dongu.*$PROJE" deseni
# hicbir zaman eslesmiyordu — kapi kagit uzerinde vardi, gercekte hic kapanmiyordu.)
# lsof GERCEK (cozulmus) yolu verir, profil ise sembolik bagin adini tasiyabilir.
# macOS'ta /tmp -> /private/tmp ve /var -> /private/var oldugu icin duz dize
# karsilastirmasi sessizce tutmaz: kapi kagit uzerinde calisir, gercekte kacirir.
# Olculdu 12 Eyl 2026, arastir-sinavi: sahte dongu $P'de kosuyordu, lsof
# /private/var/... diyordu, kapi hic kapanmadi.
KOK_GERCEK=$(cd "$KOK" 2>/dev/null && pwd -P || echo "$KOK")
# macOS pgrep bazı çok baytlı/bozuk yerel ayarlarda ASCII deseninde bile
# "illegal byte sequence" verebiliyor. Süreç taraması kapının güvenlik dayanağıdır;
# pgrep sonucu boşsa ps listesinden aynı çalışma dizini doğrulamasına geri dön.
_DONGU_PIDS=$(LC_ALL=C pgrep -f "scripts/tur-dongu" 2>/dev/null || true)
if [ -z "$_DONGU_PIDS" ]; then
  _DONGU_PIDS=$(LC_ALL=C ps -axo pid=,command= 2>/dev/null \
    | LC_ALL=C awk '$0 ~ /scripts\/tur-dongu/ {print $1}')
fi
for _pid in $_DONGU_PIDS; do
  _cwd=$(lsof -a -p "$_pid" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p' | tail -1)
  case "${_cwd:-}" in
    "$KOK"|"$KOK"/*|"$KOK_GERCEK"|"$KOK_GERCEK"/*)
      echo "$PROJE için tur döngüsü koşuyor (pid $_pid, $_cwd)." >&2
      echo "  Defteri iki yazıcı birden değiştiremez. Önce durdur:  divan dongu dur $PROJE" >&2
      exit 1 ;;
  esac
done

FAZ_AILE="$TUR_ARASTIRMA_FAZ_AILE"
MEVCUT=$(grep -cE "^#{2,3} \[.\] ${FAZ_AILE}[0-9]+" "$HARITA")
# Tek kosuda cok faz istemek sentezi siglastirir: plancinin butun adaylari ayni
# baglamda tartmasi gerekir. Varsayilan tavan 40; 150 basliga ulasmak icin komutu
# birkac kez kos — her kosu bir onceki defteri kanit olarak okur, tekrar yazmaz.
if [ -z "$HEDEF" ]; then HEDEF=$(( 150 - MEVCUT )); [ "$HEDEF" -gt 40 ] && HEDEF=40; fi
[ "$HEDEF" -lt 1 ] && HEDEF=10

log "proje $PROJE · kök $KOK"
log "defter $HARITA · yeni kimlik ailesi $FAZ_AILE · canlı $MEVCUT faz · hedef +$HEDEF faz"
log "çalışma dizini $IS"

# ---------- AŞAMA 1: kanıt -------------------------------------------------
if [ -n "$SUR" ]; then
  log "aşama 1/4 — atlandı (--sur: var olan kanıt kullanılıyor)"
else
  log "aşama 1/4 — kanıt toplanıyor (yerel, ajansız)"
  TUR_KOK="$KOK" TUR_YOL_HARITASI="$HARITA" TUR_PROJE="$PROJE" \
    "$SCR/arastirma-kanit.sh" "$IS" 2>&1 | tee -a "$LOG"
fi
[ -s "$IS/kanit.md" ] || { log "KANIT ÜRETİLEMEDİ — durdu"; exit 3; }
SONRAKI=$(cat "$IS/.sonraki-kimlik")

# ---------- AŞAMA 2: eksenler ----------------------------------------------
TUM=$(grep -oE '^### [a-z-]+' "$RES/arastirma_eksenleri.md" | awk '{print $2}')
[ -n "$EKSENLER" ] && TUM=$(echo "$EKSENLER" | tr ',' '\n')
SAYI=$(echo "$TUM" | grep -c .)
# ÖLÇÜLDÜ 21 Eyl 2026 (PROJEC · ollama/glm-5.3-flash:cloud): 8 eksen aynı anda tek
# OpenClaw gateway'inden geçince 6'sı 1830000 ms'de zaman aşımına düştü, yalnız 2'si
# üretti (guvenlik 15 · sahadan 5 aday). Yavaş/ucuz modellerde eksen sayısını `--eksen`
# ile 3-4'e indir ya da turu bölerek koş; gateway eş zamanlı tur sayısıyla tıkanıyor.
log "aşama 2/4 — $SAYI eksen paralel koşacak · model $ARZ_MODEL · eksen başına $ADAY aday"

# md5 macOS, md5sum Linux — ikisi de yoksa denetim atlanir, kosu durmaz.
ozet_al(){ md5 -q "$1" 2>/dev/null || md5sum "$1" 2>/dev/null | cut -d" " -f1; }
HARITA_MD5_BAS=$(ozet_al "$HARITA")

# Projeye ozgu arastirma notu (varsa) iki sablona da ayni metinle girer. NICIN: genel
# sablon projeden habersizdir; olculdu 17 Eyl 2026, PROJEF: plancı K-kararlarını ve
# bagsiz modul listesini gormedigi icin 76 kutuphane fazi yazdi. Not yoksa yer tutucu silinir.
NOT_DOSYA="$PROFILLER/$PROJE.arastirma-not.md"
PROJE_NOTU=""
[ -f "$NOT_DOSYA" ] && PROJE_NOTU="$(printf '\n## Proje notu — %s (bağlayıcı)\n\n' "$PROJE"; cat "$NOT_DOSYA")"
export PROJE_NOTU
not_isle(){  # $1=dosya — %%PROJE_NOTU%% yer tutucusunu doldurur
  python3 - "$1" <<'PYNOT'
import os, pathlib, sys
p = pathlib.Path(sys.argv[1])
p.write_text(p.read_text(encoding="utf-8").replace("%%PROJE_NOTU%%", os.environ.get("PROJE_NOTU", "")),
             encoding="utf-8")
PYNOT
}

eksen_prompt(){  # $1=slug — şablonu doldurur, stdout'a yazar
  SLUG="$1" CIKTI="$IS/eksen-$1.md" KANIT="$IS/kanit.md" ADET="$ADAY" \
  EKSENDOSYA="$RES/arastirma_eksenleri.md" SABLON="$RES/arastirma_eksen_promptu.md" \
  python3 - <<'PYEKSEN'
import os, re, sys, pathlib
slug = os.environ["SLUG"]
ham = pathlib.Path(os.environ["EKSENDOSYA"]).read_text(encoding="utf-8")
m = re.search(rf"^### {re.escape(slug)} · (.*?)$\n(.*?)(?=^### |\Z)", ham, re.M | re.S)
if not m:
    sys.exit(4)
t = pathlib.Path(os.environ["SABLON"]).read_text(encoding="utf-8")
for k, v in (("%%CIKTI%%", os.environ["CIKTI"]), ("%%KANIT%%", os.environ["KANIT"]),
             ("%%EKSEN_SLUG%%", slug), ("%%ADET%%", os.environ["ADET"]),
             ("%%EKSEN_BASLIK%%", m.group(1).strip()), ("%%EKSEN_BRIFING%%", m.group(2).strip())):
    t = t.replace(k, v)
sys.stdout.write(t)
PYEKSEN
}

for slug in $TUM; do
  grep -q "^### $slug · " "$RES/arastirma_eksenleri.md" || { log "eksen tanımsız, atlandı: $slug"; continue; }
  eksen_prompt "$slug" > "$IS/prompt-$slug.md"
  not_isle "$IS/prompt-$slug.md"
done

if [ "$KURU" = 1 ]; then
  log "KURU KOŞU — ajan çağrılmadı. Üretilenler:"
  ls -la "$IS" | sed 's/^/    /' | tee -a "$LOG"
  log "gerçek koşu için --kuru olmadan tekrar çalıştır."
  exit 0
fi

if [ -n "$SUR" ]; then
  log "aşama 2/4 — atlandı (--sur: var olan eksen çıktıları kullanılıyor)"
  CANLI=0
  for slug in $TUM; do
    [ -s "$IS/eksen-$slug.md" ] && { CANLI=$((CANLI+1))
      log "  ✓ $slug · $(grep -cE '^-[[:space:]]*baslik:' "$IS/eksen-$slug.md") aday"; }
  done
  [ "$CANLI" -eq 0 ] && { log "sürdürülen dizinde eksen çıktısı yok — durdu"; exit 3; }
else
PIDLER=""
for slug in $TUM; do
  [ -f "$IS/prompt-$slug.md" ] || continue
  ark_kapi "$IS/prompt-$slug.md"
  ( cd "$KOK" && TUR_ARASTIRMA_IS="$IS" TUR_ARASTIRMA_ROL=arastirmaci TUR_ARASTIRMA_MODEL="$ARZ_MODEL" \
      "$RUNNER" "$IS/prompt-$slug.md" "$IS/ozet-$slug.md" \
      >>"$IS/log-$slug.txt" 2>&1; echo "$?" > "$IS/.rc-$slug" ) &
  PIDLER="$PIDLER $!"
  log "  başlatıldı: $slug"
done
wait $PIDLER

CANLI=0
for slug in $TUM; do
  rc=$(cat "$IS/.rc-$slug" 2>/dev/null || echo 99)
  if [ -s "$IS/eksen-$slug.md" ]; then
    n=$(grep -cE '^-\s*baslik:' "$IS/eksen-$slug.md")
    log "  ✓ $slug · rc=$rc · $n aday"
    CANLI=$((CANLI+1))
  else
    log "  ✗ $slug · rc=$rc · çıktı yok (log: $IS/log-$slug.txt)"
  fi
done
[ "$CANLI" -eq 0 ] && { log "HİÇBİR EKSEN ÜRETMEDİ — durdu, defter değişmedi"; exit 3; }

if [ -n "$HARITA_MD5_BAS" ] && [ "$(ozet_al "$HARITA")" != "$HARITA_MD5_BAS" ]; then
  log "UYARI: araştırma sırasında defter değişti — bir ajan yazmaması gereken yere yazdı."
  log "  bu koşu reddedildi, defteri elle incele: git diff -- $HARITA"
  exit 3
fi
fi   # --sur bloğunun kapanışı

# ---------- AŞAMA 3: süzgeç ve yazım ---------------------------------------
log "aşama 3/4 — süzgeç ve yazım · model $PLAN_MODEL · kimlikler ${SONRAKI}'dan başlar"
sed -e "s|%%CIKTI%%|$IS/yeni-fazlar.md|g" -e "s|%%KANIT%%|$IS/kanit.md|g" \
    -e "s|%%EKSEN_DIZIN%%|$IS|g" -e "s|%%HARITA%%|$HARITA|g" \
    -e "s|%%HEDEF%%|$HEDEF|g" -e "s|%%SONRAKI%%|$SONRAKI|g" \
    -e "s|%%TARIH%%|$(date '+%Y-%m-%d')|g" \
    "$RES/arastirma_yazim_promptu.md" > "$IS/prompt-planci.md"
not_isle "$IS/prompt-planci.md"
[ -n "$PROJE_NOTU" ] && log "  proje notu eklendi: $(basename "$NOT_DOSYA")"

ark_kapi "$IS/prompt-planci.md"
( cd "$KOK" && TUR_ARASTIRMA_IS="$IS" TUR_ARASTIRMA_ROL=planci TUR_ARASTIRMA_MODEL="$PLAN_MODEL" \
    "$RUNNER" "$IS/prompt-planci.md" "$IS/ozet-planci.md" ) \
    >>"$IS/log-planci.txt" 2>&1
rc=$?
log "  plancı rc=$rc"
# Ajan bazen dosyayi yazmayi atlayip butun blogu sohbet metnine dokuyor. O metin
# elimizde duruyor; faz basligi tasiyorsa isi cope atmak yerine oradan kurtariyoruz.
# Kapi zaten her seyi yeniden denetleyecek — kurtarma guveni dusurmez.
if [ ! -s "$IS/yeni-fazlar.md" ] && grep -qE "^#{2,3} \[ \] ${FAZ_AILE}[0-9]+" "$IS/ozet-planci.md" 2>/dev/null; then
  log "  plancı dosyayı yazmamış — sohbet özetinden kurtarıldı"
  cp "$IS/ozet-planci.md" "$IS/yeni-fazlar.md"
fi
[ -s "$IS/yeni-fazlar.md" ] || { log "PLANCI FAZ ÜRETMEDİ — defter değişmedi (log: $IS/log-planci.txt)"; exit 3; }

# ---------- AŞAMA 4: kapı ---------------------------------------------------
log "aşama 4/4 — birleştirme kapısı"
"$SCR/arastirma-birlestir.py" --harita "$HARITA" --yeni "$IS/yeni-fazlar.md" --kok "$KOK" \
  --yedek "$IS/YOL_HARITASI.yedek.md" --sonraki "$SONRAKI" --hedef "$HEDEF" \
  --rapor "$IS/birlestirme.md" 2>&1 | tee -a "$LOG"
kapi=${PIPESTATUS[0]}

# ---------- rapor -----------------------------------------------------------
{
echo "# $PROJE — araştırma genişletme raporu"
echo "<!-- tur-arastir v1 · $(date '+%Y-%m-%d %H:%M') -->"
echo
echo "| | |"; echo "|---|---|"
echo "| defter | \`$HARITA\` |"
echo "| önce | $MEVCUT faz |"
echo "| sonra | $(grep -cE "^#{2,3} \[.\] ${FAZ_AILE}[0-9]+" "$HARITA") faz |"
echo "| eksen | $CANLI/$SAYI üretti |"
echo "| kapı | $([ "$kapi" -le 1 ] && echo "geçti" || echo "REDDETTİ") |"
echo "| yedek | \`$IS/YOL_HARITASI.yedek.md\` |"
echo
echo "## Maliyet"
echo "| aşama | sayaç | \$ |"; echo "|---|---:|---:|"
tot=0
for f in "$IS"/ozet-*.kullanim; do [ -e "$f" ] || continue
  ad=$(basename "$f" .md.kullanim); ad=${ad#ozet-}
  read -r s c < "$f"; printf '| %s | %s | %s |\n' "$ad" "$s" "$c"
  tot=$(python3 -c "print(f'{$tot + $c:.4f}')")
done
echo "| **toplam** | | **$tot** |"
echo
echo "## Eksen çıktıları"
for slug in $TUM; do
  [ -s "$IS/eksen-$slug.md" ] || { echo "- $slug: üretmedi"; continue; }
  echo "- $slug: $(grep -cE '^-\s*baslik:' "$IS/eksen-$slug.md") aday · \`$IS/eksen-$slug.md\`"
done
echo
echo "## Plancı özeti"
echo '```'; cat "$IS/ozet-planci.md" 2>/dev/null | head -40; echo '```'
echo
echo "## Birleştirme"
echo '```'; cat "$IS/birlestirme.md" 2>/dev/null; echo '```'
} > "$IS/RAPOR.md"

log "rapor: $IS/RAPOR.md"
# CIKIS KODU SOZLESMESI: 0 = defter degisti · 3 = degismedi.
# Kapinin "uyari var" kodunu (1) disari tasimayiz: uyari, kosunun basarisi degildir.
# Olculdu 12 Eyl 2026: kaynak ornekleme denetimi agli ortamda uyari uretiyor, agsizda
# uretmiyordu; ayni sinav bir kosuda gecip otekinde kaliyordu. Uyarilar RAPOR.md'de.
if [ "$kapi" -le 1 ]; then
  log "TAMAM — $PROJE defteri $(grep -cE "^#{2,3} \[.\] ${FAZ_AILE}[0-9]+" "$HARITA") faza çıktı"
  [ "$kapi" = 1 ] && log "  (uyarı var — ayrıntı: $IS/RAPOR.md)"
  exit 0
fi
log "KAPI REDDETTİ — defter değişmedi, aday dosya duruyor"
exit 3
