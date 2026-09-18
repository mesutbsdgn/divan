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
- dosyalar: x.py (yeni)
- kabul: `echo ok` → ≥1 satır
- bagimli: —
- sure: 20dk
- kaynak: sinav · https://example.org/ · kanıt §6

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

echo "── eşzamanlılık kapıları"
mkdir -p "$TUR_ARASTIRMA_DIZIN/ZZARASTIR"; echo $$ > "$TUR_ARASTIRMA_DIZIN/ZZARASTIR/.kilit"
"$ARASTIR" ZZARASTIR --kuru >/dev/null 2>&1 \
  && no "kilit varken koşu reddedilmeli" || ok "kilit varken koşu reddedildi"
rm -f "$TUR_ARASTIRMA_DIZIN/ZZARASTIR/.kilit"
mkdir -p "$SA/scripts"; printf '#!/bin/bash\nsleep 30\n' > "$SA/scripts/tur-dongu.sh"
chmod +x "$SA/scripts/tur-dongu.sh"
( cd "$P" && exec bash "$SA/scripts/tur-dongu.sh" ) & DPID=$!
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
