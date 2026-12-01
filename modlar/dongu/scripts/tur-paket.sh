#!/usr/bin/env bash
# tur-paket.sh — TEK KOMUT = TEK PAKET. Sıradaki N fazı (profilde TUR_PAKET_BOYUT, varsayılan 10)
# gözetimsiz koşturur; bitince AJAN KULLANMADAN kontrol eder, sonucu dosyaya yazar ve bildirir.
# 18 Eyl 2026 — kullanıcı talebi: "tek komut bir paket, on faz, sonra kontrol; sürekli prompt yazmayayım".
#
#   divan dongu paket PROJE              sıradaki paketi ARKA PLANDA başlat (terminal kapatılabilir)
#   divan dongu paket PROJE --goster     pakete girecek fazlar; hiçbir şey başlatmaz
#   divan dongu paket PROJE --durum      koşuyor mu · kaç faz kapandı · son satırlar · son kontrol
#   divan dongu paket PROJE --kontrol    son paketin kontrolünü ŞİMDİ yeniden koş (ajan yok, ücretsiz)
#   divan dongu paket PROJE --boyut 5    bu seferlik paket boyutu
#   durdurmak için:  divan dongu dur PROJE   (döngü temiz durur, paket yine kontrol yazar)
#
# Koşu = `divan dongu nobetci PROJE --faz N`: döngüyü hedefe kadar ayakta tutar, süre/tavan duruşunda
# yeniden başlatır; DUR · kota · kimlik · kırık işaretçi · kalıcı adaptör hatasında ÇEKİLİR
# (bunlar insan kararıdır). Mac uyumasın diye `caffeinate -is` altında, `nohup` ile koşar.
# Kontrol: profildeki TUR_PAKET_KONTROL satırları (her satır bir komut, TUR_KOK'ta) + divan dongu tani +
# defter biçimi + ağaç temizliği + kapanan/engellenen fazlar + satır sayımı + maliyet.
# Sonuç: <durum klasörü>/dongu/paket/<PROJE>/<damga>/KONTROL.md · en sonuncusu <durum klasörü>/dongu/paket/<PROJE>/SON (divan yollar)
set -uo pipefail
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$SKILL/scripts/faz-kimlik.sh" || exit 2
. "$SKILL/scripts/profil-yukle.sh" || exit 2
BEN="$SKILL/scripts/tur-paket.sh"
TUR="$SKILL/bin/tur"
YH="$SKILL/scripts/yol-haritasi.py"

PROJE=""; KIP="baslat"; BOYUT=""; DIZIN=""
while [ $# -gt 0 ]; do case "$1" in
  --goster|--göster) KIP=goster; shift;;
  --durum) KIP=durum; shift;;
  --kontrol) KIP=kontrol; shift;;
  --boyut) BOYUT="${2:-}"; shift 2;;
  --dizin) DIZIN="${2:-}"; shift 2;;
  __kos) KIP=kos; shift;;
  -h|--help) sed -n '2,19p' "$BEN"; exit 0;;
  -*) echo "bilinmeyen bayrak: $1" >&2; exit 1;;
  *) PROJE="$1"; shift;;
esac; done
[ -n "$PROJE" ] || { echo "kullanım: divan dongu paket PROJE [--goster|--durum|--kontrol] [--boyut N]" >&2; exit 1; }
PROFIL="$SKILL/profiller/$PROJE.env"
[ -f "$PROFIL" ] || { echo "profil yok: $PROFIL" >&2; exit 1; }
tur_profil_yukle "$PROFIL" || exit 2
KOK="${TUR_KOK/#\$HOME/$HOME}"
[ -d "$KOK" ] || { echo "proje kökü yok: $KOK" >&2; exit 1; }
YOLH="${TUR_YOL_HARITASI:-$KOK/YOL_HARITASI.md}"; YOLH="${YOLH/#\$HOME/$HOME}"
[ -f "$YOLH" ] || { echo "yol haritası yok: $YOLH" >&2; exit 1; }
BOYUT="${BOYUT:-${TUR_PAKET_BOYUT:-10}}"
case "$BOYUT" in ''|*[!0-9]*|0) echo "--boyut pozitif tamsayı olmalı" >&2; exit 1;; esac
ARSIV="${TUR_PAKET_ARSIV:-${DIVAN_DURUM:-$HOME/.local/state/divan}/dongu/paket}/$PROJE"
# Sınav, gerçek döngüyü yakmadan akışı denemek için nöbetçiyi sahte bir komutla değiştirir.
NOBETCI="${TUR_PAKET_NOBETCI:-$TUR nobetci}"
GUNLUK="$KOK/reports/DONGU_GUNLUGU.md"

