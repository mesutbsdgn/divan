#!/usr/bin/env bash
# gemini-paket.sh — Gemini'yi elle-tur uygulayicisi yapan dongulerini KURAR ve
# ona yapistirilacak promptu URETIR.
#
#   divan dongu gemini baslat <faz> [--kuru] [--zorla]  dort dongunu guvenle (yeniden) kur, promptu uret
#   divan dongu gemini devam                            yalniz promptu uret (donguler zaten kosuyorsa)
#
# Neden ikiye ayrildi: eski paketler Gemini'ye dongulerini KENDISININ baslatmasini
# soyluyordu. Olculdu 12-13 Eyl 2026: Gemini bir donguyu kesip elle hesapladigi
# hedefle yeniden baslatti, paketin sure butcesi dustu ve kesilen turun faz karari
# kayboldu. ~/.gemini/GEMINI.md artik "dongu baslatma" diyor. Donguleri bu betik
# kurar; Gemini yalniz kutulari yurutur.
#
# Neden uretiliyor, elle yazilmiyor: elle yazilan prompt bayatliyor. Olculdu
# 12 Eyl 2026 — elle yazilmis prompt kapanmis fazlari "sirada" gosterdi. Uretilen
# promptta TUR NUMARASI YOKTUR; Gemini hangi kutunun bekledigini loglardan okur.
#
# Cikti: $DIVAN_DURUM/gemini-promptlari/GEMINI-UYGULAYICI.md
set -euo pipefail

KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
YH="$KOK/scripts/yol-haritasi.py"
PROFILLER="${TUR_PROFILLER:-$KOK/profiller}"
CIKTI_DIZIN="${TUR_GEMINI_DIZIN:-${DIVAN_DURUM:-$HOME/.local/state/divan}/gemini-promptlari}"
PROJELER="${TUR_GEMINI_PROJELER:?TUR_GEMINI_PROJELER gerekli - ornek: TUR_GEMINI_PROJELER='PROJEA PROJEB'}"
HEDEF="$CIKTI_DIZIN/GEMINI-UYGULAYICI.md"

kullanim(){
  echo "kullanım: divan dongu gemini baslat <faz sayısı> [--kuru] [--zorla]" >&2
  echo "          divan dongu gemini devam" >&2
  echo "  baslat : döngüleri Gemini uygulayıcı + PROFİLDEKİ inceleyiciyle kurar, promptu üretir" >&2
  echo "  devam  : döngüler koşarken yalnız promptu yeniden üretir" >&2
  exit 1; }

# DIKKAT: `set -euo pipefail` altinda eslesmeyen grep betigi SESSIZCE oldurur.
alan(){ { grep -E "^$2=" "$PROFILLER/$1.env" 2>/dev/null || true; } \
        | head -1 | cut -d= -f2- | sed 's/[[:space:]]*#.*$//' | tr -d '"' \
        | sed "s|^\$HOME|$HOME|"; }
yolh_of(){ local k y; k=$(alan "$1" TUR_KOK); y=$(alan "$1" TUR_YOL_HARITASI)
           y="${y/#\$TUR_KOK/$k}"; printf '%s' "${y:-$k/YOL_HARITASI.md}"; }

