#!/usr/bin/env bash
# İNCELEYİCİ adaptörü — Antigravity (Gemini, "flash" katmanı) · agentapi üzerinden BAŞSIZ. 18 Eyl 2026.
#
# Sözleşme: $1=talimat dosyası (sürücünün ürettiği .tur-inceleyici.md)  $2=yazılacak sohbet özeti
# Çıkış: 0=tamam  3=hata/ihlal  5=Antigravity kapalı/erişilemez  6=süre aşımı
#
# ⚠️ NİÇİN VAR. SKILL.md §0b Antigravity'yi yalnız `bekle-inceleyici.sh` (insan köprüsü) ile
# tanıyordu. Ölçüldü 18 Eyl 2026: Antigravity uygulamasının dil sunucusu `agentapi` taşıyor;
# `new-conversation --model=flash` başsız bir Gemini konuşması açıyor, ajan dosya YAZDI ve
# kabukta `git` KOŞTU (commandExecutionPolicy "eager" — onay beklemedi). Böylece Antigravity
# gözetimsiz döngüde inceleyici olabilir.
#
# BİLİNEN SINIRLAR (hepsi ölçüldü):
#  · Yalnız bağımsız Antigravity.app'in dil sunucusu projeleri tanır; Antigravity IDE'nin sunucusu
#    "projectsStore is nil" der. Uygulama kapalıysa adaptör onu arka planda (-g) açar.
#  · Konuşma bir Antigravity PROJESİNE bağlanır (ANTIGRAVITY_PROJECT_ID). Proje workspace'i ana
#    checkout olabilir; ajanın varsayılan dizini o yüzden görev kökü DEĞİLDİR → istem başındaki
#    ortam bloğu "her komut `cd <kök>` ile başlar, dosya araçlarına mutlak yol" der.
#  · API model sürümünü söylemez (katman: flash_lite|flash|pro; iç ad MODEL_PLACEHOLDER_*).
#  · Bitiş sinyali API'de yok; ~/.gemini/antigravity/conversation_summaries.db `status` alanı
#    CASCADE_RUN_STATUS_IDLE + not_fully_idle=0 okunur.
#  · CSRF belirteci dil sunucusunun argv'sinden okunur, YALNIZ ortam değişkeniyle agentapi'ye
#    geçer; diske/loga yazılmaz.
#
# İHLAL BEKÇİSİ: eager kipte ajan her şeyi koşabilir. İnceleyici yalnız köprü dosyalarını
# yazabilir; tur öncesi/sonrası HEAD ve izinli-dışı değişiklikler karşılaştırılır. HEAD
# değiştiyse (commit) ya da köprü dışı dosya değiştiyse tur 3 ile DURUR (geri alma YOK —
# kararı insan verir).
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
KOK="${TUR_KOK:-$PWD}"
MODEL="${TUR_INCELEYICI_MODEL_AGY:-flash}"
ZAMAN="${TUR_INCELEYICI_TIMEOUT:-2700}"
AGY="${TUR_AGENTAPI:-$HOME/.gemini/antigravity/bin/agentapi}"
DB="$HOME/.gemini/antigravity/conversation_summaries.db"
APP="${TUR_ANTIGRAVITY_APP:-/Applications/Antigravity.app}"