bitti_listesi(){ grep -oE "^##+#? \[x\] ${FAZ_KIMLIK_ERE}" "$YOLH" | awk '{print $3}' | sort; }
bekleyenler(){ grep -E "^##+#? \[( |~)\] ${FAZ_KIMLIK_ERE}" "$YOLH" | sed -E "s/^##+#? \[.\] (${FAZ_KIMLIK_ERE}) · (.{0,80}).*$/\1  \3/"; }
isaretliler(){ grep -E "^##+#? \[$1\] ${FAZ_KIMLIK_ERE}" "$YOLH" | sed -E "s/^##+#? \[.\] (${FAZ_KIMLIK_ERE}) · (.{0,80}).*$/\1  \3/"; }
kosan_paket(){ pgrep -f "tur-paket.sh $PROJE __kos" 2>/dev/null | grep -vx "$$" | head -1; }
kosan_dongu(){
  local pid
  pid=$(pgrep -f "tur-nobetci.sh $PROJE( |$)" 2>/dev/null | head -1)
  [ -n "$pid" ] && { echo "$pid"; return 0; }
  for pid in $(pgrep -f 'scripts/tur-dongu|bin/tur-baslat' 2>/dev/null); do
    [ "$(lsof -a -d cwd -p "$pid" -Fn 2>/dev/null | sed -n 's/^n//p' | head -1)" = "$KOK" ] && { echo "$pid"; return 0; }
  done; return 1; }
bildir(){ [ -n "${TUR_PAKET_SESSIZ:-}" ] && return 0
  command -v osascript >/dev/null 2>&1 && osascript -e "display notification \"$2\" with title \"divan dongu paket · $PROJE\" subtitle \"$1\"" >/dev/null 2>&1 || true; }
son_dizin(){ ls -1d "$ARSIV"/2* 2>/dev/null | sort | tail -1; }

