#!/usr/bin/env bash
# İNCELEYİCİ adaptörü — OpenClaw (DeepSeek · Qwen · GLM) · dosya yazabilir. 17 Eyl 2026.
#
# Adaptör sözleşmesi: $1=talimat dosyası  $2=yazılacak sohbet özeti
# Çıkış: 0=tamam  2=kota  3=hata  5=kimlik  6=süre aşımı
#
# ⚠️⚠️ NİÇİN VAR. OpenClaw ajanı DOSYA YAZAMIYOR (ölçüldü 9 Eyl 2026): `openclaw.sh`
# inceleyici rolünde çağrıldığında sonraki tur promptunu ve faz mührünü ÜRETEMEDİ, döngü
# her turda "karar yazılmadı" ile ilerledi. `tur tani` bunu uyarı olarak basıyordu ama
# uyarı kapı değildir. Araştırma tarafında aynı sınır `openclaw-arastirmaci.sh` içinde
# çözülmüştü: çıktı sohbet metninden kurtarılır ve dosyayı ADAPTÖR yazar. Bu adaptör aynı
# deseni inceleyiciye taşır; böylece uygulayıcı Gemini iken inceleyici ucuz bir model
# (DeepSeek V4.1 Flash · Qwen · GLM) olabilir ve rol ayrımı korunur.
#
# ÇIKTI SÖZLEŞMESİ (adaptör talimatın sonuna kendisi ekler):
#   === DOSYA: <depo köküne göreli yol> ===
#   <içerik>
#   === SON ===
# İzin verilen yollar (başka yol SESSİZCE ATILMAZ, hata verir):
#   prompts/*.md · reports/*.md · ACIK_SORUNLAR.md · CURRENT_STATE.md · ARCHIVE_LOG.md
#   .tur-faz-sonuc · .tur-ozet.md
# YOL_HARITASI.md bilerek YOK: deftere yalnız `yol-haritasi.py` yazar (mühür betiğin işi).
#
#   tur sinav --inceleyici   → ağsız öz sınama (ayrıştırıcı + yol kısıtı)
set -uo pipefail
_TUR_KAYNAK="${BASH_SOURCE[0]}"
while [ -L "$_TUR_KAYNAK" ]; do
  _TUR_BAG=$(readlink "$_TUR_KAYNAK") || exit 2
  case "$_TUR_BAG" in /*) _TUR_KAYNAK="$_TUR_BAG";;
    *) _TUR_KAYNAK="$(dirname "$_TUR_KAYNAK")/$_TUR_BAG";; esac
done
export TUR_BECERI_KOK="${TUR_BECERI_KOK:-$(cd "$(dirname "$_TUR_KAYNAK")/.." && pwd -P)}"
KOKDIZ="${TUR_SKILL:-$TUR_BECERI_KOK}"

ayristir_ve_yaz(){   # $1=model metni  $2=hedef kök  $3=özet çıktısı
  KOK="$2" OZET="$3" python3 - "$1" <<'PY'
import os, pathlib, re, sys
metin = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
kok = pathlib.Path(os.environ["KOK"]).resolve()
IZIN = (re.compile(r"^prompts/[\w.\-]+\.md$"), re.compile(r"^reports/[\w.\-]+\.md$"),
        re.compile(r"^(ACIK_SORUNLAR|CURRENT_STATE|ARCHIVE_LOG)\.md$"),
        re.compile(r"^\.tur-faz-sonuc$"), re.compile(r"^\.tur-ozet\.md$"))
bloklar = re.findall(r"^===\s*DOSYA:\s*(.+?)\s*===\s*$\n(.*?)^===\s*SON\s*===\s*$",
                     metin, re.M | re.S)
yazilan, red = [], []
#: Model adı noktasız ya da ACTIVE_TURN olarak yazabiliyor (ölçüldü 17 Eyl 2026,
#: DeepSeek V4.1 Flash: "tur-faz-sonuc"). Bilinen ad ise DÜZELT, turu düşürme.
ESLER = {"tur-faz-sonuc": ".tur-faz-sonuc", "tur-ozet.md": ".tur-ozet.md"}
atlanan = []
for yol, icerik in bloklar:
    yol = yol.strip().lstrip("./")
    yol = ESLER.get(yol, yol)
    if yol == "prompts/ACTIVE_TURN.md":
        atlanan.append(yol)     # işaretçiyi adaptör kendisi yazar
        continue
    if not any(d.match(yol) for d in IZIN):
        red.append(yol); continue
    hedef = (kok / yol).resolve()
    if not str(hedef).startswith(str(kok) + os.sep):
        red.append(yol); continue
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(icerik, encoding="utf-8")
    yazilan.append(yol)
# Sonraki tur promptu yazıldıysa işaretçiyi adaptör günceller (döngü onu okur).
yeni_prompt = [y for y in yazilan if y.startswith("prompts/") and "ACTIVE_TURN" not in y]
if yeni_prompt:
    en_yeni = sorted(yeni_prompt)[-1]
    (kok / "prompts/ACTIVE_TURN.md").write_text((kok / en_yeni).read_text(encoding="utf-8"),
                                                encoding="utf-8")
    yazilan.append("prompts/ACTIVE_TURN.md (işaretçi)")
ozet = pathlib.Path(os.environ["OZET"])
govde = re.sub(r"^===\s*DOSYA:.*?^===\s*SON\s*===\s*$", "", metin, flags=re.M | re.S).strip()
ozet.write_text((govde or "(özet yok)") + "\n\nYazılan dosyalar: " + ", ".join(yazilan or ["—"]) +
                ("\nADAPTÖR YAZDI (blok atlandı): " + ", ".join(atlanan) if atlanan else "") +
                ("\nREDDEDİLEN yol: " + ", ".join(red) if red else "") + "\n", encoding="utf-8")
print("yazılan: " + ", ".join(yazilan or ["—"]), file=sys.stderr)
if red:
    print("REDDEDİLEN (izinli yol değil): " + ", ".join(red), file=sys.stderr)
    sys.exit(3)
if not yeni_prompt:
    print("inceleyici sonraki tur promptunu YAZMADI (prompts/… bloğu yok)", file=sys.stderr)
    sys.exit(3)
PY
}

[ "${1:-}" = "--kendini-sina" ] && {
  T=$(mktemp -d); mkdir -p "$T/prompts" "$T/reports"
  cat > "$T/model.txt" <<'SINAV'
Kısa özet: F07 mühürlendi.
=== DOSYA: prompts/ZZ_F1_Tur08_konu.md ===
=== BLOK A: ANAYASA ===
sabit
=== BLOK B: TURA ÖZGÜ ===
FAZ_ID: F08
=== SON ===
=== DOSYA: ACIK_SORUNLAR.md ===
- [Tur07] sorun
=== SON ===
=== DOSYA: tur-faz-sonuc ===
F07 bitti · testler 12 passed
=== SON ===
=== DOSYA: prompts/ACTIVE_TURN.md ===
bunu adaptör yazar, blok atlanmalı
=== SON ===
=== DOSYA: ../kacak.md ===
kaçak
=== SON ===
SINAV
  set +e; ayristir_ve_yaz "$T/model.txt" "$T" "$T/ozet.md" 2>"$T/err"; RC=$?; set -e
  gec=0; kal=0
  yok(){ kal=$((kal+1)); printf '  ✗ %s\n' "$1"; }; ok(){ gec=$((gec+1)); printf '  ✓ %s\n' "$1"; }
  [ -s "$T/prompts/ZZ_F1_Tur08_konu.md" ] && ok "prompt dosyası yazıldı" || yok "prompt yazılmadı"
  [ -s "$T/prompts/ACTIVE_TURN.md" ] && ok "işaretçi güncellendi" || yok "işaretçi güncellenmedi"
  grep -q 'Tur07' "$T/ACIK_SORUNLAR.md" 2>/dev/null && ok "açık sorunlar yazıldı" || yok "açık sorunlar yazılmadı"
  [ ! -e "$T/../kacak.md" ] && ok "izinsiz yol yazılmadı" || yok "izinsiz yol YAZILDI"
  grep -q 'REDDEDİLEN' "$T/err" && ok "izinsiz yol hata olarak bildirildi" || yok "izinsiz yol sessizce atıldı"
  grep -q '12 passed' "$T/.tur-faz-sonuc" 2>/dev/null && ok "noktasız 'tur-faz-sonuc' adı düzeltildi" || yok "noktasız karar dosyası yazılmadı"
  grep -q 'FAZ_ID: F08' "$T/prompts/ACTIVE_TURN.md" 2>/dev/null && ok "ACTIVE_TURN bloğu atlandı, işaretçi adaptörden" || yok "ACTIVE_TURN modelden yazıldı"
  [ "$RC" = 3 ] && ok "izinsiz yolda çıkış 3" || yok "izinsiz yolda çıkış $RC"
  cat > "$T/model2.txt" <<'SINAV2'
Yalnız özet yazdım, dosya yok.
SINAV2
  set +e; ayristir_ve_yaz "$T/model2.txt" "$T" "$T/ozet2.md" 2>/dev/null; RC2=$?; set -e
  [ "$RC2" = 3 ] && ok "promptsuz çıktı reddedildi (çıkış 3)" || yok "promptsuz çıktı kabul edildi ($RC2)"
  rm -rf "$T"; printf 'İNCELEYİCİ ADAPTÖR SINAVI: %s geçti · %s kaldı\n' "$gec" "$kal"
  [ "$kal" -gt 0 ] && exit 1; exit 0; }

GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_INCELEYICI_MODEL:-qwen-token-plan/deepseek-v4.1-flash}"
YEDEK="${TUR_INCELEYICI_YEDEK:-$MODEL}"
ZAMAN="${TUR_INCELEYICI_TIMEOUT:-1800}"
# İzole ajan şart (19 Eyl 2026 ölçümü): `openclaw agent --session-id` tek başına
# "Multiple agents are configured... Pass --agent <id>" hatası verir; squash başına
# oturum sahibi açık olmalı. Uygulayıcı adaptörüyle aynı kalıp: TUR_OPENCLAW_AJAN'a düşer.
AJAN="${TUR_INCELEYICI_AJAN:-${TUR_OPENCLAW_AJAN:-}}"
[ -n "$AJAN" ] || { echo "TUR_INCELEYICI_AJAN (ya da TUR_OPENCLAW_AJAN) tanımsız — --agent olmadan inceleyici oturumu açılamaz" >&2; exit 5; }
KOK="${TUR_KOK:-$PWD}"
TMP=$(mktemp); GIRDI_TAM=$(mktemp); ISARET=$(mktemp); trap 'rm -f "$TMP" "$TMP.err" "$GIRDI_TAM" "$ISARET"' EXIT
[ -s "$GIRDI" ] || { echo "girdi talimatı boş: $GIRDI" >&2; exit 3; }

# UTF-8 koru (OpenClaw fatal TextDecoder) + çıktı sözleşmesini talimatın SONUNA ekle.
python3 - "$GIRDI" "$GIRDI_TAM" <<'PY'
import pathlib, sys
ham = pathlib.Path(sys.argv[1]).read_bytes().decode("utf-8", "replace")
sozlesme = """

## ÇIKTI SÖZLEŞMESİ — DOSYAYI SEN YAZMIYORSUN, BLOK YAZIYORSUN

Bu oturumda dosya sistemine erişimin YOK. Yazman gereken her dosyayı cevabının içinde
tam olarak şu blokla ver; blok dışındaki metin yalnız kısa özettir:

=== DOSYA: prompts/<PROJE>_<FAZ>_Tur<NN>_<konu>.md ===
<promptun tam metni>
=== SON ===

=== DOSYA: ACIK_SORUNLAR.md ===
<dosyanın TAM yeni hâli>
=== SON ===

Kurallar:
- Sonraki tur promptu ZORUNLUDUR; `prompts/…` bloğu yoksa turun çıktısı reddedilir.
- `prompts/ACTIVE_TURN.md` yazma: adaptör işaretçiyi kendisi günceller.
- İzinli yollar: `prompts/*.md`, `reports/*.md`, `ACIK_SORUNLAR.md`, `CURRENT_STATE.md`,
  `ARCHIVE_LOG.md`, `.tur-faz-sonuc`, `.tur-ozet.md`. Başka yol yazarsan tur REDDEDİLİR.
- `YOL_HARITASI.md`'yi ASLA yazma: deftere yalnız betik yazar. Faz kararını `.tur-faz-sonuc`
  bloğuna tek satır olarak yaz (`F12 bitti · <kanıt>` ya da `F12 devam · <sebep>`).
- Dosyanın TAM hâlini ver, yama/parça verme.
"""
pathlib.Path(sys.argv[2]).write_text(ham + sozlesme, encoding="utf-8")
PY

kos(){
  local SID; SID=$(uuidgen 2>/dev/null || python3 -c 'import uuid; print(uuid.uuid4())')
  openclaw agent --agent "$AJAN" --json --timeout "$ZAMAN" --session-id "$SID" --model "$1" \
    --message-file "$GIRDI_TAM" 2>"$TMP.err" \
    | grep -vE '^\[(diagnostic|model-fallback)' | sed -n '/^{/,$p' > "$TMP"
  python3 - "$TMP" "$TMP.metin" <<'PY'
import json, pathlib, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception as e:
    print(f"ayrıştırma hatası: {e}", file=sys.stderr); sys.exit(3)
meta = json.dumps(d.get("result", {}).get("meta", {}))
if "incomplete_turn" in meta or "timeoutPhase" in meta:
    print("inceleyici zaman aşımı — TUR_INCELEYICI_TIMEOUT artır", file=sys.stderr); sys.exit(6)
if d.get("status") not in ("ok", "completed"):
    hata = json.dumps(d.get("error", {}))
    kod = 2 if any(k in hata.lower() for k in ("quota", "rate", "limit")) else (
          5 if any(k in hata.lower() for k in ("auth", "credential", "unauthorized")) else 3)
    print(f"inceleyici status={d.get('status')!r} error={hata[:200]}", file=sys.stderr); sys.exit(kod)
t = "\n".join(p.get("text", "") for p in d.get("result", {}).get("payloads", []) if p.get("text"))
if not t.strip():
    print("inceleyici boş metin döndürdü", file=sys.stderr); sys.exit(3)
pathlib.Path(sys.argv[2]).write_text(t, encoding="utf-8")
PY
}

SON_RC=3   # son modelin başarısızlık kodu; kota (2) döngü sonunda KORUNUR (eskiden hep 3'e düşüyordu)
for M in "$MODEL" "$YEDEK"; do
  kos "$M"; RC=$?
  if [ "$RC" != 0 ]; then
    SON_RC=$RC
    echo "inceleyici modeli başarısız ($M · rc=$RC)" >&2
    [ "$RC" = 5 ] && exit 5
    continue
  fi
  ayristir_ve_yaz "$TMP.metin" "$KOK" "$CIKTI" && exit 0
  # 19 Eyl 2026 — ARAÇLI İNCELEYİCİ İSTİSNASI (ölçüldü: PROJEF Tur338/F250, qwen3.8-flash).
  # Bu ajanın DOSYA YAZMA yetkisi var; blok sözleşmesini kullanmak yerine dosyaları
  # (yeni prompt + .tur-faz-sonuc + ACIK_SORUNLAR + CURRENT_STATE) DOĞRUDAN yazabiliyor.
  # Kural: KANIT DİSKTE VARSA tur geçerlidir.
  _yeni=$(find "$KOK/prompts" -maxdepth 1 -name '*.md' -newer "$ISARET" ! -name 'ACTIVE_TURN.md' 2>/dev/null | head -1)
  if [ -n "$_yeni" ] && [ -s "$KOK/.tur-faz-sonuc" ]; then
    echo "inceleyici dosyaları DOĞRUDAN yazdı (blok yok) — kabul: $(basename "$_yeni")" >&2
    [ -f "$KOK/prompts/ACTIVE_TURN.md" ] && cmp -s "$_yeni" "$KOK/prompts/ACTIVE_TURN.md" \
      || cp "$_yeni" "$KOK/prompts/ACTIVE_TURN.md"
    [ -s "$CIKTI" ] || printf 'İnceleyici dosyaları doğrudan yazdı (blok sözleşmesi kullanılmadı).\nYeni prompt: %s\nKarar: %s\n' \
      "$(basename "$_yeni")" "$(head -1 "$KOK/.tur-faz-sonuc")" > "$CIKTI"
    exit 0
  fi
  # 19 Eyl 2026 — BLoK YOK + DOSYA YOK: model yalnız özet yazdı (ölçüldü, aynı gün ikinci
  # devral). Eskiden burada düşüyorduk; artık YEDEK modele bir şans verilir (yeni $ISARET
  # ile), yoksa yine düşer.
  echo "inceleyici $M artefakt üretmedi (blok yok, yeni dosya yok) — yedek denenecek" >&2
  SON_RC=3
  : > "$ISARET"
done
# Son denenen model kotadaysa çağıran 2 görmeli (kota davranışı: bekle/yedek rota); diğer her şey 3.
if [ "$SON_RC" = 2 ]; then
  echo "inceleyici: her iki model de kota/limit nedeniyle başarısız — rc=2" >&2
  exit 2
fi
echo "inceleyici ne blok ne dosya üretti — tur düştü" >&2
exit 3
