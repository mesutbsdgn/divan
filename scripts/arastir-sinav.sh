#!/usr/bin/env bash
# arastir-sinav.sh — tur-arastir'in KRİTİK YOLLARINI sahte bir projede koşturur.
#
# NİÇİN VAR: bu araç yol haritasını DEĞİŞTİRİR. Bir regresyon burada fark edilmezse
# defterin ortasındaki bir faz sessizce yeniden yazılabilir ya da kapanmış bir iş
# ikinci kez planlanabilir. Ölçülen vakalar (12 Eyl 2026):
#   · plancı çıktısını kod çitine sardı → kapı doğru reddetti ama YANLIŞ sebep gösterdi
#   · kapanmış bir fazın başlığı birebir kopyalandı → kapı kabul etti (tekrar iş)
#   · "pgrep tur-dongu.*PROJE" deseni hiç eşleşmiyordu → döngü çakışma kapısı sahteydi
#   · yazım hatalı eksen adı bütün kanıt aşamasını boşa yaktı
# Sahte adaptör kullanır: ağ yok, model yok, ücret yok. Saniyeler sürer.
set -uo pipefail
KOK_SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ARASTIR="$KOK_SKILL/scripts/tur-arastir.sh"
KAPI="$KOK_SKILL/scripts/arastirma-birlestir.py"
TUT=0; [ "${1:-}" = "--tut" ] && TUT=1
GEC=0; KAL=0
ok(){ GEC=$((GEC+1)); printf '  ✓ %s\n' "$1"; }
no(){ KAL=$((KAL+1)); printf '  ✗ %s\n     %s\n' "$1" "${2:-}"; }

SA=$(mktemp -d); PROFIL="${TUR_PROFILLER:-$KOK_SKILL/profiller}"
ZP="$PROFIL/ZZARASTIR.env"
temizle(){ rm -f "$ZP"; rm -rf "$SA/.tur-arastirma"
  [ "$TUT" = 1 ] && { echo "sanal alan: $SA"; return; }; rm -rf "$SA"; }
trap temizle EXIT

# --- sahte proje -------------------------------------------------------------
P="$SA/proje"; mkdir -p "$P"
( cd "$P" && git init -q . && git -c user.email=t@t -c user.name=t commit -q --allow-empty -m x )
# 5.29.0: bağlantı kapısı varsayılan açık — fikstür fazının gerçek bir tüketicisi olmalı
echo "x = 1" > "$P/mevcut.py"
cat > "$P/YOL_HARITASI.md" <<'EOF'
# ZZARASTIR — Yol Haritası
<!-- tur-promptu:yol-haritasi v1 -->

## Değişmez Kilitler
- Yalnız bu kök yazılabilir.

## [x] F01 · birinci iş
- bitti: 2026-01-01 · Tur01 · ölçüldü
- amac: a
- kabul: `echo ok` → 1 satır
- bagimli: —

## [ ] F02 · ikinci iş
- amac: b
- kabul: `echo ok` → 1 satır
- bagimli: —

## Kullanıcı Kararı Bekleyenler
- bir karar.
EOF
cat > "$P/YOL_HARITASI_ARSIV.md" <<'EOF'
# arşiv
## [x] F00 · arşive taşınmış iş
- bitti: 2025-12-01 · Tur00 · ölçüldü
- amac: z
- kabul: `echo ok` → 1 satır
EOF
echo "# ZZARASTIR" > "$P/CLAUDE.md"
OZGUN_MD5=$(md5 -q "$P/YOL_HARITASI.md" 2>/dev/null || md5sum "$P/YOL_HARITASI.md" | cut -d' ' -f1)

cat > "$ZP" <<EOF
TUR_PROJE="ZZARASTIR"
TUR_KOK="$P"
TUR_YOL_HARITASI="$P/YOL_HARITASI.md"
EOF

# --- sahte adaptör: ajan çağırmaz, hazır çıktıyı diske koyar -----------------
SAHTE="$SA/sahte-runner.sh"
cat > "$SAHTE" <<'EOF'
#!/usr/bin/env bash
# $1=girdi prompt  $2=sohbet özeti. Prompt içinden hedef dosya yolunu okur.
GIRDI="$1"; CIKTI="$2"
HEDEF=$(grep -m1 -oE '/[^ `]*(eksen-[a-z-]+|yeni-fazlar)\.md' "$GIRDI" | head -1)
[ -n "$HEDEF" ] || { echo "hedef bulunamadı" >&2; exit 3; }
case "$HEDEF" in
  *yeni-fazlar.md) cat "${TUR_SINAV_FAZ:?}" > "$HEDEF" ;;
  *) printf -- '- baslik: sahte aday\n  kaynak: https://example.org/\n' > "$HEDEF" ;;