# ── kontrol: ajan yok, yalnız ölçüm. $1 = paket dizini. Çıkış 0 = YEŞİL.
kontrol(){
  local dir="$1" md="$1/KONTROL.md" kirmizi="" once="" bas="" nrc="" boy="" g0=0 i=0 satir rc son
  [ -f "$dir/head_once" ] && once=$(cat "$dir/head_once")
  [ -f "$dir/baslangic" ] && bas=$(cat "$dir/baslangic")
  [ -f "$dir/nobetci_rc" ] && nrc=$(cat "$dir/nobetci_rc")
  [ -f "$dir/gunluk_satir" ] && g0=$(cat "$dir/gunluk_satir")
  boy=$(cat "$dir/boyut" 2>/dev/null || echo "$BOYUT")
  cd "$KOK" || return 1
  local yeni; yeni=$( [ -f "$dir/bitti_once" ] && comm -13 "$dir/bitti_once" <(bitti_listesi) || true )
  local kapanan; kapanan=$(printf '%s\n' "$yeni" | sed '/^$/d' | wc -l | tr -d ' ')
  {
    echo "# $PROJE — paket kontrolü · $(date '+%Y-%m-%d %H:%M')"
    echo
    echo "## Koşu"
    [ -n "$bas" ] && echo "- süre: $(( ($(date +%s) - bas) / 60 )) dk · paket boyutu $boy"
    if [ -n "$nrc" ]; then
      case "$nrc" in
        0) echo "- nöbetçi: hedef tamam (rc 0)";;
        3) echo "- nöbetçi: sağlık denetimi hatası, yeniden başlatmadı (rc 3)"; kirmizi="$kirmizi nöbetçi-rc3";;
        4) echo "- nöbetçi: kurtarılamaz duruş — DUR/kota/kırık işaretçi/boş rapor/kalıcı adaptör hatası (rc 4)"; kirmizi="$kirmizi nöbetçi-rc4";;
        5) echo "- nöbetçi: yeniden deneme tavanı doldu (rc 5)"; kirmizi="$kirmizi nöbetçi-rc5";;
        *) echo "- nöbetçi: rc $nrc"; kirmizi="$kirmizi nöbetçi-rc$nrc";;
      esac
      son=$(ls -1t "$KOK"/reports/nobetci-*.log 2>/dev/null | head -1)
      [ -n "$son" ] && grep -aE "EL GEREKİYOR|HEDEF TAMAM|çekiliyorum" "$son" | tail -2 | sed 's/^/  /'
    fi
    if [ -f "$GUNLUK" ] && [ "$g0" -gt 0 ]; then
      tail -n +"$((g0 + 1))" "$GUNLUK" | grep -aE '^\[[0-9:]+\] bitti · [0-9]+dk' \
      | sed -E 's/.*bitti · ([0-9]+)dk.*toplam ([0-9]+) token \/ \$([0-9.]+).*/\1 \2 \3/' \
      | awk 'NF==3{d+=$1;t+=$2;c+=$3;n++} END{if(n) printf "- döngü: %d koşu · %d dk · %d token · inceleyici+uygulayıcı $%.2f (token planı $0 sayılır)\n",n,d,t,c}'
      tail -n +"$((g0 + 1))" "$GUNLUK" | grep -aE 'KAPI|ihlal|KOTA|hata verdi' | tail -3 | sed 's/^/  ⚠ /'
    fi
    echo
    echo "## Fazlar"
    echo "- bu pakette kapanan: **$kapanan / $boy**"
    # Nöbetçi DUR dosyasında da rc 0 ile çekilir; hedefin altında kalan paket YEŞİL sayılmaz.
    [ -n "$nrc" ] && [ "$kapanan" -lt "$boy" ] && kirmizi="$kirmizi eksik-faz($kapanan/$boy)"
    if [ "$kapanan" -gt 0 ]; then
      "$TUR" yol "$PROJE" 2>/dev/null | grep -E "^\s+\[x\] ${FAZ_KIMLIK_ERE}" | while IFS= read -r satir; do
        printf '%s\n' "$yeni" | grep -qx "$(printf '%s' "$satir" | awk '{print $2}')" && printf '  %s\n' "$(printf '%s' "$satir" | sed -E 's/^ +//' | cut -c1-150)"
      done
    fi
    local blocked_now blocked_before newly_blocked
    blocked_now=$(isaretliler '!' | awk '{print $1}' | sort -u)
    blocked_before=$(cat "$dir/engelli_once" 2>/dev/null | sort -u)
    newly_blocked=$(comm -13 <(printf '%s\n' "$blocked_before" | sed '/^$/d') <(printf '%s\n' "$blocked_now" | sed '/^$/d'))
    if [ -n "$blocked_now" ]; then
      echo "- ENGELLİ fazlar (mevcut paket öncesi durumu ayrıca ölçüldü):"
      isaretliler '!' | sed 's/^/  /'
    fi
    [ -n "$newly_blocked" ] && { echo "- bu pakette yeni engel oluştu: $newly_blocked"; kirmizi="$kirmizi yeni-engel"; }
    [ -n "$(isaretliler '~')" ] && { echo "- yarım kalan:"; isaretliler '~' | sed 's/^/  /'; }
    echo "- defterde bekleyen: $(bekleyenler | wc -l | tr -d ' ') faz · sıradaki paket: $(bekleyenler | head -n "$BOYUT" | awk '{print $1}' | tr '\n' ' ')"
    echo
    echo "## Ölçümler (ajan yok)"
    if "$TUR" tani "$PROJE" >"$dir/tani.log" 2>&1; then echo "- ✓ divan dongu tani: hata yok ($(grep -c '^  ⚠' "$dir/tani.log" | tr -d ' ') uyarı)"
    else echo "- ✗ divan dongu tani: HATA"; sed -n '/^HATA (/,/^UYARI/p' "$dir/tani.log" | head -12 | sed 's/^/    /'; kirmizi="$kirmizi tani"; fi
    if python3 "$YH" --dosya "$YOLH" dogrula >"$dir/defter.log" 2>&1; then echo "- ✓ defter biçimi geçerli"
    else echo "- ✗ defter biçimi bozuk: $(tail -1 "$dir/defter.log")"; kirmizi="$kirmizi defter"; fi
    # Döngünün KENDİ işletim günlükleri (DONGU_GUNLUGU.md, nöbetçi logu, .tur köprü
    # dosyaları) son faz commit'inden SONRA yazılır → paket sonunda her zaman "kirli"
    # görünür ama bu iş değil, döngünün nefesi. Bunlar 'agac' hükmünü tetiklemez;
    # yine de görünür kalsınlar diye listelenir. Gerçek (ürün/test/defter) kirlilik kırmızıdır.
    dongu_gunlugu='(^| )(reports/DONGU_GUNLUGU\.md|reports/nobetci-[0-9].*\.log|reports/DONGU_[0-9].*\.log|\.tur-[A-Za-z-]*)$'
    gercek_kirli=$(git status --porcelain 2>/dev/null | grep -vE "$dongu_gunlugu")
    dongu_kirli=$(git status --porcelain 2>/dev/null | grep -E "$dongu_gunlugu")
    if [ -z "$gercek_kirli" ]; then
      echo "- ✓ çalışma ağacı temiz${dongu_kirli:+ (döngü günlükleri hariç: $(printf '%s' "$dongu_kirli" | wc -l | tr -d ' ') dosya, iş değil)}"
    else echo "- ✗ çalışma ağacında commit'lenmemiş İŞ dosyası var:"; printf '%s\n' "$gercek_kirli" | head -8 | sed 's/^/    /'; kirmizi="$kirmizi agac"; fi
    while IFS= read -r satir; do
      [ -z "$satir" ] && continue
      i=$((i + 1))
      # TUR_PAKET_ONCE: paketin başlangıç commit'i — ölçüm komutu aralığı pakete daraltabilsin
      # (19 Eyl 2026: sabit HEAD~60, önceki paketin silme beyanını her pakette kırmızı gösterdi).
      TUR_PAKET_ONCE="$once" bash -c "$satir" >"$dir/olcum_$i.log" 2>&1 </dev/null; rc=$?
      son=$(grep -av '^\s*$' "$dir/olcum_$i.log" | tail -1 | cut -c1-140)
      if [ "$rc" = 0 ]; then echo "- ✓ \`$(printf '%s' "$satir" | cut -c1-70)\` → ${son:-tamam}"
      else echo "- ✗ \`$(printf '%s' "$satir" | cut -c1-70)\` → rc $rc · ${son:-çıktı yok} (günlük: $dir/olcum_$i.log)"; kirmizi="$kirmizi olcum$i"; fi
    done <<<"${TUR_PAKET_KONTROL:-}"
    if [ -n "$once" ] && git cat-file -e "$once" 2>/dev/null; then
      echo
      echo "## Değişiklik ($(git rev-list --count "$once"..HEAD) commit · ${once:0:7}..$(git rev-parse --short HEAD))"
      git diff --numstat "$once"..HEAD | awk -F'\t' '
        $1=="-"{next}
        { k="diğer"
          if ($3 ~ /^tests\//) k="test"
          else if ($3 ~ /^(reports|prompts|docs)\// || $3 ~ /\.md$/) k="belge"
          else if ($3 ~ /^(core|static|scripts|tools|data)\// || $3 ~ /\.(py|js|sh)$/ || $3 ~ /^(Dockerfile|docker-compose\.yml)$/) k="ürün"
          a[k]+=$1; s[k]+=$2 }
        END { split("ürün test belge diğer", o, " ")
              for (j=1;j<=4;j++) if ((o[j] in a)) printf "- %s: +%d / −%d\n", o[j], a[o[j]], s[o[j]] }'
      satir=$(git diff --shortstat "$once"..HEAD -- static/ | sed 's/^ //')
      [ -n "$satir" ] && echo "- arayüz (static/, kilitli — yalnız ileri yönde): $satir"
    fi
    echo
    echo "## Hüküm"
    if [ -z "$kirmizi" ] && { [ -z "$nrc" ] || [ "$nrc" = 0 ]; }; then
      echo "**YEŞİL** — sıradaki paket için: \`divan dongu paket $PROJE\`"
    else
      echo "**EL GEREKİYOR** —$kirmizi"
      echo "Ayrıntı: $dir/ altındaki günlükler · döngü günlüğü: $GUNLUK"
    fi
    [ "$(bekleyenler | wc -l | tr -d ' ')" -lt "$BOYUT" ] && \
      echo "Not: defterde $BOYUT'dan az faz kaldı. Yeni faz için \`divan dongu arastir $PROJE --hedef 40\` (Sonnet; Claude kotası harcar)."
  } >"$md"
  [ -z "$kirmizi" ] && { [ -z "$nrc" ] || [ "$nrc" = 0 ]; }
}

case "$KIP" in
goster)
  n=$(bekleyenler | wc -l | tr -d ' ')
  echo "$PROJE · defterde $n bekleyen faz · paket boyutu $BOYUT"
  echo "sıradaki paket (defter sırası; bağımlılık sırayı değiştirebilir):"
  bekleyenler | head -n "$BOYUT" | sed 's/^/  /'
  echo "roller: $(python3 "$SKILL/scripts/tur-ikili.py" --satir "$PROJE" 2>/dev/null || echo '?')"   # 5.35.0: her adaptörün kendi model değişkeni
  ;;
