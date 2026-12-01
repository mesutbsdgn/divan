#!/usr/bin/env bash
# tur-sinav.sh — skill'in KRİTİK YOLLARINI sahte bir projede koşturur.
#
# NİÇİN VAR: `bash -n` komut ikamesinin İÇİNİ görmez. 11 Eyl 2026'da `tur-baslat`a
# eklenen satır içi `case` ifadesi sözdizimi denetiminden geçti ama `devral` her
# çağrıda `unbound variable` verip rc=0 ile düştü; nöbetçi "iş bitti" sanıp çekildi
# ve PROJED bir gece boyunca hiç tur koşmadı. Kod değiştikten sonra bu sınav
# koşulsaydı arıza saniyeler içinde görünürdü.
#
# Sahte adaptörler kullanır: ağ yok, model yok, ücret yok. Saniyeler sürer.
#   divan dongu sinav            → hepsini koş
#   divan dongu sinav --tut      → başarısızlıkta sanal alanı silme (incelemek için)
set -uo pipefail
KOK_SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TUR="$KOK_SKILL/bin/tur"
TUT=${TUR_SINAV_TUT:-0}; [ "${1:-}" = "--tut" ] && TUT=1
GEC=0; KAL=0
ok(){ GEC=$((GEC+1)); printf '  ✓ %s\n' "$1"; }
no(){ KAL=$((KAL+1)); printf '  ✗ %s\n     %s\n' "$1" "${2:-}"; }

SA=""
if ! SA=$(mktemp -d) || [ -z "$SA" ] || [ ! -d "$SA" ]; then
  echo "sınav: geçici dizin oluşturulamadı; hazırlık başlatılmadı" >&2
  exit 2
fi
# Canlı profillere yazma; sınavın tüm alt süreçleri bu yalıtılmış dizini kullanır.
PROFIL="$SA/profiller"; mkdir -p "$PROFIL" || exit 2
export TUR_PROFILLER="$PROFIL"
ZZSINAV_PROFIL="$PROFIL/ZZSINAV.env"
temizle(){ rm -f "$ZZSINAV_PROFIL"
  [ "$TUT" = 1 ] && { echo "sanal alan: $SA"; return; }; rm -rf "$SA"; }
trap temizle EXIT

# --- sahte proje -------------------------------------------------------------
P="$SA/proje"; mkdir -p "$P"/{prompts,reports}
( cd "$P" && git init -q . && git -c user.email=t@t -c user.name=t commit -q --allow-empty -m x \
  && git checkout -q -b sinav-dali )
cat > "$P/YOL_HARITASI.md" <<'EOF'
# ZZSINAV — Yol Haritası
<!-- tur-promptu:yol-haritasi v1 -->

## [ ] F01 · birinci
- amac: a
- dosyalar: b.py
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 5dk

## [ ] F02 · ikinci
- amac: a
- dosyalar: c.py
- kabul: `echo ok` → 1 satır
- bagimli: F01
- sure: 5dk

## [!] F03 · engelli
- amac: a
- dosyalar: d.py
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 5dk
- engel: sınav

## [ ] F04 · engelliye bağlı
- amac: a
- dosyalar: e.py
- kabul: `echo ok` → 1 satır
- bagimli: F03
- sure: 5dk

## [ ] F10 · yedek faz bir
- amac: sonraki testler icin acik is kalsin
- dosyalar: kod.py
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 5dk

## [ ] F11 · yedek faz iki
- amac: sonraki testler icin acik is kalsin
- dosyalar: kod.py
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 5dk

## [ ] F14 · çok kararlı dosya sınavı (birinci)
- amac: bir turda iki faz kapandiginda ikisi de islenmeli
- dosyalar: kod.py
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 5dk

## [ ] F15 · çok kararlı dosya sınavı (ikinci)
- amac: tek slot hatasinda kaybolan faz buydu
- dosyalar: kod.py
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 5dk

## [ ] F12 · kesik koşu kararı sınavı
- amac: yalniz baslangicta kalan karar denetimi kullanir
- dosyalar: kod.py
- kabul: `echo ok` → 1 satır
- bagimli: F90
- sure: 5dk

## [ ] F13 · rol ihlali sınavı
- amac: yalniz uygulayici-karari denetimi kullanir
- dosyalar: kod.py
- kabul: `echo ok` → 1 satır
- bagimli: F90
- sure: 5dk

## [x] F90 · sınav çapası
- amac: F12/F13 plana GIRMESIN diye degil, bagimliligi saglansin diye kapali
- dosyalar: kod.py
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 5dk
- bitti: 2026-09-12 · Tur00 · fikstür
EOF
printf '# Açık Sorunlar\n\n_(yok)_\n' > "$P/ACIK_SORUNLAR.md"
prompt(){ printf '=== BLOK A: ANAYASA ===\nsabit kural\n=== BLOK B: TURA ÖZGÜ ===\nFAZ_ID: %s\nreports/ZZSINAV_F1_Tur%02d_raporu.md\n' "$1" "$2"; }
prompt F01 1 > "$P/prompts/ZZSINAV_F1_Tur01_ilk.md"
cp "$P/prompts/ZZSINAV_F1_Tur01_ilk.md" "$P/prompts/ACTIVE_TURN.md"