esac
echo "sahte adaptör tamam" > "$CIKTI"
echo "100 0.0" > "$CIKTI.kullanim"
EOF
chmod +x "$SAHTE"

cat > "$SA/iyi-fazlar.md" <<'EOF'
## Araştırma Genişlemesi — sınav (F03–F03)

## [ ] F03 · üçüncü iş
- amac: c
- dosyalar: x.py (yeni), mevcut.py (değiştirilir)
- kabul: `echo ok` → ≥1 satır
- bagimli: —
- sure: 20dk
- kaynak: K2 · https://example.org/blog/ · yayın 2026-05 · erişim 2026-09-17 · kanıt §6

Atomik işler:
1. Yaz.

Commit: `feat(f03): c`
EOF

# Sinav AGSIZ kosar: kaynak ornekleme denetimi agin durumuna gore uyari uretir ve
# ayni sinav bir kosuda gecip otekinde kalirdi. Sinav yalnizca kodu olcer, agi degil.
export TUR_ARASTIRMA_AGSIZ=1
export TUR_ARASTIRMA_DIZIN="$SA/.tur-arastirma"
export TUR_ARASTIRMA_RUNNER="$SAHTE"
export TUR_SINAV_FAZ="$SA/iyi-fazlar.md"

defter_degismedi(){
  local m; m=$(md5 -q "$P/YOL_HARITASI.md" 2>/dev/null || md5sum "$P/YOL_HARITASI.md" | cut -d' ' -f1)
  [ "$m" = "$OZGUN_MD5" ]
}

echo "tur-arastir sınavı · $(cat "$KOK_SKILL/VERSION")"

echo "── argüman kapıları"
"$ARASTIR" ZZARASTIR --eksen yokboyle --kuru >/dev/null 2>&1 \
  && no "geçersiz eksen reddedilmeli" || ok "geçersiz eksen reddedildi"
[ ! -d "$TUR_ARASTIRMA_DIZIN/ZZARASTIR" ] \
  && ok "geçersiz eksende kanıt aşaması hiç koşmadı" \
  || no "geçersiz eksende çalışma dizini yine de açıldı"
"$ARASTIR" YOKBOYLEPROJE --kuru >/dev/null 2>&1 \
  && no "tanımsız profil reddedilmeli" || ok "tanımsız profil reddedildi"