durum)
  p=$(kosan_paket); d=$(son_dizin)
  if [ -n "$p" ] && [ -n "$d" ]; then
    taban=$(wc -l <"$d/bitti_once" | tr -d ' '); simdi=$(bitti_listesi | wc -l | tr -d ' ')
    echo "KOŞUYOR · pid $p · $(( ($(date +%s) - $(cat "$d/baslangic")) / 60 )) dk · kapanan faz $((simdi - taban))/$(cat "$d/boyut")"
    echo "son döngü satırları:"
    grep -aE '^\[[0-9:]+\]' "$GUNLUK" 2>/dev/null | tail -6 | cut -c1-160 | sed 's/^/  /'
    echo "paket günlüğü: $d/kosu.log"
  else
    echo "koşan paket yok."
    p=$(kosan_dongu) && echo "(ama bu projede elle başlatılmış bir döngü koşuyor: pid $p)"
    if [ -f "$ARSIV/SON/KONTROL.md" ]; then
      echo "son kontrol: $ARSIV/SON/KONTROL.md"
      grep -A1 '^## Hüküm' "$ARSIV/SON/KONTROL.md" | tail -1 | sed 's/^/  /'
    fi
    echo "sıradaki paket: $(bekleyenler | head -n "$BOYUT" | awk '{print $1}' | tr '\n' ' ')"
  fi
  ;;