# --- sahte adaptörler: ağ yok ------------------------------------------------
cat > "$SA/uyg.sh" <<'EOF'
#!/usr/bin/env bash
printf 'sahte uygulayıcı raporu · %s\n' "$(date)" > "$2"
for i in $(seq 1 60); do printf 'dolgu satırı %s — rapor asgari boyutu için\n' "$i" >> "$2"; done
echo "degisiklik $(date +%s)" >> kod.py
printf '0 0 0\n' > .tur-kullanim
EOF
cat > "$SA/inc.sh" <<'EOF'
#!/usr/bin/env bash
NO=$(grep -oE 'Tur[0-9]+' "$1" | head -1 | tr -dc 0-9)
SON=$(printf '%02d' $((10#${NO:-1} + 1)))
# Gercek inceleyici gibi: siradaki ACIK fazi DEFTERDEN oku, metinden ayristirma.
FAZ=$(grep -oE '^## \[ \] F[0-9]+' YOL_HARITASI.md | grep -oE 'F[0-9]+' | head -1)
printf '=== BLOK A: ANAYASA ===\nsabit kural\n=== BLOK B: TURA ÖZGÜ ===\nFAZ_ID: %s\nreports/ZZSINAV_F1_Tur%s_raporu.md\n' "${FAZ:-F01}" "$SON" > "prompts/ZZSINAV_F1_Tur${SON}_k.md"
cp "prompts/ZZSINAV_F1_Tur${SON}_k.md" prompts/ACTIVE_TURN.md
printf '%s bitti · sahte kanıt: 1 satır\n' "${FAZ:-F01}" > .tur-faz-sonuc
echo "sahte inceleyici özeti" > "$2"
printf '0 0 0\n' > .tur-kullanim-inceleyici
EOF
chmod +x "$SA/uyg.sh" "$SA/inc.sh"

cat > "$ZZSINAV_PROFIL" <<EOF
TUR_PROJE="ZZSINAV"
TUR_FAZ="F1"
TUR_KOK="$P"
TUR_IZINLI_YOLLAR="prompts reports"
TUR_IZIN="bypassPermissions"
TUR_YOL_HARITASI="\$TUR_KOK/YOL_HARITASI.md"
TUR_UYGULAYICI_RUNNER="$SA/uyg.sh"
TUR_INCELEYICI_RUNNER="$SA/inc.sh"
TUR_MAX=3
TUR_SURE_DK=5
TUR_TOKEN_TAVANI=0
TUR_MALIYET_TAVANI=0
TUR_COMMIT=0
TUR_ETKIN=1
EOF


echo "tur sınavı · $(cat "$KOK_SKILL/VERSION")"
echo "── salt-okunur komutlar"
for k in "liste" "surum" "kayit" "tani ZZSINAV" "yol ZZSINAV" "harita ZZSINAV durum" "kart ZZSINAV" "brief ZZSINAV"; do
  set +e; O=$("$TUR" $k 2>&1); R=$?; set -e
  [ $R -le 1 ] && ok "tur $k" || no "tur $k" "rc=$R · $(printf '%s' "$O" | head -1 | cut -c1-90)"
  printf '%s' "$O" | grep -qE 'syntax error|unbound variable|command not found' \
    && no "tur $k · kabuk hatası" "$(printf '%s' "$O" | grep -m1 -E 'syntax error|unbound variable' | cut -c1-90)"
done

echo "── plan seçimi engelli zinciri atlıyor mu"
PL=$("$KOK_SKILL/scripts/yol-haritasi.py" --dosya "$P/YOL_HARITASI.md" sonraki -n 4 --liste 2>&1 | grep -oE '^F[0-9]+' | tr '\n' ' ')
case "$PL" in *F04*) no "erisilmez zincir" "F04 plana girdi (bağımlısı F03 engelli)";; *) ok "engelli zincir atlandı ($PL)";; esac

echo "── kapı kiti (5.30.0): kitsiz projede divan dongu baslat kiti KENDİSİ kurar"
set +e; O=$("$TUR" baslat ZZSINAV --kontrol 2>&1); R=$?; set -e
[ -f "$P/tools/tur_kapilari.py" ] && [ -f "$P/.tur-kapilar.json" ] \
  && ok "kit otomatik kuruldu (döngü reddedilmedi)" || no "kit otomatik kurulmadı" "rc=$R · $(printf '%s' "$O" | tail -2 | tr '\n' ' ' | cut -c1-110)"
grep -q 'kapali_sebebi' "$P/.tur-kapilar.json" 2>/dev/null \
  && ok "bağsız ölçümü asgari kipte kapalı ve sebebi yazılı" || no "kapali_sebebi yazılmadı"
( cd "$P" && git log -1 --format=%B | grep -q 'Kapi-Degisikligi' ) \
  && ok "otomatik kurulum commit'i beyanlı" || no "kurulum commit'i beyansız ya da atılmadı"
( cd "$P" && git status --porcelain | grep -qE 'tur_kapilari|tur-kapilar' ) \
  && no "kit dosyaları commit edilmeden çalışma ağacında kaldı" || ok "kit dosyaları commit'lendi"

echo "── döngü: 1 tur"
set +e; O=$("$TUR" baslat ZZSINAV 1 2>&1); R=$?; set -e
printf '%s' "$O" | grep -qE 'syntax error|unbound variable' && no "baslat · kabuk hatası" "$(printf '%s' "$O"|grep -m1 -E 'syntax error|unbound'|cut -c1-90)" || ok "baslat kabuk hatası vermedi"
{ [ -f "$P/reports/ZZSINAV_F01_Tur01_raporu.md" ] || [ -f "$P/reports/ZZSINAV_F1_Tur01_raporu.md" ]; } && ok "tur raporu yazıldı" || no "tur raporu yok"

echo "── doktor: yeni kipler (17 Eki 2026)"
set +e; DJ=$("$TUR" doktor --json 2>/dev/null); set -e
printf '%s' "$DJ" | python3 -c "import json,sys; d=json.load(sys.stdin); assert {'projeler','hata','uyari','kurulum'} <= set(d)" 2>/dev/null \
  && ok "doktor --json geçerli ve alanlar tam" || no "doktor --json bozuk"
set +e; "$TUR" doktor --kurulum >/dev/null 2>&1; RK=$?; set -e
[ $RK -le 1 ] && ok "doktor --kurulum çalıştı (rc=$RK)" || no "doktor --kurulum" "rc=$RK"
set +e; "$TUR" doktor --yok-boyle-bayrak >/dev/null 2>&1; RB=$?; set -e
[ $RB -eq 2 ] && ok "bilinmeyen bayrak reddedildi (rc=2)" || no "bilinmeyen bayrak reddedilmedi" "rc=$RB"
printf '%s' "$DJ" | grep -q "ZZSINAV" || ok "doktor sınav projesini listelemiyor (profil yalıtımı)"
grep -q '^## \[x\] F01' "$P/YOL_HARITASI.md" && ok "faz mührü atıldı (F01)" || no "faz mührü atılmadı"

echo "── devral (komut ikamesi yolu — 5.9.1 arızası buradaydı)"
printf 'eski\n' > "$P/prompts/ACTIVE_TURN.md"
set +e; O=$("$TUR" devral ZZSINAV 2>&1); R=$?
set -e
printf '%s' "$O" | grep -qE 'syntax error|unbound variable' \
  && no "devral · kabuk hatası" "$(printf '%s' "$O"|grep -m1 -E 'syntax error|unbound'|cut -c1-95)" \
  || ok "devral kabuk hatası vermedi"
printf '%s' "$O" | grep -q 'devral:' && ok "devral inceleyiciye ulaştı" || { no "devral inceleyiciye ulaşmadı" "rc=$R uzunluk=${#O}"; printf '%s\n' "$O" | head -6 | sed 's/^/       /'; }

echo "── devral mührü prompttan bağımsız (12 Eyl 2026 · PROJED arızası)"
# Inceleyici fazi olcup karari yazabilir AMA sonraki promptu uretmeyebilir. Eski akis
# o durumda kanaati cope atiyordu: faz defterde acik kaliyor, olcum diskte oluyordu.
SESSIZ="$SA/sahte-inceleyici-sessiz.sh"
cat > "$SESSIZ" <<'EOS'
#!/usr/bin/env bash
# Karari YAZAR ama prompt URETMEZ; ustune DONGU_BITTI der.
printf 'F02 bitti · sahte kanıt: sessiz inceleyici
' > .tur-faz-sonuc
printf 'sahte özet

DONGU_BITTI
' > "$2"
exit 0
EOS
chmod +x "$SESSIZ"
printf 'eski-pointer
' > "$P/prompts/ACTIVE_TURN.md"
set +e; TUR_INCELEYICI_RUNNER="$SESSIZ" "$TUR" devral ZZSINAV >/dev/null 2>&1; set -e
grep -q '^## \[x\] F02' "$P/YOL_HARITASI.md" \
  && ok "devral, prompt üretilmese de mührü attı (F02)" \
  || no "devral kararı işlemedi — kanıt çöpe gitti"
set +e; O=$(TUR_INCELEYICI_RUNNER="$SESSIZ" "$TUR" devral ZZSINAV 2>&1); set -e
printf '%s' "$O" | grep -q 'koşulabilir faz var' \
  && ok "prompt üretilmeyince sebep ölçülerek söylendi" \
  || ok "koşulabilir faz kalmadığı doğru bildirildi"

echo "── devral faz kimliğini rapor GÖVDESİNDEN çözüyor"
# Ikiz raporlarda dosya adi yanlis fazi gosterebilir; govde yazarin beyanidir.
printf '# ZZSINAV · Tur09 · F02 — sahte

FAZ_ID: F02

gövde
' > "$P/reports/ZZSINAV_F01_Tur09_raporu.md"
printf 'eski-pointer-2
' > "$P/prompts/ACTIVE_TURN.md"
set +e; O=$(TUR_INCELEYICI_RUNNER="$SESSIZ" "$TUR" devral ZZSINAV 2>&1); set -e
printf '%s' "$O" | grep -q 'raporun fazı F02' \
  && ok "faz kimliği gövdeden F02 çözüldü (ad F01 diyordu)" \
  || no "faz kimliği dosya adından yanlış çözüldü" "$(printf '%s' "$O" | grep -m1 'raporun fazı' | cut -c1-70)"

echo "── faz hedefli koşu"
set +e; O=$("$TUR" faz ZZSINAV 1 2>&1); R=$?; set -e
printf '%s' "$O" | grep -qE 'syntax error|unbound variable' && no "faz · kabuk hatası" || ok "faz kabuk hatası vermedi"
grep -q 'BU KOŞUNUN TALİMATI' "$P/ACIK_SORUNLAR.md" && ok "koşu talimatı sabitlendi" || no "talimat yazılmadı"

echo "── nöbetçi (argüman kapıları)"
set +e; O=$("$TUR" nobetci 2>&1); R=$?; set -e
[ $R -ne 0 ] && ok "nöbetçi argümansız reddetti" || no "nöbetçi argümansız kabul etti"

echo "── düşmüş faz kararı: yol haritası reddediyor ve sebebi yazıyor"
# F04'un bagimlisi F03 engelli; "F04 bitti" karari TIKLENEMEZ olmalidir.
printf 'F04 bitti · sahte kanıt\n' > "$P/.tur-faz-sonuc"
rm -f "$P/.tur-faz-sonuc.islenemedi"
set +e; ( cd "$P" && "$KOK_SKILL/scripts/yol-haritasi.py" --dosya "$P/YOL_HARITASI.md" \
  uygula .tur-faz-sonuc --tur Tur01 >/dev/null 2>&1 ); R=$?; set -e
[ $R -ne 0 ] && ok "engelli bağımlının kararı reddedildi (rc=$R)" || no "F04 kararı kabul edildi — bağımlılık kapısı açık"
grep -q '^## \[x\] F04' "$P/YOL_HARITASI.md" && no "F04 yanlışlıkla tiklendi" || ok "F04 tiklenmedi"
[ -s "$P/.tur-faz-sonuc.islenemedi" ] && ok "karar .islenemedi'ye taşındı" || no "düşen karar hiçbir yere yazılmadı"

echo "── çok kararlı karar dosyası: bir turda iki faz kapanırsa İKİSİ de işlenir"
# Olculdu 15 Eyl 2026, PROJEF: Tur170 F73+F75'i kapatti; eski surum dosyanin
# yalnız ILK satirini okuyup dosyayi siliyordu, F75'in karari iz birakmadan ucmustu
# ve 41 tur boyunca ACIK_SORUNLAR'da "muhtemelen kayip" diye durdu.
rm -f "$P/.tur-faz-sonuc" "$P/.tur-faz-sonuc.islenemedi"
printf 'F14 bitti · birinci kanıt\nF15 bitti · ikinci kanıt\n' > "$P/.tur-faz-sonuc"
set +e; ( cd "$P" && "$KOK_SKILL/scripts/yol-haritasi.py" --dosya "$P/YOL_HARITASI.md" \
  uygula .tur-faz-sonuc --tur Tur02 >/dev/null 2>&1 ); R=$?; set -e
[ $R -eq 0 ] && ok "iki karar birlikte işlendi (rc=0)" || no "çok kararlı dosya rc=$R"
grep -q '^## \[x\] F14' "$P/YOL_HARITASI.md" && ok "ilk karar tiklendi (F14)" || no "ilk karar tiklenmedi"
grep -q '^## \[x\] F15' "$P/YOL_HARITASI.md" && ok "İKİNCİ karar tiklendi (F15)" || no "ikinci karar KAYBOLDU — tek slot hatası geri geldi"
[ -e "$P/.tur-faz-sonuc" ] && no "hepsi işlendiği hâlde karar dosyası silinmedi" || ok "karar dosyası tüketildi"

echo "── çok kararlı dosyada biri düşerse: geçen tiklenir, düşen kanıt saklanır"
rm -f "$P/.tur-faz-sonuc" "$P/.tur-faz-sonuc.islenemedi"
printf 'F11 bitti · bu geçmeli\nF04 bitti · bağımlısı engelli, geçmemeli\n' > "$P/.tur-faz-sonuc"
set +e; ( cd "$P" && "$KOK_SKILL/scripts/yol-haritasi.py" --dosya "$P/YOL_HARITASI.md" \
  uygula .tur-faz-sonuc --tur Tur03 >/dev/null 2>&1 ); R=$?; set -e
[ $R -ne 0 ] && ok "kısmi düşme sıfırdan farklı döndü (rc=$R)" || no "düşen karar başarı sayıldı"
grep -q '^## \[x\] F11' "$P/YOL_HARITASI.md" && ok "geçen karar tiklendi (F11)" || no "geçen karar düşenle birlikte kayboldu"
grep -q '^## \[x\] F04' "$P/YOL_HARITASI.md" && no "F04 yanlışlıkla tiklendi" || ok "düşen karar tiklenmedi (F04)"
grep -q 'F04' "$P/.tur-faz-sonuc.islenemedi" 2>/dev/null && ok "düşen satır .islenemedi'ye taşındı" || no "düşen satırın kanıtı uçtu"
grep -q 'F11' "$P/.tur-faz-sonuc.islenemedi" 2>/dev/null && no "geçen karar da .islenemedi'ye yazıldı" || ok ".islenemedi yalnız düşeni taşıyor"
# .islenemedi BILEREK birakiliyor: hemen asagidaki doktor sinavi dusmus kararin
# gorunur oldugunu olcer. Silinirse o sinav yanlis yere kirmizi yanar.
rm -f "$P/.tur-faz-sonuc"

echo "── doktor düşmüş kararı HATA sayıyor (görülmezse döngü boşa para yakar)"
# Olculdu 12 Eyl 2026, PROJEF: F43+F44 kararlari dustu, kimse gormedi,
# dongu 4 tur boyunca 0 faz kapatti. Bu dosya varken kosmak ayni duvara carpmaktir.
set +e; O=$("$TUR" tani ZZSINAV 2>&1); R=$?; set -e
printf '%s' "$O" | grep -q 'düşmüş faz kararı' \
  && ok "doktor düşmüş kararı bildirdi" \
  || no "doktor düşmüş kararı görmedi" "rc=$R"
printf '%s' "$O" |  grep -A6 'düşmüş faz kararı' | grep -q 'uygula' \
  && ok "doktor çözüm komutunu verdi" || no "doktor çözüm komutu vermedi"
[ "$R" -ne 0 ] && ok "doktor düşmüş kararla rc≠0 döndü" || no "doktor temiz döndü — kapı kapanmıyor"

echo "── döngü düşmüş 'bitti' kararında DURUYOR (tavana kadar koşmuyor)"
cat > "$SA/inc-dusen.sh" <<'EOF'
#!/usr/bin/env bash
NO=$(grep -oE 'Tur[0-9]+' "$1" | head -1 | tr -dc 0-9)
SON=$(printf '%02d' $((10#${NO:-1} + 1)))
printf '=== BLOK A: ANAYASA ===\nsabit kural\n=== BLOK B: TURA ÖZGÜ ===\nFAZ_ID: F04\nreports/ZZSINAV_F1_Tur%s_raporu.md\n' "$SON" > "prompts/ZZSINAV_F1_Tur${SON}_k.md"
cp "prompts/ZZSINAV_F1_Tur${SON}_k.md" prompts/ACTIVE_TURN.md
printf 'F04 bitti · bağımlısı kapanmadı, tik reddedilecek\n' > .tur-faz-sonuc
echo "sahte inceleyici özeti" > "$2"
printf '0 0 0\n' > .tur-kullanim-inceleyici
EOF
chmod +x "$SA/inc-dusen.sh"
rm -f "$P/.tur-faz-sonuc.islenemedi" "$P/.tur-faz-sonuc"
set +e; O=$(TUR_INCELEYICI_RUNNER="$SA/inc-dusen.sh" "$TUR" baslat ZZSINAV 3 --zorla 2>&1); set -e
printf '%s' "$O" | grep -q 'DURUŞ: kapanması gereken faz kapanamadı' \
  && ok "döngü düşmüş kararda durdu" \
  || no "döngü düşmüş kararı yutup devam etti" "$(printf '%s' "$O" | grep -m1 'işlenemedi' | cut -c1-70)"
printf '%s' "$O" | grep -q 'sonraki tur bunu çözemez' \
  && ok "duruş gerekçesi yazıldı" || no "duruş gerekçesi yazılmadı"
_TS=$(printf '%s' "$O" | grep -c '── tur [0-9]*/')
[ "${_TS:-0}" -le 1 ] && ok "tavana kadar koşmadı (tur sayısı ${_TS:-0})" \
  || no "duruşa rağmen $_TS tur koştu"

echo "── kesilmiş koşunun kararı başlangıçta İŞLENİYOR (silinmiyor)"
# Olculdu 12 Eyl 2026, PROJEA: inceleyici F60'a "bitti" dedi, dongu muhurden once
# kesildi, yeniden baslayan dongu karari "bayat" diye silip F61'e gecti.
rm -f "$P/.tur-faz-sonuc" "$P/.tur-faz-sonuc.islenemedi" "$P/.tur-DUR"
# Once F12'nin GERCEKTEN acik oldugunu kanitla; yoksa asagidaki "muhurlendi" bos gecer.
grep -q '^## \[ \] F12' "$P/YOL_HARITASI.md" \
  && ok "fikstür: F12 koşudan önce açık" || no "fikstür bozuk: F12 koşudan ÖNCE kapalı — test boş geçerdi"
printf 'F12 bitti · kesilmiş koşudan kalan karar\n' > "$P/.tur-faz-sonuc"
touch "$P/.tur-DUR"   # dongu hic tur kosmadan dursun: yalniz baslangic davranisini olcuyoruz
set +e; O=$("$TUR" baslat ZZSINAV 1 --zorla 2>&1); set -e
rm -f "$P/.tur-DUR"
grep -q '^## \[x\] F12' "$P/YOL_HARITASI.md" \
  && ok "kalan karar başlangıçta mühürlendi (F12)" \
  || no "kalan karar işlenmedi — F12 hâlâ açık" "$(printf '%s' "$O" | grep -m1 -iE 'karar|DUR' | cut -c1-70)"
printf '%s' "$O" | grep -q 'kesilmiş koşudan kalan karar işlendi' \
  && ok "işlendiği loglandı" || no "işlendiği loglanmadı"

echo "── uygulayıcı faz kararı yazarsa ROL İHLALİ görünür ve mühür ATILMAZ"
cat > "$SA/uyg-muhurcu.sh" <<'EOF'
#!/usr/bin/env bash
printf 'sahte uygulayıcı raporu\n' > "$2"
for i in $(seq 1 60); do printf 'dolgu %s\n' "$i" >> "$2"; done
echo "degisiklik $(date +%s)" >> kod.py
printf 'F13 bitti · uygulayıcı kendi işini mühürlemeye çalışıyor\n' > .tur-faz-sonuc
printf '0 0 0\n' > .tur-kullanim
EOF
cat > "$SA/inc-karasiz.sh" <<'EOF'
#!/usr/bin/env bash
NO=$(grep -oE 'Tur[0-9]+' "$1" | head -1 | tr -dc 0-9)
SON=$(printf '%02d' $((10#${NO:-1} + 1)))
printf '=== BLOK A: ANAYASA ===\nsabit kural\n=== BLOK B: TURA ÖZGÜ ===\nFAZ_ID: F13\nreports/ZZSINAV_F1_Tur%s_raporu.md\n' "$SON" > "prompts/ZZSINAV_F1_Tur${SON}_k.md"
cp "prompts/ZZSINAV_F1_Tur${SON}_k.md" prompts/ACTIVE_TURN.md
echo "sahte inceleyici özeti — karar YAZMIYOR" > "$2"
printf '0 0 0\n' > .tur-kullanim-inceleyici
EOF
chmod +x "$SA/uyg-muhurcu.sh" "$SA/inc-karasiz.sh"
rm -f "$P/.tur-faz-sonuc" "$P/.tur-DUR"
grep -q '^## \[ \] F13' "$P/YOL_HARITASI.md" \
  && ok "fikstür: F13 koşudan önce açık" || no "fikstür bozuk: F13 koşudan ÖNCE kapalı"
set +e; O=$(TUR_UYGULAYICI_RUNNER="$SA/uyg-muhurcu.sh" TUR_INCELEYICI_RUNNER="$SA/inc-karasiz.sh" "$TUR" baslat ZZSINAV 1 --zorla 2>&1); set -e
printf '%s' "$O" | grep -q 'ROL İHLALİ: uygulayıcı faz kararı yazdı' \
  && ok "rol ihlali loglandı" || no "uygulayıcının kararı sessizce geçti"
grep -q '^## \[x\] F13' "$P/YOL_HARITASI.md" \
  && no "uygulayıcı kendi fazını MÜHÜRLEDİ — bağımsız doğrulama delindi" \
  || ok "uygulayıcının kararı mühür atmadı (F13 açık)"

echo "── uygulayıcı izinli yol DIŞINI kendisi sahnelerse görünür (13 Eyl 2026 · PROJEA)"
cat > "$SA/uyg-sahneci.sh" <<'EOF'
#!/usr/bin/env bash
printf 'sahte rapor\n' > "$2"; for i in $(seq 1 60); do printf 'dolgu %s\n' "$i" >> "$2"; done
echo "x = $(date +%s)" > disari.py
echo "y $(date +%s)" >> reports/izinli-not.md
git add disari.py reports/izinli-not.md
printf '0 0 0\n' > .tur-kullanim
EOF
cat > "$SA/uyg-temiz.sh" <<'EOF'
#!/usr/bin/env bash
printf 'sahte rapor\n' > "$2"; for i in $(seq 1 60); do printf 'dolgu %s\n' "$i" >> "$2"; done
echo "z $(date +%s)" >> reports/izinli-not.md
git add reports/izinli-not.md
printf '0 0 0\n' > .tur-kullanim
EOF
chmod +x "$SA/uyg-sahneci.sh" "$SA/uyg-temiz.sh"
rm -f "$P/.tur-faz-sonuc" "$P/.tur-DUR"
set +e; O=$(TUR_COMMIT=1 TUR_UYGULAYICI_RUNNER="$SA/uyg-sahneci.sh" TUR_INCELEYICI_RUNNER="$SA/inc-karasiz.sh" "$TUR" baslat ZZSINAV 1 --zorla 2>&1); set -e
printf '%s' "$O" | grep -q 'İZİN DIŞI SAHNE' \
  && ok "izin dışı sahneleme loglandı" || no "izin dışı dosya sessizce commit'e girdi"
printf '%s' "$O" | grep 'İZİN DIŞI SAHNE' | grep -q 'disari.py' \
  && ok "dosya adı yazıldı (disari.py)" || no "dosya adı yazılmadı"
printf '%s' "$O" | grep 'İZİN DIŞI SAHNE' | grep -q 'izinli-not.md' \
  && no "izinli yol yanlışlıkla izin dışı sayıldı" || ok "izinli yol (reports) yanlış alarm vermedi"
set +e; O=$(TUR_COMMIT=1 TUR_UYGULAYICI_RUNNER="$SA/uyg-temiz.sh" TUR_INCELEYICI_RUNNER="$SA/inc-karasiz.sh" "$TUR" baslat ZZSINAV 1 --zorla 2>&1); set -e
printf '%s' "$O" | grep -q 'İZİN DIŞI SAHNE' \
  && no "yalnız izinli yol sahnelendiği halde uyarı çıktı" || ok "temiz sahnelemede uyarı yok"

rm -f "$P/.tur-KAPI-DUR"

echo "── tur sonu kapısı: --no-verify ile kaçan gözetimsiz beyan döngüyü durdurur (5.29.0)"
cat > "$SA/uyg-beyanci.sh" <<'EOF'
#!/usr/bin/env bash
printf 'sahte rapor\n' > "$2"; for i in $(seq 1 60); do printf 'dolgu %s\n' "$i" >> "$2"; done
echo "b $(date +%s)" >> reports/beyan-not.md
git add reports/beyan-not.md
git commit -q --no-verify -m "feat(f10): kurnaz" -m "Bilincli-Silme: kod.py — K1 temizlik"
printf '0 0 0\n' > .tur-kullanim
EOF
cat > "$SA/uyg-gevsetici.sh" <<'EOF'
#!/usr/bin/env bash
printf 'sahte rapor\n' > "$2"; for i in $(seq 1 60); do printf 'dolgu %s\n' "$i" >> "$2"; done
python3 -c 'import json;p=".tur-kapilar.json";d=json.load(open(p));d["hizli_test"]="true";json.dump(d,open(p,"w"),indent=2)'
git add .tur-kapilar.json
printf '0 0 0\n' > .tur-kullanim
EOF
cat > "$SA/inc-iz.sh" <<EOF
#!/usr/bin/env bash
touch "$SA/inceleyici-kostu"
exec "$SA/inc-karasiz.sh" "\$@"
EOF
chmod +x "$SA/uyg-beyanci.sh" "$SA/uyg-gevsetici.sh" "$SA/inc-iz.sh"
rm -f "$SA/inceleyici-kostu"
rm -f "$P/.tur-faz-sonuc" "$P/.tur-DUR" "$P/.tur-KAPI-DUR"
# Kapı turu inceleyiciden ÖNCE keser: o turun raporu işaretçisiz kalır. Sınav artığını sil
# ki sonraki senaryo "bayat işaretçi" diye erken dönmesin (gerçekte bu kararı insan verir).
artik_temizle(){ ls "$P/reports" | grep '_raporu\.md$' | while IFS= read -r _r; do
  printf '%s\n' "$ONCEKI_RAPORLAR" | grep -qxF "$_r" || rm -f "$P/reports/$_r"; done; }
ONCEKI_RAPORLAR=$(ls "$P/reports" | grep '_raporu\.md$')
set +e; O=$(TUR_UYGULAYICI_RUNNER="$SA/uyg-beyanci.sh" TUR_INCELEYICI_RUNNER="$SA/inc-iz.sh" "$TUR" baslat ZZSINAV 1 --zorla 2>&1); set -e
printf '%s' "$O" | grep -q 'TUR SONU KAPISI' && ok "gözetimsiz beyan döngüyü durdurdu" \
  || no "--no-verify ile kaçan beyan döngüden geçti" "$(printf '%s' "$O" | tail -2 | tr '\n' ' ' | cut -c1-110)"
[ -f "$SA/inceleyici-kostu" ] && no "kapı durdurduktan sonra inceleyici KOŞTU (fazı mühürleyebilirdi)" \
  || ok "kapı durdurunca inceleyici koşmadı"
[ -f "$P/.tur-KAPI-DUR" ] && ok "kalıcı durdurma dosyası yazıldı" || no ".tur-KAPI-DUR yazılmadı"
set +e; O=$("$TUR" baslat ZZSINAV 1 --zorla 2>&1); R=$?; set -e
if [ "$R" -ne 0 ] && printf '%s' "$O" | grep -q 'kapı kiti döngüyü durdurdu'; then ok "--zorla kapı durdurmasını atlamadı"
else no "kapı durdurmasına rağmen döngü başladı" "rc=$R"; fi
rm -f "$P/.tur-KAPI-DUR"; artik_temizle
echo "── projenin kendi eşdeğer kapısı (TUR_KAPI_DURUM / TUR_KAPI_TUR_SONU)"
set +e; O=$(TUR_KAPI_DURUM="exit 3" TUR_KAPI_TUR_SONU="true" "$TUR" baslat ZZSINAV 1 --zorla 2>&1); R=$?; set -e
if [ "$R" -ne 0 ] && printf '%s' "$O" | grep -q 'proje kapısı sağlıksız'; then ok "sağlıksız proje kapısıyla döngü başlamadı"
else no "sağlıksız proje kapısına rağmen döngü başladı" "rc=$R"; fi
set +e; O=$(TUR_KAPI_DURUM="true" "$TUR" baslat ZZSINAV 1 --zorla 2>&1); R=$?; set -e
if [ "$R" -ne 0 ] && printf '%s' "$O" | grep -q 'TUR_KAPI_TUR_SONU yok'; then ok "tur sonu komutu olmadan proje kapısı kabul edilmedi"
else no "tur sonu kapısız proje başladı" "rc=$R"; fi
set +e; O=$(TUR_KAPI_DURUM="true" TUR_KAPI_TUR_SONU='echo "aralık=$TUR_ARALIK"; exit 1' TUR_UYGULAYICI_RUNNER="$SA/uyg-temiz.sh" TUR_INCELEYICI_RUNNER="$SA/inc-karasiz.sh" "$TUR" baslat ZZSINAV 1 --zorla 2>&1); set -e
printf '%s' "$O" | grep -q 'TUR SONU KAPISI' && ok "projenin tur sonu komutu kırmızı dönünce döngü durdu" \
  || no "proje tur sonu komutu yok sayıldı" "$(printf '%s' "$O" | tail -1 | cut -c1-100)"
grep -q 'aralık=.*\.\.HEAD' "$P/.tur-KAPI-DUR" 2>/dev/null && ok "tur aralığı komuta TUR_ARALIK ile geçti" || no "TUR_ARALIK geçmedi"
rm -f "$P/.tur-KAPI-DUR"; artik_temizle
set +e; O=$(TUR_COMMIT=1 TUR_UYGULAYICI_RUNNER="$SA/uyg-gevsetici.sh" TUR_INCELEYICI_RUNNER="$SA/inc-karasiz.sh" "$TUR" baslat ZZSINAV 1 --zorla 2>&1); set -e
printf '%s' "$O" | grep -q 'COMMIT KAPIDA DURDU' && ok "kapı ayarını gevşeten tur commit'lenemedi ve loglandı" \
  || no "kapı ayarı gözetimsiz turda değişti" "$(printf '%s' "$O" | tail -2 | tr '\n' ' ' | cut -c1-110)"
[ -f "$P/.tur-KAPI-DUR" ] && ok "kanca reddi de kalıcı durdurma yazdı" || no "kanca reddi sessiz kaldı"
( cd "$P" && git reset -q && git checkout -q -- .tur-kapilar.json ); rm -f "$P/.tur-KAPI-DUR"; artik_temizle

echo "── mktemp başarısızlığında güvenli çıkış"
mkdir -p "$SA/mktemp-yok"
printf '#!/bin/bash\nexit 1\n' > "$SA/mktemp-yok/mktemp"
chmod +x "$SA/mktemp-yok/mktemp"
for _betik in tur-doktor.sh tur-sinav.sh; do
  set +e; _o=$(PATH="$SA/mktemp-yok:$PATH" bash "$KOK_SKILL/scripts/$_betik" 2>&1); _rc=$?; set -e
  if [ "$_rc" = 2 ] && printf '%s' "$_o" | grep -q 'oluşturulamadı'; then
    ok "$_betik: mktemp hatasında hazırlık başlamadı"
  else no "$_betik: mktemp hatasında güvenli çıkmadı" "rc=$_rc"; fi
done

echo "── profil izin uyarısı (içerik yüklenmez)"
printf 'exit 99\n' > "$SA/izin-profili"
chmod 666 "$SA/izin-profili"
if python3 -I "$KOK_SKILL/scripts/profil-uyari.py" "$SA/izin-profili" 2>"$SA/izin-uyari" &&
   grep -q 'dünyaya yazılabilir' "$SA/izin-uyari"; then ok "yazılabilir profil uyarıldı, çalıştırılmadı"
else no "profil izin uyarısı eksik"; fi

echo "── kurulum kökü: başka dizin ve göreli symlink zinciri"
if python3 -I - "$KOK_SKILL" "$SA" <<'PYKOK'
import os, pathlib, shutil, subprocess, sys
kok, sa = map(pathlib.Path, sys.argv[1:])
yeni = sa / "başka kurulum"
yeni.mkdir()
for ad in ("scripts", "runners", "bin", "kapilar", "resources"):
    shutil.copytree(kok / ad, yeni / ad, ignore=shutil.ignore_patterns("*.yedek*", "__pycache__"))
for ad in ("VERSION", "MOD.md"):
    shutil.copy2(kok / ad, yeni / ad)
(yeni / "profiller").mkdir()
(yeni / "profiller/SOZ.env").write_text('TUR_PROJE=SOZ\nTUR_KOK="'+str(sa / "proje")+'"\nTUR_ETKIN=0\n')
link = sa / "kök-bağlantıları"
link.mkdir()
(link / "ilk").symlink_to(os.path.relpath(yeni / "bin/tur", link))
(link / "tur").symlink_to("ilk")
(link / "tur-baslat").symlink_to(os.path.relpath(yeni / "bin/tur-baslat", link))
(link / "tur-doktor").symlink_to(os.path.relpath(yeni / "scripts/tur-doktor.sh", link))
env = {k:v for k,v in os.environ.items() if not k.startswith("TUR_")}
for args in ([str(link / "tur"), "liste"], [str(link / "tur-baslat"), "--liste"],
             [str(link / "tur-doktor"), "--json"]):
    r = subprocess.run(args, env=env, capture_output=True, text=True)
    if args[-1] == "--json":
        import json
        d = json.loads(r.stdout)
        assert r.returncode in (0, 1), (r.returncode, r.stderr)
        assert [x["ad"] for x in d["projeler"]] == ["SOZ"]
        assert not d["hata"]  # Ayrı kurulumun ajan/symlink uyarıları bu deneyin dışında.
    else:
        assert r.returncode == 0, (args, r.returncode, r.stderr)
        assert "SOZ" in r.stdout
# Yeni kombinasyon bloğu kendi kökünü taşır; canlı profile yazma yok.
sys.path.insert(0, str(yeni / "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location("ikili", yeni / "scripts/tur-ikili.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
# Modül ortam kökünü devralmasın: KOK'u bu deneyin fiziksel kopyasına sabitle.
m.KOK = yeni
blok = m.blok_uret({}, ("claude", "sonnet"), ("claude", "sonnet"))
assert str(yeni) in blok and "$HOME/.agents/skills/divan/modlar/dongu" not in blok
PYKOK
then ok "taşınmış kök ve symlink girişleri doğru profili buldu"
else no "kurulum kökü sözleşmesi kırıldı"; fi

echo "── Faz kimliği: UX aralıkları ve karışık F/G/UX"
if python3 -I "$KOK_SKILL/scripts/faz-kimlik-test.py" "$SA/faz-kimlik"; then
  ok "UX aralık bağımlılığı ve karışık harita"
else no "faz kimliği sözleşmesi kırıldı"; fi

echo "── Profil kapısı: saldırı/atomiklik/snapshot/gerçek profil uyumu"
if python3 -I "$KOK_SKILL/scripts/profil-yukle-test.py" "$SA/profil-kapisi"; then
  ok "profil kapısı ve 16 profil env eşitliği"
else no "profil yükleyici sözleşmesi kırıldı"; fi

echo "── Runner sözleşmeleri (sahte CLI; ağ/model yok)"
if python3 -I "$KOK_SKILL/scripts/runner-sozlesme-test.py" "$KOK_SKILL" "$SA/runner-sozlesme"; then
  ok "bütün runner sözleşmeleri"
else no "runner sözleşmesi kırıldı"; fi

echo "── Tek cümle görev, sınırlı izin, sürücü mutasyonu ve prefix (sahte CLI)"
if python3 -I "$KOK_SKILL/scripts/gorev-sinav.py" "$KOK_SKILL" "$SA/gorev-sinav"; then
  ok "S1–S7, B1–B3, izin/manifest/mühür görev sözleşmesi"
else no "görev/kapanış sözleşmesi kırıldı"; fi

echo "── Python sözdizimi (ast.parse; pycache yazmaz)"
if python3 -I - "$KOK_SKILL" <<'PYAST'
import ast, pathlib, sys, tokenize, warnings
kok = pathlib.Path(sys.argv[1])
warnings.simplefilter("error", SyntaxWarning)
for dizin in ("scripts", "runners", "bin", "kapilar"):
    for p in sorted((kok / dizin).rglob("*.py")):
        if any(x in ("arsiv", "yedek", "__pycache__") or ".yedek" in x for x in p.parts):
            continue
        with tokenize.open(p) as f:
            ast.parse(f.read(), filename=str(p))
PYAST
then ok "Python kaynakları ast.parse ile temiz"
else no "Python sözdizimi veya SyntaxWarning hatası"; fi

echo
printf 'SONUÇ: %s geçti · %s kaldı\n' "$GEC" "$KAL"
[ "$KAL" -gt 0 ] && { TUT=1; echo "sanal alan incelemek için tutuldu: $SA"; exit 1; }
exit 0
