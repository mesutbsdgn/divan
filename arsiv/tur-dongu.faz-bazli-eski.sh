#!/usr/bin/env bash
# tur-dongu.sh — tur-promptu Özellik 2: gözetimsiz tur döngüsü sürücüsü
#
# Bu betik hiçbir YZ aracını TANIMAZ (Bölüm C: satıcıdan bağımsızlık).
# İki adaptör çağırır; adaptörler runners/ altında ve değiştirilebilir:
#   $TUR_UYGULAYICI_RUNNER  girdi_promptu  yazılacak_rapor
#   $TUR_INCELEYICI_RUNNER  girdi_talimati yazılacak_prompt
# Adaptör çıkış kodları: 0=tamam  2=kota doldu  4=DUR  diğer=hata
set -uo pipefail

RUNNERS="${TUR_RUNNERS:-$HOME/.agents/skills/tur/runners}"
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
INC="${TUR_INCELEYICI_RUNNER:-$RUNNERS/openclaw.sh}"
export TUR_KOK

DUR="$KOK/.tur-DUR"; GUNLUK="$KOK/reports/DONGU_GUNLUGU.md"; BAS=$(date +%s)
log(){ printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*" | tee -a "$GUNLUK" >&2; }

cd "$KOK" || exit 2
[ -x "$UYG" ] || { echo "uygulayıcı adaptörü çalıştırılabilir değil: $UYG" >&2; exit 2; }
[ -x "$INC" ] || { echo "inceleyici adaptörü çalıştırılabilir değil: $INC" >&2; exit 2; }
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "git deposu değil: $KOK" >&2; exit 2; }
DAL=$(git branch --show-current)
if [ "$MOD" = kod ]; then
  case "$DAL" in main|master|"") echo "REDDEDİLDİ: '$DAL' üzerinde gözetimsiz döngü koşmaz." >&2; exit 3;; esac
fi
[ -s prompts/ACTIVE_TURN.md ] || { echo "prompts/ACTIVE_TURN.md yok/boş — ilk turu Özellik 1 ile kur." >&2; exit 4; }
rm -f "$DUR"; mkdir -p reports prompts

log "başladı · dal=$DAL · tavan=$MAX_TUR tur / $SURE_DK dk"
log "mod=$MOD · uygulayıcı=$(basename "$UYG") · inceleyici=$(basename "$INC")"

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

son_no(){ ls -1 reports 2>/dev/null | sed -n "s/^${PROJE}_${FAZ}_Tur0*\([0-9]\{1,\}\)_raporu\.md$/\1/p" | sort -n | tail -1; }

for (( t=1; t<=MAX_TUR; t++ )); do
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
  "$UYG" "$GIRDI_PROMPT" "$RAPOR"; rc=$?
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
  if [ "$MOD" = kopru ]; then log "köprü modu — commit yok, kod sunucuda"; else
  # shellcheck disable=SC2086
  git add -- $IZINLI_YOLLAR 2>/dev/null
  if ! git diff --cached --quiet 2>/dev/null; then
    git commit -q -m "Tur${NO}: gözetimsiz döngü turu

Rapor: $RAPOR · adaptör: $(basename "$UYG")
Otomatik commit — insan incelemesi bekliyor.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>" && log "commit $(git log -1 --format=%h)"
  else log "kod değişikliği yok — commit atlandı"; fi
  fi

  # 3) İNCELEYİCİ
  [ -f "$DUR" ] && { log "DUR — inceleyici atlandı"; break; }
  SON=$(printf '%02d' $((10#$NO + 1)))
  SABLON="${TUR_TALIMAT_SABLON:-$HOME/.agents/skills/tur/resources/inceleyici_talimat.md}"
  [ -f "$SABLON" ] || { log "inceleyici şablonu yok: $SABLON"; break; }
  [ -f ACIK_SORUNLAR.md ] || printf '# Açık Sorunlar\n\n_(henüz yok)_\n' > ACIK_SORUNLAR.md
  sed -e "s|{KOK}|$KOK|g" -e "s|{DAL}|$DAL|g" -e "s|{MOD}|$MOD|g" \
      -e "s|{RAPOR}|$RAPOR|g" -e "s|{PROJE}|$PROJE|g" -e "s|{FAZ}|$FAZ|g" \
      -e "s|{NO}|$NO|g" -e "s|{SONRAKI}|$SON|g" -e "s|{IZINLI_YOLLAR}|$IZINLI_YOLLAR|g" \
      "$SABLON" > .tur-inceleyici.md

  ONCEKI_HASH=$(md5 -q prompts/ACTIVE_TURN.md 2>/dev/null || md5sum prompts/ACTIVE_TURN.md | cut -d' ' -f1)
  "$INC" .tur-inceleyici.md .tur-ozet.md; rc=$?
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
  case "$OZET" in *DONGU_BITTI*) log "inceleyici: iş bitti — temiz duruş"; break;; esac

  YENI_HASH=$(md5 -q prompts/ACTIVE_TURN.md 2>/dev/null || md5sum prompts/ACTIVE_TURN.md | cut -d' ' -f1)
  [ "$ONCEKI_HASH" = "$YENI_HASH" ] && { log "ACTIVE_TURN.md değişmedi — kısır döngü riski, duruluyor"; break; }
  log "inceleyici tamam → Tur${SON} promptu hazır"

  # BÜTÇE KAPISI — inceleyiciden SONRA: sonraki tur promptu daima üretilmiş olur
  if [ "$TOKEN_TAVANI" != 0 ] && [ "$TOP_TOK" -ge "$TOKEN_TAVANI" ]; then
    log "TOKEN TAVANI doldu ($TOP_TOK/$TOKEN_TAVANI) — temiz duruş (Tur${SON} promptu hazır)"; break; fi
  if [ "$MALIYET_TAVANI" != 0 ] && [ "$(python3 -c "print(1 if $TOP_USD>=$MALIYET_TAVANI else 0)")" = 1 ]; then
    log "MALİYET TAVANI doldu (\$$TOP_USD/\$$MALIYET_TAVANI) — temiz duruş (Tur${SON} promptu hazır)"; break; fi
done

rm -f .tur-inceleyici.md .tur-ozet.md
log "bitti · $(( ($(date +%s)-BAS)/60 ))dk · dal=$DAL · toplam $TOP_TOK token / \$$TOP_USD"
log "incele: git log --oneline $DAL   ·   günlük: $GUNLUK"
command -v osascript >/dev/null && osascript -e "display notification \"Döngü bitti — $DAL\" with title \"tur-promptu\"" 2>/dev/null
