#!/usr/bin/env bash
# Onarım tavanı sınavı (5.38.0): gerçek tur-dongu.sh'yi sahte projede, stub adaptörlerle koşar.
# Uygulayıcı stub yalnız rapor yazar (faz kapanmaz); inceleyici stub AYNI FAZ_ID ile bir sonraki
# turun promptunu üretir. Böylece aynı faz açık kalır ve tavan devreye girmeli.
set -uo pipefail
KOK_SKILL="$(cd "$(dirname "$0")/.." && pwd)"
DONGU="$KOK_SKILL/scripts/tur-dongu.sh"
GECTI=0; KALDI=0
ck(){ if [ "$2" = "$3" ]; then echo "  ✓ $1"; GECTI=$((GECTI+1)); else echo "  ✗ $1 (beklenen '$3', gelen '$2')"; KALDI=$((KALDI+1)); fi; }

T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cd "$T"
git init -q; git config user.email t@t; git config user.name t
mkdir -p prompts reports
echo "temel" > taban.txt; git add -A; git commit -qm "ilk"

# stub adaptörler
mkdir -p run
cat > run/uyg.sh <<'EOF'
#!/usr/bin/env bash
# $1 girdi promptu, $2 yazılacak rapor — faz KAPATMAZ, commit ATMAZ
printf '# rapor\nFAZ_ID: %s\n' "$(grep -oE 'FAZ_ID:[[:space:]]*[FG][0-9]+' "$1" | grep -oE '[FG][0-9]+' | head -1)" > "$2"
exit 0
EOF
cat > run/inc.sh <<'EOF'
#!/usr/bin/env bash
# $1 talimat, $2 özet çıktı. AYNI FAZ_ID ile bir sonraki turun promptunu üret, ACTIVE_TURN'ü değiştir.
echo "ozet" > "$2"
cur=$(grep -oE 'Tur[0-9]+' prompts/ACTIVE_TURN.md | grep -oE '[0-9]+' | head -1); cur=${cur:-1}
son=$(printf '%02d' $((10#$cur + 1)))
yeni="prompts/DENEME_F02_Tur${son}_konu.md"
printf 'FAZ_ID: F02\nHEDEF: DENEME F02\nBu Tur%s promptu.\n' "$son" > "$yeni"
cp "$yeni" prompts/ACTIVE_TURN.md
exit 0
EOF
chmod +x run/uyg.sh run/inc.sh

# ilk prompt (Tur01, F02)
printf 'FAZ_ID: F02\nHEDEF: DENEME F02\nBu Tur01 promptu.\n' > prompts/DENEME_F02_Tur01_konu.md
cp prompts/DENEME_F02_Tur01_konu.md prompts/ACTIVE_TURN.md

ORT=(env TUR_UYGULAYICI_RUNNER="$T/run/uyg.sh" TUR_INCELEYICI_RUNNER="$T/run/inc.sh"
     TUR_RUNNERS="$T/run" TUR_KOK="$T" TUR_PROJE=DENEME TUR_FAZ=F02
     TUR_IZINLI_YOLLAR="taban.txt" TUR_MOD=kopru TUR_SURE_DK=999)

# --- Senaryo 1: varsayılan tavan (3) — aynı faz 3. turda durmalı ---
"${ORT[@]}" TUR_MAX=10 bash "$DONGU" >log1.txt 2>&1
ck "tavan tetiklendi (.tur-ONARIM-DUR yazıldı)" "$([ -f .tur-ONARIM-DUR ] && echo var || echo yok)" "var"
ck "durma turu = 3 (2 çalışan tur + 3.'te dur)" "$(grep -c 'ONARIM TAVANI' log1.txt)" "1"
ck "koşulan rapor sayısı 2 (3. turda iş yapılmadan durdu)" "$(ls reports/*_raporu.md 2>/dev/null | wc -l | tr -d ' ')" "2"

# --- Senaryo 2: dur dosyası varken yeniden başlatma reddedilir ---
"${ORT[@]}" TUR_MAX=10 bash "$DONGU" >log2.txt 2>&1; rc2=$?
ck "dur dosyası koşuyu reddetti (exit 6)" "$rc2" "6"

# --- Senaryo 3: tavan kapalı (0) — durmaz, tur tavanına kadar koşar ---
rm -f .tur-ONARIM-DUR; rm -rf reports prompts; mkdir -p reports prompts
printf 'FAZ_ID: F02\nHEDEF: DENEME F02\nBu Tur01 promptu.\n' > prompts/DENEME_F02_Tur01_konu.md
cp prompts/DENEME_F02_Tur01_konu.md prompts/ACTIVE_TURN.md
"${ORT[@]}" TUR_ONARIM_TAVANI=0 TUR_MAX=4 bash "$DONGU" >log3.txt 2>&1
ck "tavan kapalıyken durmadı" "$([ -f .tur-ONARIM-DUR ] && echo var || echo yok)" "yok"
ck "4 tur koştu (tur tavanına kadar)" "$(ls reports/*_raporu.md 2>/dev/null | wc -l | tr -d ' ')" "4"

# --- Senaryo 4: faz her tur ilerlerse (farklı FAZ_ID) tavan tetiklenmez ---
rm -f .tur-ONARIM-DUR; rm -rf reports prompts; mkdir -p reports prompts
cat > run/inc.sh <<'EOF'
#!/usr/bin/env bash
echo "ozet" > "$2"
cur=$(grep -oE 'Tur[0-9]+' prompts/ACTIVE_TURN.md | grep -oE '[0-9]+' | head -1); cur=${cur:-1}
son=$(printf '%02d' $((10#$cur + 1)))
# her tur FARKLI faz: F02, F03, F04...
fz=$(grep -oE 'F[0-9]+' prompts/ACTIVE_TURN.md | head -1 | tr -d F); fz=$((10#$fz + 1))
yeni="prompts/DENEME_F${fz}_Tur${son}_konu.md"
printf 'FAZ_ID: F%s\nHEDEF: DENEME F%s\nBu Tur%s promptu.\n' "$fz" "$fz" "$son" > "$yeni"
cp "$yeni" prompts/ACTIVE_TURN.md
exit 0
EOF
chmod +x run/inc.sh
printf 'FAZ_ID: F02\nHEDEF: DENEME F02\nBu Tur01 promptu.\n' > prompts/DENEME_F02_Tur01_konu.md
cp prompts/DENEME_F02_Tur01_konu.md prompts/ACTIVE_TURN.md
"${ORT[@]}" TUR_MAX=5 bash "$DONGU" >log4.txt 2>&1
ck "faz ilerledikçe tavan tetiklenmedi" "$([ -f .tur-ONARIM-DUR ] && echo var || echo yok)" "yok"

echo "SONUÇ: $GECTI geçti · $KALDI kaldı"
[ "$KALDI" -eq 0 ]
