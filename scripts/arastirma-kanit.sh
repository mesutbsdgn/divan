#!/usr/bin/env bash
# Aşama 1 — KANIT TOPLAMA (yerel, deterministik, ajansız, bedava)
#
# Araştırmacı ajanlara verilecek tek gerçek kaynağı üretir: kanit.md
# Pull mimarisi: dosya İÇERİĞİ değil, dosya YOLU + o dosyanın rolü yazılır.
# Tek istisna "Değişmez Kilitler"dir — ajanın aykırı faz yazmaması için aynen girer.
#
# Kullanım: arastirma-kanit.sh <calisma_dizini>
# Ortam   : TUR_PROJE TUR_KOK TUR_YOL_HARITASI
set -uo pipefail
# tr_TR yerel ayarında [a-z] aralığı 'i'yi kapsamaz (bkz. scripts/uyum.sh); alt süreçler de devralır.
[ -z "${LC_ALL:-}" ] && export LC_COLLATE=C.UTF-8
IS="${1:?calisma dizini gerek}"
KOK="${TUR_KOK:?TUR_KOK yok}"
HARITA="${TUR_YOL_HARITASI:-$KOK/YOL_HARITASI.md}"
PROJE="${TUR_PROJE:-PROJE}"
K="$IS/kanit.md"
cd "$KOK" || exit 3
FAZ_AILE=$(grep -m1 -E '^#{2,3} \[([ x~!-])\] [FG][0-9]+' "$HARITA" | sed -E 's/^#{2,3} \[([ x~!-])\] ([FG])[0-9]+.*/\2/')
FAZ_AILE=${FAZ_AILE:-F}
FAZ_AILE_SAYISI=$(grep -E '^#{2,3} \[([ x~!-])\] [FG][0-9]+' "$HARITA" | sed -E 's/^#{2,3} \[([ x~!-])\] ([FG])[0-9]+.*/\2/' | sort -u | wc -l | tr -d ' ')
if [ "${FAZ_AILE_SAYISI:-0}" -gt 1 ]; then
  echo "yol haritasında F/G faz aileleri karışık; araştırma güvenli biçimde durdu" >&2
  exit 3
fi

# Projenin kendi yorumlayıcısı — çıplak python3 eksik paketle sahte sonuç üretir.
PY=python3
for v in .venv venv; do [ -x "$v/bin/python" ] && PY="$v/bin/python" && break; done
# macOS'ta coreutils yoksa `timeout` yoktur. Disaridan bir arac beklemek yerine nobetci
# kendi icimizde kurulur: olcum asamasi kanit toplamayi ASLA kilitlememeli — kilitlenirse
# arastirma hic baslamaz. Olculdu 12 Eyl 2026: PROJED'da toplama tek basina dakikalarca
# surdu ve butun komut asili kaldi.
OLCUM_SN="${TUR_ARASTIRMA_OLCUM_SN:-120}"
olc(){  # $1=saniye, kalani komut; ciktiyi stdout'a verir, sure asilirsa uyari basar
  local sn="$1"; shift
  local o; o=$(mktemp)
  "$@" >"$o" 2>&1 &
  local pid=$!
  ( sleep "$sn"; kill -9 "$pid" ) >/dev/null 2>&1 &
  local nobetci=$!
  wait "$pid" 2>/dev/null; local rc=$?
  { kill "$nobetci"; wait "$nobetci"; } >/dev/null 2>&1   # is denetimi "Terminated" yazmasin
  if [ "$rc" -ge 128 ]; then echo "(ölçüm $sn sn içinde bitmedi — atlandı)"; else cat "$o"; fi
  rm -f "$o"
}