kontrol)
  p=$(kosan_paket); [ -n "$p" ] && { echo "paket koşuyor (pid $p) — kontrol bitince kendiliğinden koşar." >&2; exit 1; }
  p=$(kosan_dongu) && { echo "bu projede döngü koşuyor (pid $p) — testler çakışır, sonra dene." >&2; exit 1; }
  d=$(son_dizin)
  if [ -z "$d" ]; then d="$ARSIV/$(date +%Y%m%d-%H%M)-kontrol"; mkdir -p "$d"; fi
  echo "kontrol koşuyor (tam test paketi birkaç dakika sürer) → $d/KONTROL.md"
  kontrol "$d"; rc=$?
  ln -sfn "$d" "$ARSIV/SON"
  cat "$d/KONTROL.md"; exit $rc
  ;;
kos)
  [ -n "$DIZIN" ] && [ -d "$DIZIN" ] || { echo "__kos: --dizin gerekli" >&2; exit 1; }
  cd "$KOK" || exit 1
  printf '%s\n' "$BOYUT" >"$DIZIN/boyut"
  isaretliler '!' | awk '{print $1}' | sort -u >"$DIZIN/engelli_once"
  date +%s >"$DIZIN/baslangic"
  git rev-parse HEAD >"$DIZIN/head_once"
  bitti_listesi >"$DIZIN/bitti_once"
  { wc -l <"$GUNLUK" 2>/dev/null || echo 0; } | tr -d ' ' >"$DIZIN/gunluk_satir"
  echo "[$(date +%H:%M:%S)] paket başladı · $BOYUT faz · $(bekleyenler | head -n "$BOYUT" | awk '{print $1}' | tr '\n' ' ')"
  $NOBETCI "$PROJE" --faz "$BOYUT"; rc=$?
  echo "$rc" >"$DIZIN/nobetci_rc"
  echo "[$(date +%H:%M:%S)] nöbetçi bitti (rc $rc) — kontrol koşuyor"
  kontrol "$DIZIN"; krc=$?
  ln -sfn "$DIZIN" "$ARSIV/SON"
  kap=$(grep -oE 'kapanan: \*\*[0-9]+ / [0-9]+' "$DIZIN/KONTROL.md" | grep -oE '[0-9]+ / [0-9]+' | tr -d ' ')
  if [ "$krc" = 0 ]; then bildir "YEŞİL · $kap faz" "Kontrol temiz. Rapor: $ARSIV/SON/KONTROL.md"
  else bildir "EL GEREKİYOR · $kap faz" "$(grep -A1 '^## Hüküm' "$DIZIN/KONTROL.md" | tail -1 | tr -d '*"' | cut -c1-120)"; fi
  echo "[$(date +%H:%M:%S)] kontrol bitti (rc $krc) → $DIZIN/KONTROL.md"
  exit "$krc"
  ;;
