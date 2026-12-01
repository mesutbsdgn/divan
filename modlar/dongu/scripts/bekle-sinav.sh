#!/usr/bin/env bash
# bekle-sinav.sh — elle tur adaptörünün (runners/bekle.sh) yanlış adlı rapor davranışı.
# $1 = sınanacak bekle.sh (verilmezse skill içindeki)
B="${1:-$(cd "$(dirname "$0")/.." && pwd)/runners/bekle.sh}"; G=0; K=0
ok(){ G=$((G+1)); echo "  ✓ $1"; }; no(){ K=$((K+1)); echo "  ✗ $1"; }
T=$(mktemp -d); mkdir -p "$T/reports"; cd "$T"; export TUR_KOK="$T" TUR_BEKLE_DK=2

echo "── 1) kutudan SONRA yanlış adla yazılan rapor benimseniyor"
( sleep 3; printf 'gerçek rapor gövdesi\n' > reports/PRJ_F66_Tur14_konu_bulgu.md ) &
O=$(bash "$B" prompts/x.md reports/PRJ_F1_Tur14_raporu.md 2>&1); R=$?
[ $R -eq 0 ] && ok "çıkış 0" || no "çıkış $R (beklenen 0)"
grep -q 'gerçek rapor' reports/PRJ_F1_Tur14_raporu.md 2>/dev/null && ok "kanonik ada taşındı" || no "kanonik dosya yok"
[ ! -e reports/PRJ_F66_Tur14_konu_bulgu.md ] && ok "ikiz bırakılmadı" || no "ikiz kaldı"
printf '%s' "$O" | grep -q 'RAPOR ADI YANLIŞ' && ok "uyarı yazıldı" || no "uyarı yok"
rm -f reports/*

echo "── 2) kutudan ÖNCE var olan eski dosya ve başka tur numarası benimsenmiyor"
printf 'ESKI\n' > reports/PRJ_F1_Tur20_eski_bulgu.md; touch -t 202601010000 reports/PRJ_F1_Tur20_eski_bulgu.md
( sleep 2; printf 'baska tur\n' > reports/PRJ_F1_Tur201_x.md; sleep 22; printf 'dogru\n' > reports/PRJ_F1_Tur20_raporu.md ) &
O=$(bash "$B" prompts/x.md reports/PRJ_F1_Tur20_raporu.md 2>&1); R=$?
grep -q 'dogru' reports/PRJ_F1_Tur20_raporu.md 2>/dev/null && ok "kanonik içerik doğru olan" || no "yanlış dosya benimsendi: $(head -1 reports/PRJ_F1_Tur20_raporu.md 2>/dev/null)"
[ -e reports/PRJ_F1_Tur20_eski_bulgu.md ] && ok "eski dosyaya dokunulmadı" || no "eski dosya taşındı"
[ -e reports/PRJ_F1_Tur201_x.md ] && ok "Tur201, Tur20 sanılmadı" || no "önek tuzağı: Tur201 benimsendi"
cd /; rm -rf "$T"
echo "SONUÇ: $G geçti · $K kaldı"; [ $K -eq 0 ]