{
echo "# $PROJE — araştırma kanıt dosyası"
echo "<!-- tur-arastir kanit v1 · $(date '+%Y-%m-%d %H:%M') -->"
echo
echo "Bu dosya betikle üretildi, ajan yazmadı. Buradaki her sayı ölçümdür."
echo

echo "## 1. Proje kimliği — bu dosyaları KENDİN oku"
for f in CLAUDE.md README.md AGENTS.md docs/MIMARI.md docs/ARCHITECTURE.md CURRENT_STATE.md ACIK_SORUNLAR.md; do
  [ -f "$f" ] && printf '| `%s` | %s satır | %s |\n' "$f" "$(wc -l < "$f" | tr -d ' ')" "$(head -c 160 "$f" | tr '\n' ' ' | sed 's/|//g')"
done | { echo "| dosya | boy | ilk satırlar |"; echo "|---|---:|---|"; cat; }
echo
echo "Yol haritası: \`$HARITA\`"
echo

echo "## 2. Teknoloji tabanı (uzantı sayımı, ilk 12)"
git ls-files 2>/dev/null | sed -n 's/.*\.\([A-Za-z0-9_]\{1,8\}\)$/\1/p' | sort | uniq -c | sort -rn | head -12 | awk '{printf "- .%s → %s dosya\n", $2, $1}'
echo
for m in pyproject.toml package.json Cargo.toml go.mod requirements.txt CMakeLists.txt; do
  [ -f "$m" ] && echo "- bildirim dosyası: \`$m\`"
done
echo
# 5.31.0 — SÜRÜMLER: araştırma iddiası sürüme bağlıdır. Sürüm kanıtta yoksa eksen ajanı
# projenin sürümünde bulunmayan bir API'yi önerir ve döngü onu gözetimsiz yazar.
echo "### Sürümler (aday, projenin SÜRÜMÜNDE olmayan API'yi önermez)"
echo '```'
{
  [ -f requirements.txt ] && grep -E '^[A-Za-z].*[=<>~]' requirements.txt | head -25
  [ -f pyproject.toml ] && grep -E '^(python|[A-Za-z0-9_.-]+) *=' pyproject.toml | head -25
  [ -f package.json ] && python3 -c 'import json,sys;d=json.load(open("package.json"));[print(f"{k}: {v}") for k,v in list({**d.get("dependencies",{}),**d.get("devDependencies",{})}.items())[:25]]' 2>/dev/null
  [ -f go.mod ] && grep -E '^\s+[a-z].*v[0-9]' go.mod | head -20
  [ -f Cargo.toml ] && grep -E '^[a-z0-9_-]+ *=' Cargo.toml | head -20
} 2>/dev/null | sed 's/^/  /'
echo '```'
echo

echo "## 3. Değişmez Kilitler (yol haritasından aynen — AYKIRI FAZ YAZMA)"
echo '```'
awk '/^## Değişmez Kilitler/{f=1;next} /^## /{if(f)exit} f' "$HARITA" | head -60
echo '```'
echo

# Projenin kendi nobetcileri (profil: TUR_KANIT_EK_KOMUTU). Olculdu 17 Eyl 2026,
# PROJEF: bagsiz modul listesi kanitta olmadigi icin arastirma ayni borcun ustune
# yeni kutuphane onerdi. Komut proje kokunde, sureli nobetciyle kosar; kirilirsa atlanir.
# 5.29.0: projede kapı kiti varsa ve profil komut vermemişse borç + beyan defteri kanıta girer.
if [ -z "${TUR_KANIT_EK_KOMUTU:-}" ] && [ -f tools/tur_kapilari.py ]; then
  TUR_KANIT_EK_KOMUTU="${TUR_PYTHON:-python3} tools/tur_kapilari.py bagsiz --liste; ${TUR_PYTHON:-python3} tools/tur_kapilari.py beyanlar --son 30"
fi
if [ -n "${TUR_KANIT_EK_KOMUTU:-}" ]; then
  echo "## 3b. Proje nöbetçileri (ölçüm — bu borçları kapatan aday önce gelir)"
  echo '```'
  olc "$OLCUM_SN" bash -c "$TUR_KANIT_EK_KOMUTU" | head -80
  echo '```'
  echo
fi

echo "## 4. Mevcut faz envanteri — BU BAŞLIKLARIN HİÇBİRİNİ TEKRARLAMA"
echo "Canlı defter:"
echo '```'
grep -E "^#{2,3} \[.\] ${FAZ_AILE}[0-9]+" "$HARITA" | sed -E 's/^#{2,3} //'
echo '```'
for a in "${HARITA%.md}_ARSIV.md" "$(dirname "$HARITA")/YOL_HARITASI_ARSIV.md" "$(dirname "$HARITA")/ARCHIVE_LOG.md"; do
  [ -f "$a" ] || continue
  n=$(grep -cE "^#{2,3} \[.\] ${FAZ_AILE}[0-9]+" "$a" 2>/dev/null || true)
  n=${n:-0}
  [ "$n" = 0 ] && continue
  echo "Arşiv \`$(basename "$a")\` ($n faz) — bu konular ZATEN KAPANDI:"
  echo '```'
  grep -E "^#{2,3} \[.\] ${FAZ_AILE}[0-9]+" "$a" | sed -E 's/^#{2,3} //'
  echo '```'
done
echo

echo "## 5. Engelli fazlar ve kullanıcı kararı bekleyenler"
echo "Engelliye bağlı iş yazma; bu konuda yeni faz da yazma."
echo '```'
grep -E "^#{2,3} \[!\] ${FAZ_AILE}[0-9]+" "$HARITA" | sed -E 's/^#{2,3} //' || echo "(engelli faz yok)"
echo '```'
echo '```'
awk '/^## Kullanıcı Kararı Bekleyenler/{f=1;next} /^## /{if(f)exit} f' "$HARITA" | head -40
echo '```'
echo

echo "## 6. Kodda duran işaretler"
# DIKKAT: rg'ye YOL verilmezse ve standart girdi bir boruysa rg STDIN'i bekler ve
# sonsuza dek asilir. Olculdu 12 Eyl 2026: nohup ile baslatilan uc kosu bu yuzden
# kilitlendi ve sebep pytest sanildi. Her cagriya acik "." yolu verilir, blogun
# girdisi /dev/null'a baglanir.
# Defter, rapor ve prompt dosyalari isaret saymaz: oradaki "gecici" sozcugu kod borcu degil,
# tur gunlugunun dilidir. Olculdu 12 Eyl 2026, PROJEC: filtresiz tarama 323 "gecici" buldu,
# ucu de kaynak kodda degildi.
KODSUZ=(-g "!*.md" -g "!reports/**" -g "!prompts/**" -g "!.tur-arastirma/**" -g "!docs/**")
if command -v rg >/dev/null; then
  echo "| işaret | adet |"; echo "|---|---:|"
  for t in TODO FIXME XXX HACK "şimdilik" "geçici" "not implemented" "placeholder"; do
    printf '| %s | %s |\n' "$t" "$(rg -c --no-filename -i "${KODSUZ[@]}" -e "$t" . 2>/dev/null | awk '{s+=$1} END{print s+0}')"
  done
  echo
  echo "En yoğun 10 dosya (TODO/FIXME):"
  rg -l -i "${KODSUZ[@]}" -e TODO -e FIXME . 2>/dev/null | head -10 | sed 's/^/- /'
else
  echo "(rg yok — sayım atlandı)"
fi
echo

echo "## 7. Test ve kapı durumu (gerçek ölçüm)"
echo "Yorumlayıcı: \`$PY\`"
if [ -d tests ] || [ -f pytest.ini ] || grep -q pytest pyproject.toml 2>/dev/null; then
  echo '```'
  olc "$OLCUM_SN" "$PY" -m pytest -q --collect-only | tail -3
  echo '```'
fi
# Atlama sebebini OGRENMEK icin paketi kosmak gerekir; bu, kanit toplamayi dakikalarca
# bekletir ve kanit asamasi bedava olmaktan cikar. Bunun yerine atlama ISARETLERI
# statik taranir: her isaret zaten bir aday fazdir, sebebini arastirmaci fazin icinde okur.
echo "Atlama işaretleri (statik tarama, ilk 20) — her biri aday bir fazdır:"
echo '```'
if command -v rg >/dev/null; then
  rg -n --no-heading -g '*.py' -e 'pytest\.mark\.skip' -e 'pytest\.skip' -e 'mark\.xfail' . 2>/dev/null | head -20 || echo "(işaret yok)"
else
  echo "(rg yok)"
fi
echo '```'
echo

echo "## 8. Son 40 commit — projenin gerçekte nereye gittiği"
echo '```'
git log --oneline -40 2>/dev/null || echo "(git yok)"
echo '```'
echo

echo "## 9. Sıradaki boş faz kimliği"
echo "YENİ FAZLAR **%%SONRAKI%%** kimliğinden başlar ve boşluksuz ilerler."
} > "$K" < /dev/null

# sonraki kimlik: canlı + arşiv + ARCHIVE_LOG birleşiminin en büyüğü + 1
SON=$( { cat "$HARITA"; for a in "${HARITA%.md}_ARSIV.md" "$(dirname "$HARITA")/YOL_HARITASI_ARSIV.md" "$(dirname "$HARITA")/ARCHIVE_LOG.md"; do [ -f "$a" ] && cat "$a"; done; } \
  | grep -oE "^#{2,3} \[.\] ${FAZ_AILE}[0-9]+" | grep -oE '[0-9]+' | sort -n | tail -1 )
SON=${SON:-0}
YENI=$(printf "${FAZ_AILE}%02d" $((10#$SON + 1)))
# sed -i BSD ('') ve GNU (ek yok) arasında taşınmaz; geçici dosya ikisinde de çalışır.
sed "s/%%SONRAKI%%/$YENI/" "$K" > "$K.tmp" && mv "$K.tmp" "$K"
echo "$YENI" > "$IS/.sonraki-kimlik"
echo "kanıt yazıldı: $K ($(wc -c < "$K" | tr -d ' ') B) · sıradaki kimlik $YENI" >&2