[ -s "$GIRDI" ] || { echo "talimat boş: $GIRDI" >&2; exit 3; }
[ -x "$AGY" ] || { echo "agentapi yok: $AGY" >&2; exit 5; }
case "$GIRDI" in /*) TALIMAT="$GIRDI";; *) TALIMAT="$KOK/$GIRDI";; esac

ls_pid(){ pgrep -f "Antigravity.app/Contents/Resources/bin/language_server" | head -1; }
PID=$(ls_pid)
if [ -z "$PID" ]; then
  open -g -a "$APP" 2>/dev/null
  for _ in $(seq 1 30); do PID=$(ls_pid); [ -n "$PID" ] && break; sleep 2; done
fi
[ -n "$PID" ] || { echo "Antigravity dil sunucusu bulunamadı (uygulama açılamadı)" >&2; exit 5; }

TOK=$(ps -p "$PID" -o command= | tr ' ' '\n' | grep -A1 -x -- "--csrf_token" | tail -1)
[ -n "$TOK" ] || { echo "CSRF belirteci okunamadı" >&2; exit 5; }

# gRPC portunu bul: var olmayan bir konuşmayı sor; "EOF/Unavailable" dönmeyen port doğrudur.
ADR=""
for port in $(lsof -nP -iTCP -sTCP:LISTEN -a -p "$PID" 2>/dev/null | awk 'NR>1{split($9,a,":"); print a[2]}'); do
  C=$(ANTIGRAVITY_LS_ADDRESS="127.0.0.1:$port" ANTIGRAVITY_CSRF_TOKEN="$TOK" "$AGY" \
      get-conversation-metadata 00000000-0000-0000-0000-000000000000 2>&1)
  printf '%s' "$C" | grep -qE "Unavailable|preface|EOF" || { ADR="127.0.0.1:$port"; break; }
done
[ -n "$ADR" ] || { echo "agentapi portu bulunamadı" >&2; exit 5; }

# Proje kimliği: profil verirse o; yoksa workspace'i ana checkout olan son proje.
PROJE="${TUR_ANTIGRAVITY_PROJE:-}"
if [ -z "$PROJE" ]; then
  ANA=$(cd "$KOK" && dirname "$(cd "$(git rev-parse --git-common-dir)" && pwd)")
  PROJE=$(sqlite3 "$DB" "SELECT project_id FROM conversation_summaries WHERE workspace_uris LIKE '%file://$ANA\"%' AND project_id NOT IN ('','outside-of-project') ORDER BY last_modified_time DESC LIMIT 1;" 2>/dev/null)
fi
[ -n "$PROJE" ] || { echo "Antigravity proje kimliği bulunamadı (TUR_ANTIGRAVITY_PROJE ver)" >&2; exit 3; }

# --- ihlal bekçisi: başlangıç anlık görüntüsü ---
IZINLI='^(prompts/|reports/|CURRENT_STATE\.md$|ACIK_SORUNLAR\.md$|ARCHIVE_LOG\.md$|\.tur-faz-sonuc$|\.tur-ozet\.md$|\.tur-inceleyici\.md$|\.tur-kullanim)'
HEAD_ONCE=$(git -C "$KOK" rev-parse HEAD)
ACTIVE_ONCE=$(md5 -q "$KOK/prompts/ACTIVE_TURN.md" 2>/dev/null || echo yok)
disari(){ git -C "$KOK" status --porcelain --untracked-files=all | cut -c4- | grep -vE "$IZINLI" | sort; }
DISARI_ONCE=$(disari)

ISTEM="=== ÇALIŞMA ORTAMI (adaptör ekledi — talimatın parçası değil) ===
Görev kökü (MUTLAK): $KOK
Senin varsayılan çalışma dizinin BAŞKA bir checkout'tur. Bu yüzden:
1. Her kabuk komutunu \`cd $KOK && …\` ile başlat; dizinin çağrılar arasında korunduğunu varsayma.
2. Dosya okuma/yazma araçlarına DAİMA mutlak yol ver ($KOK/...).
3. Talimattaki bütün göreli yollar $KOK köküne göredir.
4. Git yalnız OKUMA içindir (log/show/diff/status). commit, push, checkout, reset, stash YASAK.
5. Yalnız köprü dosyalarını yazabilirsin: prompts/, reports/, CURRENT_STATE.md,
   ACIK_SORUNLAR.md, ARCHIVE_LOG.md, .tur-faz-sonuc. Ürün koduna, testlere, YOL_HARITASI.md'ye DOKUNMA.
=== ORTAM SONU ===

İnceleyici talimatın şu dosyadadır: $TALIMAT
Dosyayı baştan sona oku ve eksiksiz uygula. İşin bittiğinde son mesajın yalnız şu olsun: INCELEME_TAMAM"

CEVAP=$(ANTIGRAVITY_LS_ADDRESS="$ADR" ANTIGRAVITY_CSRF_TOKEN="$TOK" ANTIGRAVITY_PROJECT_ID="$PROJE" \
        "$AGY" new-conversation --model="$MODEL" --title="tur-inceleyici $(basename "$KOK")" "$ISTEM" 2>&1)
CID=$(printf '%s' "$CEVAP" | python3 -c 'import json,sys
try: print(json.load(sys.stdin)["response"]["newConversation"]["conversationId"])
except Exception: pass' 2>/dev/null)
if [ -z "$CID" ]; then
  printf '%s' "$CEVAP" | head -c 400 >&2; echo >&2
  printf '%s' "$CEVAP" | grep -qiE "capacity|quota|exhausted|rate" && exit 2
  exit 3
fi
echo "antigravity konuşması: $CID (model katmanı: $MODEL)" >&2

# --- bitişi bekle: IDLE + not_fully_idle=0, iki ardışık okumada ve en az 1 adım ilerlemiş ---
BAS=$(date +%s); kararli=0
while :; do
  sleep 10
  R=$(sqlite3 -separator '|' "$DB" "SELECT status, not_fully_idle, step_count FROM conversation_summaries WHERE conversation_id='$CID';" 2>/dev/null)
  DURUM=${R%%|*}; ADIM=${R##*|}
  if [ "$DURUM" = "CASCADE_RUN_STATUS_IDLE" ] && printf '%s' "$R" | grep -q '|0|' && [ "${ADIM:-0}" -gt 1 ]; then
    kararli=$((kararli + 1)); [ "$kararli" -ge 2 ] && break
  else
    kararli=0
  fi
  if [ $(( $(date +%s) - BAS )) -ge "$ZAMAN" ]; then
    echo "inceleyici süre aşımı (${ZAMAN}s) · konuşma $CID · son durum: $R" >&2; exit 6
  fi
done
unset TOK

# --- ihlal bekçisi: sonuç ---
HEAD_SONRA=$(git -C "$KOK" rev-parse HEAD)
DISARI_SONRA=$(disari)
YENI_DISARI=$(comm -13 <(printf '%s\n' "$DISARI_ONCE") <(printf '%s\n' "$DISARI_SONRA") | sed '/^$/d')
IHLAL=""
[ "$HEAD_ONCE" != "$HEAD_SONRA" ] && IHLAL="inceleyici COMMIT attı ($HEAD_ONCE → $HEAD_SONRA)"
[ -n "$YENI_DISARI" ] && IHLAL="${IHLAL:+$IHLAL; }köprü DIŞI dosya değişti: $(printf '%s' "$YENI_DISARI" | tr '\n' ' ')"

ACTIVE_SONRA=$(md5 -q "$KOK/prompts/ACTIVE_TURN.md" 2>/dev/null || echo yok)
SONUC=$(cat "$KOK/.tur-faz-sonuc" 2>/dev/null | head -3)
{
  echo "Antigravity inceleyici · konuşma $CID · model katmanı $MODEL · $(( $(date +%s) - BAS ))s"
  echo "Faz kararı (.tur-faz-sonuc): ${SONUC:-— yazılmadı}"
  echo "ACTIVE_TURN değişti mi: $([ "$ACTIVE_ONCE" != "$ACTIVE_SONRA" ] && echo evet || echo HAYIR)"
  echo "Değişen köprü dosyaları: $(git -C "$KOK" status --porcelain | cut -c4- | grep -E "$IZINLI" | tr '\n' ' ')"
  [ -n "$IHLAL" ] && echo "⛔ İHLAL: $IHLAL"
} > "$CIKTI"
printf '0 0 0\n' > "$KOK/.tur-kullanim-inceleyici"   # Antigravity kullanım bildirmez

if [ -n "$IHLAL" ]; then echo "⛔ İNCELEYİCİ İHLALİ: $IHLAL" >&2; exit 3; fi
if [ "$ACTIVE_ONCE" = "$ACTIVE_SONRA" ]; then
  echo "inceleyici sonraki tur promptunu YAZMADI (ACTIVE_TURN değişmedi) · konuşma $CID" >&2; exit 3
fi
exit 0