echo "── kuru koşu"
if "$ARASTIR" ZZARASTIR --kuru >"$SA/kuru.log" 2>&1; then
  n=$(ls "$TUR_ARASTIRMA_DIZIN/ZZARASTIR"/*/prompt-*.md 2>/dev/null | wc -l | tr -d ' ')
  [ "$n" -ge 7 ] && ok "kuru koşu $n eksen promptu üretti" || no "kuru koşu prompt üretmedi" "$n"
  grep -q "F03" "$TUR_ARASTIRMA_DIZIN/ZZARASTIR"/*/.sonraki-kimlik 2>/dev/null \
    && ok "sıradaki kimlik canlı+arşivden F03 hesaplandı" \
    || no "sıradaki kimlik yanlış" "$(cat "$TUR_ARASTIRMA_DIZIN/ZZARASTIR"/*/.sonraki-kimlik 2>/dev/null)"
  defter_degismedi && ok "kuru koşu deftere dokunmadı" || no "kuru koşu defteri değiştirdi"
else
  no "kuru koşu kabuk hatası verdi" "$(tail -2 "$SA/kuru.log")"
fi

# G-serisi regresyonu: PROJEB gibi ### [x] Gnn defterleri araştırma kimliği
# üretiminde ve birleştirme kapısında F-serisiyle aynı güvenceleri taşımalı.
echo "── G serisi kimlik ve birleştirme kapısı"
GP="$SA/gproje"; mkdir -p "$GP"
sed -E 's/^## \[([ x~!\-])\] F([0-9]+)/### [\1] G\2/' "$P/YOL_HARITASI.md" > "$GP/YOL_HARITASI.md"
sed -E 's/^## \[([ x~!\-])\] F([0-9]+)/### [\1] G\2/' "$P/YOL_HARITASI_ARSIV.md" > "$GP/YOL_HARITASI_ARSIV.md"
sed -E 's/^## \[([ x~!\-])\] F([0-9]+)/### [\1] G\2/' "$SA/iyi-fazlar.md" \
  | sed -e 's/F03/G03/g' -e 's/F..)/G..)/g' > "$SA/g03.md"
mkdir -p "$SA/gkanit"
TUR_PROJE=ZZARASTIR TUR_KOK="$P" TUR_YOL_HARITASI="$GP/YOL_HARITASI.md" TUR_ARASTIRMA_FAZ_AILE=G \
  "$KOK_SKILL/scripts/arastirma-kanit.sh" "$SA/gkanit" >/dev/null 2>&1
[ "$(cat "$SA/gkanit/.sonraki-kimlik" 2>/dev/null)" = G03 ] \
  && ok "G defterinden sıradaki kimlik G03 hesaplandı" \
  || no "G defterinde sonraki kimlik yanlış" "$(cat "$SA/gkanit/.sonraki-kimlik" 2>/dev/null)"
TUR_BAGLANTI_ZORUNLU=1 "$KAPI" --harita "$GP/YOL_HARITASI.md" --yeni "$SA/g03.md" \
  --yedek "$SA/g-yedek.md" --sonraki G03 --kok "$P" --kaynak-ornek 0 >/dev/null 2>&1
[ $? -le 1 ] && grep -qE '^### \[ \] G03 ' "$GP/YOL_HARITASI.md" \
  && ok "G03 birleştirildi ve ### başlık düzeyi korundu" \
  || no "G03 birleştirme kapısından geçmedi" "$(tail -3 "$SA/g03.md")"

echo "── eşzamanlılık kapıları"
mkdir -p "$TUR_ARASTIRMA_DIZIN/ZZARASTIR"; echo $$ > "$TUR_ARASTIRMA_DIZIN/ZZARASTIR/.kilit"
"$ARASTIR" ZZARASTIR --kuru >/dev/null 2>&1 \
  && no "kilit varken koşu reddedilmeli" || ok "kilit varken koşu reddedildi"
rm -f "$TUR_ARASTIRMA_DIZIN/ZZARASTIR/.kilit"
( cd "$P" && exec python3 -c 'import time; time.sleep(30)' "$SA/scripts/tur-dongu.sh" ) & DPID=$!
sleep 1
"$ARASTIR" ZZARASTIR --kuru >/dev/null 2>&1 \
  && no "döngü koşarken reddedilmeli" || ok "döngü koşarken reddedildi"
kill -9 "$DPID" 2>/dev/null; wait "$DPID" 2>/dev/null

echo "── tam koşu (sahte adaptör)"
if "$ARASTIR" ZZARASTIR --hedef 1 >"$SA/tam.log" 2>&1; then
  grep -qE '^## \[ \] F03 ' "$P/YOL_HARITASI.md" && ok "yeni faz deftere eklendi (F03)" \
    || no "yeni faz eklenmedi" "$(tail -3 "$SA/tam.log")"
  grep -qE '^## \[x\] F01 ' "$P/YOL_HARITASI.md" && grep -qE '^## \[ \] F02 ' "$P/YOL_HARITASI.md" \
    && ok "eski fazlar korundu" || no "eski fazlar bozuldu"
  tail -3 "$P/YOL_HARITASI.md" | grep -q "bir karar" \
    && ok "kuyruk bölümü sonda kaldı" || no "kuyruk bölümü kaydı"
  "$KOK_SKILL/scripts/yol-haritasi.py" --dosya "$P/YOL_HARITASI.md" dogrula >/dev/null 2>&1 \
    && ok "biçim denetimi temiz" || no "biçim denetimi kırmızı"
  [ -s "$TUR_ARASTIRMA_DIZIN/ZZARASTIR"/*/RAPOR.md ] && ok "rapor yazıldı" || no "rapor yok"
else
  no "tam koşu düştü" "$(tail -3 "$SA/tam.log")"
fi
SONRA_MD5=$(md5 -q "$P/YOL_HARITASI.md" 2>/dev/null || md5sum "$P/YOL_HARITASI.md" | cut -d' ' -f1)

echo "── kapı red yolları (defter artık F03'lü)"
kapi_red(){ # $1=ad  $2=blok dosyası  $3=sonraki
  local c; c=$("$KAPI" --harita "$P/YOL_HARITASI.md" --yeni "$2" --yedek "$SA/y.md" --sonraki "$3" 2>&1)
  local rc=$?
  local m; m=$(md5 -q "$P/YOL_HARITASI.md" 2>/dev/null || md5sum "$P/YOL_HARITASI.md" | cut -d' ' -f1)
  if [ "$rc" = 3 ] && [ "$m" = "$SONRA_MD5" ]; then ok "$1"; else no "$1" "rc=$rc · $(echo "$c" | head -1)"; fi
}
sed 's/^- kaynak: .*$//' "$SA/iyi-fazlar.md" | sed 's/F03/F04/g' > "$SA/kaynaksiz.md"
sed 's/F03/F09/g' "$SA/iyi-fazlar.md" > "$SA/bosluklu.md"
sed 's/F03/F02/g' "$SA/iyi-fazlar.md" > "$SA/cakisan.md"
sed 's/F03/F00/g' "$SA/iyi-fazlar.md" > "$SA/arsiv-kimlik.md"
sed -e 's/F03/F04/g' -e 's/üçüncü iş/arşive taşınmış iş/' "$SA/iyi-fazlar.md" > "$SA/arsiv-baslik.md"
sed -e 's/F03/F04/g' -e 's/üçüncü iş/birinci iş/' "$SA/iyi-fazlar.md" > "$SA/ayni-baslik.md"
sed -e 's/F03/F04/g' -e 's/^## \[ \] F04/## [x] F04/' "$SA/iyi-fazlar.md" > "$SA/imli.md"
kapi_red "kaynaksız faz reddedildi"            "$SA/kaynaksiz.md"   F04
kapi_red "kimlik boşluğu reddedildi"           "$SA/bosluklu.md"    F04
kapi_red "canlı kimlik çakışması reddedildi"   "$SA/cakisan.md"     F02
kapi_red "arşiv kimliği çakışması reddedildi"  "$SA/arsiv-kimlik.md" F00
kapi_red "arşiv başlığı tekrarı reddedildi"    "$SA/arsiv-baslik.md" F04
kapi_red "canlı başlık tekrarı reddedildi"     "$SA/ayni-baslik.md"  F04
kapi_red "yanlış durum imi reddedildi"         "$SA/imli.md"         F04
# `set -o pipefail` altinda borunun durumu KAPI'nin rc=3'udur; grep basarili olsa da
# "&&" dali calismaz. Ciktiyi once degiskene al.
_eks=$("$KAPI" --harita /yok/olmayan.md --yeni "$SA/iyi-fazlar.md" --yedek "$SA/y.md" --sonraki F04 2>&1)
case "$_eks" in *"dosyası yok"*) ok "eksik dosyada temiz hata";; *) no "eksik dosyada yığın izi" "$_eks";; esac

echo "── kod çiti toleransı"
# Basligi da degistir: F03 artik defterde ve ayni baslik dogru sekilde reddedilir.
sed -e 's/F03/F04/g' -e 's/üçüncü iş/dördüncü iş/' "$SA/iyi-fazlar.md" > "$SA/citsiz.md"
{ echo '```markdown'; cat "$SA/citsiz.md"; echo '```'; } > "$SA/citli.md"
# Cit temizlenince kapi UYARI doner (rc=1) — bu bir basarisizlik degil, kabuldur.
"$KAPI" --harita "$P/YOL_HARITASI.md" --yeni "$SA/citli.md" --yedek "$SA/y.md" --sonraki F04 >/dev/null 2>&1
_cit=$?
if [ "$_cit" -le 1 ]; then
  grep -q '^```markdown' "$P/YOL_HARITASI.md" && no "çit deftere sızdı" || ok "kod çiti temizlenip kabul edildi"
else
  no "çitli blok reddedildi (temizlenmeliydi)"
fi

echo "── bağlantı zorunlu kapısı (TUR_BAGLANTI_ZORUNLU=1)"
# Olculdu 17 Eyl 2026, PROJEF: 76 kutuphane fazi hicbir yere baglanmadan "bitti" aldi.
# Kapi acikken tuketicisi olmayan faz defterin kapisindan gecemez; kapaliyken eski davranis.
SONRA_MD5=$(md5 -q "$P/YOL_HARITASI.md" 2>/dev/null || md5sum "$P/YOL_HARITASI.md" | cut -d' ' -f1)
mkdir -p "$P/tests"; echo "x = 1" > "$P/mevcut.py"; echo "def test_x(): pass" > "$P/tests/test_x.py"
bag_faz(){ # $1=dosya $2=dosyalar satırı $3=kabul
  sed -e 's/F03/F05/g' -e 's/üçüncü iş/beşinci iş/' -e "s|^- dosyalar: .*|- dosyalar: $2|" \
      -e "s|^- kabul: .*|- kabul: $3|" "$SA/iyi-fazlar.md" > "$1"; }
bag_faz "$SA/bagsiz.md"     'x.py (yeni)' '`echo ok` → ≥1 satır'
bag_faz "$SA/hayalet.md"    'x.py (yeni), yok.py (değiştirilir)' '`echo ok` → ≥1 satır'
bag_faz "$SA/testtuk.md"    'x.py (yeni), tests/test_x.py (değiştirilir)' '`echo ok` → ≥1 satır'
bag_faz "$SA/yuzey.md"      'api/routes.py (yeni), mevcut.py (değiştirilir)' '`bagsiz_olc` → 0'
bag_faz "$SA/kapisiz.md"    'x.py (yeni), mevcut.py (değiştirilir)' '`echo ok` → ≥1 satır'
bag_faz "$SA/bagli.md"      'x.py (yeni), mevcut.py (değiştirilir), tests/test_x.py (yeni)' '`bagsiz_olc` → 0 yeni bağsız'
export TUR_KOK="$P" TUR_BAGLANTI_ZORUNLU=1 TUR_BAGLANTI_KAPISI=bagsiz_olc TUR_ONAYSIZ_YUZEY_DESENI='routes\.py$'
kapi_red "tüketicisiz (bağsız) faz reddedildi"         "$SA/bagsiz.md"  F05
kapi_red "var olmayan tüketici reddedildi"             "$SA/hayalet.md" F05
kapi_red "yalnız test dosyası tüketici sayılmadı"      "$SA/testtuk.md" F05
kapi_red "onaysız yeni ürün yüzeyi reddedildi"         "$SA/yuzey.md"   F05
kapi_red "bağlantı kapısını koşturmayan faz reddedildi" "$SA/kapisiz.md" F05
_bag=$("$KAPI" --harita "$P/YOL_HARITASI.md" --yeni "$SA/bagli.md" --yedek "$SA/y.md" --sonraki F05 2>&1)
[ $? -le 1 ] && grep -qE '^## \[ \] F05 ' "$P/YOL_HARITASI.md" \
  && ok "bağlı faz kabul edildi" || no "bağlı faz reddedildi" "$(echo "$_bag" | sed -n 2p)"
unset TUR_BAGLANTI_ZORUNLU TUR_BAGLANTI_KAPISI TUR_ONAYSIZ_YUZEY_DESENI
mkdir -p "$SA/kapali"; cp "$P/YOL_HARITASI.md" "$SA/kapali/YOL_HARITASI.md"
sed -e 's/F05/F06/g' -e 's/beşinci iş/altıncı iş/' "$SA/bagsiz.md" > "$SA/bagsiz6.md"
"$KAPI" --harita "$SA/kapali/YOL_HARITASI.md" --yeni "$SA/bagsiz6.md" --yedek "$SA/y.md" --sonraki F06 >/dev/null 2>&1
[ $? -eq 3 ] && ok "5.29.0: profil hiçbir şey demezse kapı AÇIK (bağsız faz reddedildi)" \
  || no "varsayılan kapalı kaldı — bağsız faz deftere girdi"
TUR_BAGLANTI_ZORUNLU=0 "$KAPI" --harita "$SA/kapali/YOL_HARITASI.md" --yeni "$SA/bagsiz6.md" --yedek "$SA/y.md" --sonraki F06 >/dev/null 2>&1
[ $? -le 1 ] && ok "yalnız açıkça =0 kapatır (eski davranış)" || no "=0 iken bağsız faz reddedildi" "$(TUR_BAGLANTI_ZORUNLU=0 "$KAPI" --harita "$SA/kapali/YOL_HARITASI.md" --yeni "$SA/bagsiz6.md" --yedek "$SA/y.md" --sonraki F06 2>&1 | head -2)"

echo "── kaynak niteliği kapısı (5.31.0)"
# Ölçüldü 17 Eyl 2026: kapı yalnız "kaynak satırı var mı" diye bakıyordu; tek öğretici
# bağlantısı yeterliydi. Katman (K1/K2), bağlantı ve yayın tarihi artık denetleniyor.
SONRA_MD5=$(md5 -q "$P/YOL_HARITASI.md" 2>/dev/null || md5sum "$P/YOL_HARITASI.md" | cut -d' ' -f1)
kaynak_faz(){ # $1=çıktı  $2=kaynak satırı
  sed -e 's/F03/F06/g' -e 's/üçüncü iş/altıncı iş/' -e "s|^- kaynak: .*|- kaynak: $2|" \
      "$SA/iyi-fazlar.md" > "$1"; }
kaynak_faz "$SA/kaynak_zayif.md"    'K1 · https://www.w3schools.com/sql/ · yayın 2026-01 · dayanak'
kaynak_faz "$SA/kaynak_baglantisiz.md" 'kitapta okudum, iyi fikir'
kaynak_faz "$SA/kaynak_tarihsiz.md"  'K1 · https://www.rfc-editor.org/rfc/rfc9457 · problem details'
kaynak_faz "$SA/kaynak_doi.md"       'K1 · doi:10.1145/3372297.3417231 · yayın 2020 · erişim 2026-09-17'
export TUR_KOK="$P"
kapi_red "zayıf kaynak (öğretici çiftliği) reddedildi — beyan K1 yazsa da" "$SA/kaynak_zayif.md" F06
kapi_red "bağlantısız kaynak satırı reddedildi"                            "$SA/kaynak_baglantisiz.md" F06
_kt=$("$KAPI" --harita "$P/YOL_HARITASI.md" --yeni "$SA/kaynak_tarihsiz.md" --yedek "$SA/y.md" --sonraki F06 2>&1)
if [ $? -le 1 ] && printf '%s' "$_kt" | grep -q 'yayın tarihi yok'; then ok "birincil kaynak kabul, tarihsizlik UYARI"
else no "tarihsiz birincil kaynak yanlış hükümlendi" "$(printf '%s' "$_kt" | sed -n 2p)"; fi
sed -e 's/F06/F07/g' -e 's/altıncı iş/yedinci iş/' "$SA/kaynak_doi.md" > "$SA/kaynak_doi8.md"
"$KAPI" --harita "$P/YOL_HARITASI.md" --yeni "$SA/kaynak_doi8.md" --yedek "$SA/y.md" --sonraki F07 >/dev/null 2>&1
[ $? -le 1 ] && grep -qE '^## \[ \] F07 ' "$P/YOL_HARITASI.md" && ok "DOI kaynağı kabul edildi" || no "DOI kaynağı reddedildi"
sed -e 's/F06/F08/g' -e 's/altıncı iş/sekizinci iş/' "$SA/kaynak_zayif.md" > "$SA/kaynak_zayif8.md"
TUR_KAYNAK_NITELIGI=0 "$KAPI" --harita "$P/YOL_HARITASI.md" --yeni "$SA/kaynak_zayif8.md" --yedek "$SA/y.md" --sonraki F08 >/dev/null 2>&1
[ $? -le 1 ] && ok "TUR_KAYNAK_NITELIGI=0 ile eski davranış (zayıf kaynak kabul)" || no "=0 iken zayıf kaynak reddedildi" "$(TUR_KAYNAK_NITELIGI=0 "$KAPI" --harita "$P/YOL_HARITASI.md" --yeni "$SA/kaynak_zayif8.md" --yedek "$SA/y.md" --sonraki F08 2>&1 | head -2)"
unset TUR_KOK

echo "── karar gerektiren fazlar: silme ve kapı ayarı (5.29.0)"
cp "$P/YOL_HARITASI.md" "$SA/kapali/YOL_HARITASI.md"
SONRA_MD5=$(md5 -q "$P/YOL_HARITASI.md" 2>/dev/null || md5sum "$P/YOL_HARITASI.md" | cut -d' ' -f1)
bag_faz6(){ bag_faz "$1.tmp" "$2" "$3"; sed -e 's/F05/F09/g' -e 's/beşinci iş/dokuzuncu iş/' "$1.tmp" > "$1"
  [ -n "${4:-}" ] && printf '%s\n' "$4" > "$1.karar" && python3 - "$1" "$4" <<'PY'
import sys; p=sys.argv[1]; s=open(p).read(); open(p,"w").write(s.replace("- bagimli:", sys.argv[2] + "\n- bagimli:", 1))
PY
  :; }
bag_faz6 "$SA/silici.md"   'eski.py (silinir), mevcut.py (değiştirilir)' '`echo ok` → ≥1 satır'
bag_faz6 "$SA/silici2.md"  'eski.py (silinir), mevcut.py (değiştirilir)' '`echo ok` → ≥1 satır' '- karar: kod temizliği, gereksizdi'
bag_faz6 "$SA/gevsek.md"   '.tur-kapilar.json (değiştirilir), mevcut.py (değiştirilir)' '`echo ok` → ≥1 satır'
bag_faz6 "$SA/gevsek2.md"  'tools/bagsiz_modul_olc.py (değiştirilir), mevcut.py (değiştirilir)' '`echo ok` → ≥1 satır'
bag_faz6 "$SA/silici3.md"  'eski.py (silinir), mevcut.py (değiştirilir)' '`echo ok` → ≥1 satır' '- karar: K7 · 2026-09-17 kullanıcı kararı'
export TUR_KOK="$P"
kapi_red "dayanaksız silme fazı reddedildi"                    "$SA/silici.md"  F09
kapi_red "'kod temizliği' dayanak sayılmadı"                     "$SA/silici2.md" F09
kapi_red "kapı ayarına dokunan kararsız faz reddedildi"          "$SA/gevsek.md"  F09
kapi_red "bağsız nöbetçisine dokunan kararsız faz reddedildi"    "$SA/gevsek2.md" F09
"$KAPI" --harita "$SA/kapali/YOL_HARITASI.md" --yeni "$SA/silici3.md" --yedek "$SA/y.md" --sonraki F09 >/dev/null 2>&1
[ $? -le 1 ] && ok "insan kararına dayanan silme fazı kabul edildi" || no "dayanaklı silme fazı reddedildi"
unset TUR_KOK
export TUR_KOK="$P"
_not=$(ls "$TUR_ARASTIRMA_DIZIN/ZZARASTIR"/*/prompt-planci.md 2>/dev/null | head -1)
[ -n "$_not" ] && ! grep -q '%%PROJE_NOTU%%' "$_not" \
  && ok "plancı promptunda proje notu yer tutucusu dolduruldu" || no "yer tutucu promptta kaldı" "$_not"
unset TUR_KOK

echo "── karışık UX/F/G aileleri (aile içi sıra ve koruma kapıları)"
MP="$SA/karisik"; mkdir -p "$MP/tests"
( cd "$MP" && git init -q . && git -c user.email=t@t -c user.name=t commit -q --allow-empty -m x )
echo 'x = 1' > "$MP/mevcut.py"
cat > "$MP/YOL_HARITASI.md" <<'EOF'
# ZZARASTIR — Karışık aile haritası
<!-- tur-promptu:yol-haritasi v1 -->
## Değişmez Kilitler
- Yalnız bu kök yazılabilir.
## [x] F01 · eski genel faz
- bitti: 2026-01-01 · Tur01 · ölçüldü
- amac: a
- dosyalar: mevcut.py (değiştirilir)
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 20dk
- kaynak: K1 · https://www.rfc-editor.org/rfc/rfc9457 · yayın 2024
### [x] UX-AI3 · AI arayüz işi
- bitti: 2026-01-01 · Tur01 · ölçüldü
- amac: b
- dosyalar: mevcut.py (değiştirilir)
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 20dk
- kaynak: K1 · https://www.rfc-editor.org/rfc/rfc9457 · yayın 2024
### [!] UX-UI4 · engelli UX işi
- amac: c
- dosyalar: mevcut.py (değiştirilir)
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 20dk
- kaynak: K1 · https://www.rfc-editor.org/rfc/rfc9457 · yayın 2024
## Kullanıcı Kararı Bekleyenler
- yok.
EOF
cat > "$MP/YOL_HARITASI_ARSIV.md" <<'EOF'
# arşiv
### [x] UX-AI2 · kapanmış AI işi
- bitti: 2025-12-01 · Tur00 · ölçüldü
- amac: z
- dosyalar: mevcut.py (değiştirilir)
- kabul: `echo ok` → 1 satır
- bagimli: —
- sure: 20dk
- kaynak: K1 · https://www.rfc-editor.org/rfc/rfc9457 · yayın 2024
EOF
cat > "$SA/ux-ai4.md" <<'EOF'
## [ ] UX-AI4 · yeni AI entegrasyon işi
- amac: mixed-family roadmap'e faz ekle
- dosyalar: ux_yeni.py (yeni), mevcut.py (değiştirilir)
- kabul: `echo ok` → ≥1 satır
- bagimli: —
- sure: 20dk
- kaynak: K1 · https://www.rfc-editor.org/rfc/rfc9457 · yayın 2024 · kanıt §1
EOF
mkdir -p "$SA/uxkanit"
TUR_PROJE=ZZARASTIR TUR_KOK="$MP" TUR_YOL_HARITASI="$MP/YOL_HARITASI.md" TUR_ARASTIRMA_FAZ_AILE=UX-AI \
  "$KOK_SKILL/scripts/arastirma-kanit.sh" "$SA/uxkanit" >/dev/null 2>&1
[ "$(cat "$SA/uxkanit/.sonraki-kimlik" 2>/dev/null)" = UX-AI4 ] \
  && ok "karışık haritadan UX-AI4 hesaplandı (arşiv UX-AI2, canlı UX-AI3)" \
  || no "UX-AI sırası karışık haritada yanlış" "$(cat "$SA/uxkanit/.sonraki-kimlik" 2>/dev/null)"
grep -q 'UX-UI4' "$SA/uxkanit/kanit.md" && grep -q 'F01' "$SA/uxkanit/kanit.md" \
  && ok "kanıt envanteri diğer aileleri ve engelli UX fazını gösterdi" \
  || no "kanıt envanteri aile/engelli fazları sakladı"
TUR_BAGLANTI_ZORUNLU=1 "$KAPI" --harita "$MP/YOL_HARITASI.md" --yeni "$SA/ux-ai4.md" \
  --yedek "$SA/ux-yedek.md" --sonraki UX-AI4 --kok "$MP" --kaynak-ornek 0 >"$SA/ux-merge.log" 2>&1
_ux_rc=$?
[ "$_ux_rc" -le 1 ] && grep -qE '^#{2,3} \[ \] UX-AI4 ' "$MP/YOL_HARITASI.md" \
  && ok "UX-AI4 karışık F/UX haritasına eklendi" \
  || no "UX-AI4 birleşim kapısından geçmedi" "rc=$_ux_rc · $(head -2 "$SA/ux-merge.log") · $(grep -E 'UX-AI4' "$MP/YOL_HARITASI.md" | tail -1)"
_mixed_md5=$(md5 -q "$MP/YOL_HARITASI.md" 2>/dev/null || md5sum "$MP/YOL_HARITASI.md" | cut -d' ' -f1)
sed 's/UX-AI4/UX-AI6/g' "$SA/ux-ai4.md" > "$SA/ux-ai6.md"
"$KAPI" --harita "$MP/YOL_HARITASI.md" --yeni "$SA/ux-ai6.md" --yedek "$SA/ux-yedek.md" \
  --sonraki UX-AI6 --kok "$MP" --kaynak-ornek 0 >/dev/null 2>&1
_mixed_rc=$?
_mixed_after=$(md5 -q "$MP/YOL_HARITASI.md" 2>/dev/null || md5sum "$MP/YOL_HARITASI.md" | cut -d' ' -f1)
[ "$_mixed_rc" -eq 3 ] && [ "$_mixed_md5" = "$_mixed_after" ] \
  && ok "karışık haritada aile içi kimlik boşluğu reddedildi, defter değişmedi" \
  || no "karışık haritada sıra koruması uygulanmadı" "rc=$_mixed_rc"
# CLI dry-run da seçilen UX-AI ailesinde karışık defteri kabul etmeli.
cat > "$ZP" <<EOF
TUR_PROJE="ZZARASTIR"
TUR_KOK="$MP"
TUR_YOL_HARITASI="$MP/YOL_HARITASI.md"
EOF
if "$ARASTIR" ZZARASTIR --aile UX-AI --kuru >"$SA/mixed-kuru.log" 2>&1; then
  grep -q 'UX-AI5' "$TUR_ARASTIRMA_DIZIN/ZZARASTIR"/*/.sonraki-kimlik 2>/dev/null \
    && ok "tur-arastir --aile UX-AI --kuru karışık haritayı kabul etti (UX-AI5)" \
    || no "CLI kuru koşusu UX-AI5 üretmedi" "$(tail -5 "$SA/mixed-kuru.log") · files=$(find "$TUR_ARASTIRMA_DIZIN/ZZARASTIR" -maxdepth 3 -name .sonraki-kimlik -exec cat {} \;)"
else
  no "CLI kuru koşusu karışık haritayı reddetti" "$(tail -2 "$SA/mixed-kuru.log")"
fi
cat > "$ZP" <<EOF
TUR_PROJE="ZZARASTIR"
TUR_KOK="$P"
TUR_YOL_HARITASI="$P/YOL_HARITASI.md"
EOF

echo "── adaptör sözleşmesi (ağsız)"
# Her adaptor bos promptu CLI'yi hic cagirmadan reddetmeli; yoksa bos bir tur
# faturalanir ve sonuc "cikti yok" diye gec anlasilir.
: > "$SA/bos.md"
for _a in claude opencode openclaw; do
  _d="$KOK_SKILL/runners/$_a-arastirmaci.sh"
  [ -x "$_d" ] || { no "$_a adaptörü yok ya da çalıştırılabilir değil"; continue; }
  bash -n "$_d" 2>/dev/null || { no "$_a adaptörü sözdizimi kırık"; continue; }
  TUR_ARASTIRMA_MODEL=sinav/model "$_d" "$SA/bos.md" "$SA/bos-ozet.md" >/dev/null 2>&1
  [ $? -ne 0 ] && ok "$_a adaptörü boş promptu reddetti" \
                || no "$_a adaptörü boş promptu kabul etti"
done

# OpenCode'un olay akışındaki HTTP 403 erişim reddi ham metin/başarı değildir.
# Yeniden denemeye düşmemesi için kullanıcı müdahalesi isteyen rc=5 olmalıdır.
mkdir -p "$SA/fake-bin"
cat > "$SA/fake-bin/opencode" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' '{"type":"error","error":{"message":"Access to model denied. Please make sure you are eligible for using the model.","statusCode":403}}'
exit 1
EOF
chmod +x "$SA/fake-bin/opencode"
printf 'yalnız sınav yanıtı üret\n' > "$SA/dolu.md"
rm -f "$SA/403-ozet.md"
PATH="$SA/fake-bin:$PATH" TUR_ARASTIRMA_MODEL=sinav/model TUR_ARASTIRMA_TIMEOUT=5 \
  "$KOK_SKILL/runners/opencode-arastirmaci.sh" "$SA/dolu.md" "$SA/403-ozet.md" \
  >/dev/null 2>&1
_403=$?
[ "$_403" -eq 5 ] && [ ! -e "$SA/403-ozet.md" ] \
  && ok "opencode 403 erişim reddini rc=5 sınıflandırdı, çöp çıktı yazmadı" \
  || no "opencode 403 erişim reddi sözleşmesi kırık" "rc=$_403"

[ -f "$KOK_SKILL/ARASTIRMA.md" ] && grep -q "Adaptör sözleşmesi" "$KOK_SKILL/ARASTIRMA.md" \
  && ok "ARASTIRMA.md yerinde ve sözleşmeyi tarif ediyor" || no "ARASTIRMA.md eksik"

printf '\nSONUÇ: %d geçti · %d kaldı\n' "$GEC" "$KAL"
[ "$KAL" -eq 0 ] || exit 1
