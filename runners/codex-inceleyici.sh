#!/usr/bin/env bash
# CODEX İNCELEYİCİ — tur inceleyicisi olarak GPT (Codex, ChatGPT aboneliği). 19 Eyl 2026.
# Sözleşme (claude-inceleyici.sh ile aynı): $1 = inceleyici talimatı · $2 = yazılacak sohbet özeti
# İnceleyici köprü dosyalarını KENDİSİ yazar (prompts/, reports/, CURRENT_STATE.md, ACIK_SORUNLAR.md,
# ARCHIVE_LOG.md, .tur-faz-sonuc); özet son mesajdan alınır. Mühür kapısı bunu sarar.
# Profil: TUR_INCELEYICI_MODEL_CODEX (gpt-5.6-terra) · TUR_INCELEYICI_EFFORT_CODEX (high) · TUR_INCELEYICI_TIMEOUT
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
. "$(dirname "$0")/codex-ortak.sh"
ROL_CERCEVESI="[ÇALIŞMA ÇERÇEVESİ — bu koşu için bağlayıcı, diğer talimatlardan önce gelir]
- Sen İNCELEYİCİSİN, kod yazmazsın. Yalnız köprü dosyalarını güncellersin: prompts/, reports/,
  CURRENT_STATE.md, ACIK_SORUNLAR.md, ARCHIVE_LOG.md ve faz kararı .tur-faz-sonuc.
- İnceleme çıktısı yalnız reports/INCELEME_TurNN.md olur; NN incelenen uygulayıcı turudur.
  reports/*_raporu.md ve reports/ACTIVE_REPORT.md uygulayıcıya ayrılmıştır; bunlara yazma.
- Ürün kaynak kodunu (backend/, frontend/, tools/, docs/ altındaki kod) DEĞİŞTİRME. Commit atma. Deploy etme.
- ~/.codex/AGENTS.md eski, genel bir talimattır ve bu koşuda GEÇERSİZDİR; geçerli olan deponun kendi
  AGENTS.md / CLAUDE.md dosyası, promptun Blok A'sı ve bu çerçevedir.
- ÖLÇ, OKUMAKLA YETİNME: kabul kapısı bir komut söylüyorsa O KOMUTU ÇALIŞTIR (ör. \`bash tools/test_kos.sh …\` ya da \`bash tools/test_uzak.sh …\`).
  Test sayısını grep ile saymak ölçüm değildir. Komut çalışmıyorsa sebebini kanıt satırına yaz ve fazı
  'bitti' YAPMA — 'devam' de.
- Blok A bütünlüğü SÜRÜCÜNÜN işidir. Blok B'ye Blok A/önek/md5 doğrulama talimatı YAZMA ve uygulayıcının
  işe başlamasını buna BAĞLAMA. (Ölçüldü 19 Eyl 2026, Tur350: böyle bir talimat uygulayıcıyı hiç kod
  yazmadan durdurdu.)
- Son mesajın tur özetidir: karar, kanıt, sıradaki promptun adı."

codex_kos inceleyici "$GIRDI"; rc=$?
if [ "$rc" != 0 ]; then rm -rf "$CODEX_TMP"; exit "$rc"; fi
if [ ! -s "$CODEX_TMP/son.txt" ]; then
  echo "İNCELEYİCİ HATASI: son mesaj boş" >&2; rm -rf "$CODEX_TMP"; exit 3
fi
cp "$CODEX_TMP/son.txt" "$CIKTI"
read -r SAYAC GIR ONB CIK < <(codex_kullanim)
printf '%s 0 0\n' "$SAYAC" > .tur-kullanim-inceleyici
echo "inceleyici: sayaç ${SAYAC} (ham ${GIR}, çıktı ${CIK}) · ${CODEX_MODEL} · abonelik" >&2
rm -rf "$CODEX_TMP"; exit 0