baslat)
  p=$(kosan_paket); [ -n "$p" ] && { echo "paket zaten koşuyor (pid $p). Durum: divan dongu paket $PROJE --durum"; exit 0; }
  p=$(kosan_dongu) && { echo "bu projede bir döngü zaten koşuyor (pid $p). Bitince tekrar dene ya da: divan dongu dur $PROJE" >&2; exit 1; }
  [ -f "$KOK/.tur-DUR" ] && { echo "DUR dosyası var: $KOK/.tur-DUR — bilerek konduysa kaldırıp tekrar dene." >&2; exit 1; }
  [ -f "$KOK/.tur-KAPI-DUR" ] && { echo "KAPI-DUR var: $KOK/.tur-KAPI-DUR — önceki kapı durmasını incelemeden başlatmıyorum." >&2; exit 1; }
  n=$(bekleyenler | wc -l | tr -d ' ')
  [ "$n" -gt 0 ] || { echo "defterde bekleyen faz yok. Yeni faz: divan dongu arastir $PROJE --hedef 40" >&2; exit 1; }
  [ "$n" -lt "$BOYUT" ] && { echo "defterde $n faz kaldı — paket $n faz olacak."; BOYUT=$n; }
  # Uçuş öncesi: bozuk kurulumla saatlerce koşu başlatma. 'işaretçi hizasız'ı nöbetçi kendisi onarır.
  if ! TANI=$("$TUR" tani "$PROJE" 2>&1); then
    if ! printf '%s' "$TANI" | grep -q 'işaretçi hizasız'; then
      echo "sağlık denetimi HATA veriyor — başlatmıyorum:" >&2
      printf '%s\n' "$TANI" | sed -n '/^HATA (/,/^UYARI/p' | head -20 >&2; exit 1
    fi
  fi
  DIZIN="$ARSIV/$(date +%Y%m%d-%H%M%S)"; mkdir -p "$DIZIN"
  # Kendi oturumunda (setsid) başlar: başlatan sürecin grubundan kopar. Ölçüldü 19 Eyl 2026,
  # PROJEF: paket OpenClaw ajanından başlatılmıştı; geçit 19:00:33'te yeniden başlayınca
  # launchd süreç grubunu kapattı ve paket, sürücü, nöbetçi F254 turunun ortasında öldü.
  nohup python3 -c 'import os,sys; os.setsid(); os.execvp(sys.argv[1], sys.argv[1:])' \
    $(command -v caffeinate >/dev/null 2>&1 && echo "caffeinate -is") "$BEN" "$PROJE" __kos --boyut "$BOYUT" --dizin "$DIZIN" >"$DIZIN/kosu.log" 2>&1 </dev/null &
  pid=$!; disown 2>/dev/null || true
  echo "$pid" >"$DIZIN/pid"
  echo "PAKET BAŞLADI · $PROJE · $BOYUT faz · pid $pid (arka planda; bu terminali kapatabilirsin)"
  bekleyenler | head -n "$BOYUT" | sed 's/^/  /'
  echo "roller: $(python3 "$SKILL/scripts/tur-ikili.py" --satir "$PROJE" 2>/dev/null || echo '?')"   # 5.35.0: her adaptörün kendi model değişkeni
  echo "izle:     divan dongu paket $PROJE --durum"
  echo "durdur:   divan dongu dur $PROJE"
  echo "bitince:  bildirim gelir · rapor $ARSIV/SON/KONTROL.md"
  ;;
esac