# Bu projede kosan dongu PID'leri (cwd eslesmesiyle; sembolik bag icin pwd -P da).
dongu_pidleri(){
  local k g pid c; k=$(alan "$1" TUR_KOK); g=$(cd "$k" 2>/dev/null && pwd -P || echo "$k")
  for pid in $(pgrep -f 'scripts/tur-dongu' 2>/dev/null || true); do
    c=$(lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p' | tail -1)
    [ "$c" = "$k" ] || [ "$c" = "$g" ] && printf '%s ' "$pid"
  done; return 0; }
inceleyici_kosuyor(){
  local k g pid c; k=$(alan "$1" TUR_KOK); g=$(cd "$k" 2>/dev/null && pwd -P || echo "$k")
  for pid in $(pgrep -f 'inceleyici.sh' 2>/dev/null || true); do
    c=$(lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p' | tail -1)
    [ "$c" = "$k" ] || [ "$c" = "$g" ] && return 0
  done; return 1; }

durum_yaz(){
  local p="$1" kok yolh izin mod tc ilerde kirli notdosya
  kok=$(alan "$p" TUR_KOK); yolh=$(yolh_of "$p")
  printf -- '- Kök: `%s`\n' "$kok"
  izin=$(alan "$p" TUR_IZINLI_YOLLAR)
  [ -n "$izin" ] && printf -- '- Dokunabileceğin yollar: `%s`\n' "$izin"
  if [ -f "$yolh" ]; then
    printf -- '- Defter: %s\n' \
      "$( { "$YH" --dosya "$yolh" durum 2>/dev/null || true; } | { grep -E '^[[:space:]]+bitti:' || true; } | sed 's/^ *//')"
  fi
  mod=$(alan "$p" TUR_MOD); tc=$(alan "$p" TUR_COMMIT)
  if [ "$mod" = kopru ]; then
    printf -- '- **Commit:** kod sunucuda yaşar, döngü orada commit atamaz — **commit'"'"'i sen atarsın, sunucuda**. Push etme.\n'
  elif [ "$tc" = 0 ]; then
    printf -- '- **Commit:** bu projede **hiç kimse commit atmaz**, sen de atma. Değişiklikler bilerek çalışma ağacında kalır.\n'
  else
    printf -- '- **Commit:** **atma, `git add` da yapma.** Döngü raporun düştüğü an commit'"'"'i kendisi atar.\n'
  fi
  ilerde=$( { git -C "$kok" status -sb 2>/dev/null | head -1 || true; } | { grep -oE 'önünde: [0-9]+' || true; } )
  [ -n "$ilerde" ] && printf -- '- Dal uzaktan %s commit önde. **Push etme.**\n' "$(printf '%s' "$ilerde" | grep -oE '[0-9]+')"
  kirli=$(git -C "$kok" status --porcelain 2>/dev/null | wc -l | tr -d ' ')
  #: 17 Eyl 2026: köprü kipinde Mac ağacı KOD taşımaz. "önceki işlerdir, silme" uyarısı
  #: 423 bayat kopyanın birikmesine göz yumdu; kirli ağaç artık DUR sinyalidir.
  if [ "$mod" = kopru ]; then
    [ "${kirli:-0}" -gt 3 ] && printf -- '- 🔴 Mac ağacında %s değişik dosya var. Köprü kipinde Mac'"'"'te kod olmaz: bu dosyalara **dokunma, üstüne yazma, sunucuya taşıma**; rapora "Mac ağacı kirli" yaz ve kodu yalnız sunucuda değiştir.\n' "$kirli"
  else
    [ "${kirli:-0}" -gt 3 ] && printf -- '- Çalışma ağacında %s değişik dosya var — önceki işlerdir, **silme, geri alma.**\n' "$kirli"
  fi
  notdosya="$PROFILLER/$p.gemini-not.md"; [ -f "$notdosya" ] && cat "$notdosya"
  return 0; }

prompt_uret(){
mkdir -p "$CIKTI_DIZIN"
{
cat <<'BAS'
Sen dört projenin UYGULAYICISISIN. Kod yazacaksın. Kullanıcıya soru sormadan,
onay beklemeden, uzun süre çalışacaksın. Baştan sona oku, sonra başla.

# DURUM — döngüler zaten koşuyor, BAŞLATMA

Döngüleri kullanıcı kurdu. Her birinin faz hedefi, tur tavanı ve bekleyen kutusu
kendi logunda yazar; bu belgede tur numarası YOKTUR, hep logdan oku.
**Hiçbir başlatma komutu çalıştırma** (`divan dongu faz`, `divan dongu baslat`, `divan dongu gemini`).
Ayakta olduklarını görmek için: `pgrep -fl scripts/tur-dongu`

# ÇALIŞMA DÖNGÜN — bunu tekrarla, durma

1. Bekleyen kutuyu bul:

       tail -n 15 /tmp/tur-PROJEA.log /tmp/tur-PROJEF.log /tmp/tur-PROJED.log /tmp/tur-PROJEC.log

   Kutu şuna benzer:

       ╔══ ELLE TUR ══╗
         Oku      : prompts/ACTIVE_TURN.md
         Yaz      : reports/..._raporu.md
       ╚══════════════╝

2. O projenin kökünde `prompts/ACTIVE_TURN.md` dosyasını baştan sona oku.
3. Promptta yazan işi yap, en fazla 3 atomik iş. Kasten bozma adımı varsa gerçekten
   uygula: testi kırmızıya düşür, gör, geri al.
4. Kabul kapısındaki komutu **çalıştır**, gerçek sayıyı gör.
5. Raporu **yalnız** kutudaki `Yaz` satırındaki dosyaya, **harfi harfine o adla** yaz.
   Prompt adını ya da kendi seçtiğin adı kullanma. Raporda: FAZ_ID, değişen dosyalar,
   kabul kapısının gerçek çıktısı, kasten bozma kanıtı, sapmalar, "ölçülmedi"ler.
6. **Sormadan** 1. adıma dön.

Hiçbir kutu beklemiyorsa inceleyiciler çalışıyordur: tek bir `sleep 60`, sonra 1. adım.
Aynı bekleme komutunu art arda ikiden fazla koşma; logun son satırını oku.
Süreç numarası (PID) izleme.

# KULLANICIYA YAZMA

**Kullanıcıya mesaj yazdığın an oturumun DURUR.** Soru, özet, "devam ediyorum" —
hiçbiri. Ölçüldü 13 Eyl 2026: tur sonunda "devam edeyim mi?" soruldu, yedi saat iş
yapılmadı, iki döngü süre dolup kapandı. Dört logda da `bitti ·` görene ve
`pgrep -fl scripts/tur-dongu` boş dönene kadar kullanıcıya hiçbir şey yazma.

# YALNIZ ŞU DURUMLARDA O PROJEYİ BIRAK

- Logda hata, `kota` ya da `DURUŞ` satırı var.
- Prompt çelişkili ya da eksik.

Yalnız o projeyi bırak, **diğerlerine sessizce devam et.** Sebebini en sondaki özete yaz.

# MUTLAK KURALLAR

1. **`.tur-faz-sonuc` YAZMA**, ne Mac'te ne sunucuda. Fazın bittiğine inceleyici karar verir.
2. **Döngüleri öldürme, yeniden başlatma.**
3. **`YOL_HARITASI.md`'ye ve `prompts/` altına dokunma.** Kabul satırı yanlış görünse
   bile düzeltme; rapora yaz.
4. Testleri geçsin diye değiştirme. Kırmızıysa sebebini rapora yaz.
5. Parola, anahtar, kimlik **değeri** hiçbir dosyaya, loga, rapora yazılmaz.
6. İzinli yolların dışına dosya koyma, dal değiştirme, push ve deploy yok.
7. Commit kuralı projeye göre değişir, aşağıda her projede yazıyor.
8. **`Bilincli-Silme:` / `Kapi-Degisikligi:` satırı YAZMA.** Beyan insan kararıdır;
   gözetimsiz koşuda döngüyü kalıcı durdurur (`.tur-KAPI-DUR`). Kapı commit'i
   durdurursa kodu düzelt; silme gerekiyorsa dur ve rapora "insan kararı gerekiyor" yaz.
9. **Kapıyı gevşetme:** bağsız listesine/borca satır ekleme, borç tarihini uzatma,
   kanca/nöbetçi/kilitli dosya değiştirme, `--no-verify` kullanma yok.
10. **Yeni modül = aynı değişiklikte bağlantı.** Yalnız kendi testinden çağrılan kod bitmiş
   sayılmaz.

BAS
printf '# PROJELER — %s tarihinde defterlerden üretildi\n\n' "$(date '+%d %b %Y %H:%M')"
for p in $PROJELER; do printf '## %s\n' "$p"; durum_yaz "$p"; printf '\n'; done
cat <<'SON'
# BAĞLAMINI KORU — uzun sürecek

Her turdan sonra en fazla tek satır: `PROJE TurNN · FNN · kapı N passed`. Tablo,
başlık, emoji yok. Logları `tail -n 15` ile oku. Oturum kapanırsa kullanıcı bu metni
yeni oturuma aynen yapıştırır; kaldığın yeri loglardan bulursun.

# DÖRDÜ DE BİTİNCE — önce ölç, sonra tek mesaj yaz

1. Her proje için `divan dongu yol <PROJE>`: kapandı diyeceğin fazın başında `[x]` gör.
   Tik yoksa "mühürsüz" de.
2. Her logda ara, çıkan her satırı yaz:
   `grep -E 'SAĞLIK UYARISI|karar yazılmadı|DURUŞ|işlenemedi|ROL İHLALİ|İZİN DIŞI|RAPOR ADI YANLIŞ|KAPI' /tmp/tur-<PROJE>.log`
3. Rapor yollarını `ls` ile doğrula, tahmin etme.

Sonra proje başına tek satır: kaç tur, hangi fazlar `[x]`, bıraktığın proje ve
sebebi, logun `bitti ·` satırındaki süre ve maliyet. "Onaylandı" deme.

Şimdi 1. adımdan başla.
SON
} > "$HEDEF"
echo "prompt: ${HEDEF/#$HOME/~} ($(wc -c < "$HEDEF" | tr -d ' ') bayt)"
}

baslat(){
  local FAZ="${1:-}" KURU=0 ZORLA=0; shift || true
  for a in "$@"; do case "$a" in --kuru) KURU=1;; --zorla) ZORLA=1;; *) kullanim;; esac; done
  case "$FAZ" in ''|*[!0-9]*) kullanim;; esac; [ "$FAZ" -ge 1 ] || kullanim
  local YEDEK=$(( (FAZ + 3) / 4 )); [ "$YEDEK" -lt 2 ] && YEDEK=2
  echo "hedef: proje başına $FAZ faz · tur tavanı $((FAZ + YEDEK)) · uygulayıcı Gemini (elle tur) · inceleyici profilden"

  # 1) GUVENLIK: yarim is varsa durdurma. Kutudaki rapor yazilmis ama dongu henuz
  #    islememisse ya da inceleyici o projede calisiyorsa, oldurmek o turun
  #    kararini kaybettirir (olculdu 12 Eyl 2026, PROJEA F60).
  local p kok y engel=0 pidler
  for p in $PROJELER; do
    kok=$(alan "$p" TUR_KOK); [ -d "$kok" ] || { echo "  ✗ $p: kök yok: $kok"; engel=1; continue; }
    pidler=$(dongu_pidleri "$p")
    if [ -n "$pidler" ]; then
      y=$( { grep -E '^[[:space:]]+Yaz[[:space:]]+:' "/tmp/tur-$p.log" 2>/dev/null || true; } | tail -1 | sed 's/.*: //')
      if [ -n "$y" ] && [ -s "$kok/$y" ]; then echo "  ✗ $p: $y yazılmış, döngü henüz işlemedi — bekle"; engel=1; fi
      if inceleyici_kosuyor "$p"; then echo "  ✗ $p: inceleyici şu an çalışıyor — bitmesini bekle"; engel=1; fi
    fi
    local k; k=$( { "$YH" --dosya "$(yolh_of "$p")" sonraki -n "$FAZ" --liste 2>/dev/null || true; } | { grep -c '·' || true; } )
    printf '  · %-11s koşan döngü: %-3s koşulabilir faz: %s%s\n' "$p" "$(printf '%s' "$pidler" | wc -w | tr -d ' ')" "${k:-0}" \
      "$([ "${k:-0}" -lt "$FAZ" ] && echo "  ⚠ hedeften az, iş bitince temiz durur" || true)"
  done
  if [ "$engel" = 1 ] && [ "$ZORLA" = 0 ]; then echo "REDDEDİLDİ: yarım iş var. Bitince yeniden dene ya da --zorla."; exit 3; fi
  [ "$KURU" = 1 ] && { echo "(--kuru: hiçbir şey durdurulmadı, başlatılmadı)"; exit 0; }

  # 2) DURDUR — once cocuklari (bekle.sh), sonra donguyu
  local damga pid c
  damga=$(date +%Y%m%d-%H%M%S)
  for p in $PROJELER; do
    for pid in $(dongu_pidleri "$p"); do
      for c in $(pgrep -P "$pid" 2>/dev/null || true); do kill "$c" 2>/dev/null || true; done
      kill "$pid" 2>/dev/null || true
    done
  done
  sleep 2

  # 3) KUR — Gemini elle-tur, inceleyici PROFİLDEN, 24 saat kutu bekleme
  # ⚠️ 17 Eyl 2026: inceleyici burada SABİT yazılıydı (opencode + glm-5.3) ve profildeki
  # ayarı EZİYORDU; profilde DeepSeek seçilse bile paket başka modeli koşturuyordu.
  for p in $PROJELER; do
    kok=$(alan "$p" TUR_KOK)
    p_inc=$(alan "$p" TUR_INCELEYICI_RUNNER); p_mod=$(alan "$p" TUR_INCELEYICI_MODEL)
    [ -n "$p_inc" ] || p_inc="$KOK/runners/openclaw-inceleyici.sh"
    [ -n "$p_mod" ] || p_mod="qwen-token-plan/deepseek-v4.1-flash"
    printf '  · %-11s inceleyici: %s · %s\n' "$p" "$(basename "$p_inc")" "$p_mod"
    [ -f "/tmp/tur-$p.log" ] && cp "/tmp/tur-$p.log" "/tmp/tur-$p.log.$damga"
    ( cd "$kok" && TUR_UYGULAYICI_RUNNER="$KOK/runners/bekle.sh" TUR_BEKLE_ETIKET="Gemini" TUR_BEKLE_DK=1440 \
        TUR_INCELEYICI_RUNNER="$p_inc" TUR_INCELEYICI_MODEL="$p_mod" \
        TUR_FAZ_YEDEK="$YEDEK" nohup "$KOK/bin/tur" faz "$p" "$FAZ" --dk 2880 \
        > "/tmp/tur-$p.log" 2>&1 < /dev/null & )
  done
  echo "kuruldu · eski loglar: /tmp/tur-*.log.$damga"

  # 4) DOGRULA — dongu ayakta mi, reddedildi mi
  local i s
  for i in $(seq 1 24); do
    s=0; for p in $PROJELER; do grep -qE 'başladı|devralma kendiliğinden|REDDEDİLDİ' "/tmp/tur-$p.log" 2>/dev/null && s=$((s+1)); done
    [ "$s" -ge "$(printf '%s\n' $PROJELER | wc -w | tr -d ' ')" ] && break; sleep 5
  done
  for p in $PROJELER; do
    if grep -q 'REDDEDİLDİ' "/tmp/tur-$p.log" 2>/dev/null; then
      printf '  ✗ %-11s REDDEDİLDİ — %s\n' "$p" "$(grep -m1 '✗' "/tmp/tur-$p.log" | sed 's/^ *//' | cut -c1-90)"
    elif grep -q 'devralma kendiliğinden' "/tmp/tur-$p.log" 2>/dev/null && ! grep -q 'başladı' "/tmp/tur-$p.log"; then
      printf '  · %-11s devral koşuyor (inceleyici önce son raporu işliyor)\n' "$p"
    else
      printf '  ✓ %-11s %s\n' "$p" "$( { grep -E 'başladı' "/tmp/tur-$p.log" || true; } | tail -1 | grep -oE 'tavan=.*' )"
    fi
  done
  prompt_uret
}

case "${1:-}" in
  baslat) shift; baslat "$@" ;;
  devam)  prompt_uret ;;
  *)      kullanim ;;
esac
