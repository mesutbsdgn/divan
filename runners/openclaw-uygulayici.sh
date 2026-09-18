#!/usr/bin/env bash
# UYGULAYICI adaptörü — OpenClaw izole ajanı (DeepSeek · Qwen · GLM). 18 Eyl 2026.
#
# Adaptör sözleşmesi: $1=okunacak prompt dosyası  $2=yazılacak rapor dosyası
# Çıkış: 0=tamam  2=kota  3=hata  5=kimlik  6=süre aşımı
#
# ⚠️⚠️ NİÇİN VAR. `openclaw-inceleyici.sh` başlığındaki "OpenClaw ajanı DOSYA YAZAMIYOR"
# ölçümü 9 Eyl 2026'ya aittir ve 2026.9.1 sürümünde ARTIK GEÇERSİZDİR: 18 Eyl 2026'da
# ölçüldü — `openclaw agent` kabuk ve dosya araçlarını taşıyor (dizin listeledi, dosya
# yazdı, `git rev-parse` koşturdu, sayıları doğru bildirdi). Tek gerçek sınır ÇALIŞMA
# DİZİNİDİR: ajan cwd'yi yok sayar, kendi workspace'inde çalışır. Bu yüzden uygulayıcı
# rolü ancak depoya bağlı bir İZOLE AJAN ile mümkündür:
#
#   openclaw agents add <ad> --non-interactive --workspace <depo> --model <model>
#
# Adaptör o ajanı `--agent` ile çağırır; workspace = depo olduğu için ajan kodu doğru
# ağaçta yazar. Ajan adı TUR_OPENCLAW_AJAN ile verilir; verilmezse rol reddedilir —
# varsayılan `main` ajanı ~/.openclaw/workspace'te çalışır ve iş SESSİZCE yanlış yere
# yazılır (D12: bir ajan başarısız olduğunda önce hangi araçlara sahip olduğu ölçülür).
#
# İZOLE AJAN DOĞRULANDI (18 Eyl 2026, PROJED): ajan `pwd` ile depo kökünü bildirdi,
# dalı doğru okudu ve GÖRELİ yolla `.venv/bin/python -m pytest … -q` koşup gerçek
# "12 passed" satırını döndürdü. Yani prompt depoya göreli yollar kullanmaya devam eder.
#
# RAPOR: ajan raporu kendi yazabilir (prompt ona dosya adını söyler). Adaptör turun
# başından beri değişmiş `reports/*_raporu.md` dosyalarını tarar ve EN DOLGUN olanı
# kanonik dosyaya yazar (§1c ikiz rapor hükmü); hiçbiri yoksa sohbet metnini yazar.
#
# KULLANIM ÖLÇÜMÜ: sürücünün tur/token/maliyet tavanları `.tur-kullanim` dosyasından
# beslenir. Dosya yazılmazsa tavanlar SESSİZCE devre dışı kalır — bu yüzden adaptör
# ajan meta'sından (input/output/cacheRead/reasoningTokens/cost) sayaç yazar ve raporun
# sonuna kullanım tablosu ekler. Token planında sağlayıcı maliyet bildirmez (cost=0);
# TUR_FIYAT_GIRDI / TUR_FIYAT_CIKTI verilirse fiyat burada hesaplanır.
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_UYGULAYICI_MODEL:-qwen-token-plan/deepseek-v4.1-flash}"
YEDEK="${TUR_UYGULAYICI_YEDEK:-}"
AJAN="${TUR_OPENCLAW_AJAN:-}"
ZAMAN="${TUR_UYGULAYICI_TIMEOUT:-3600}"
DUSUNME="${TUR_UYGULAYICI_DUSUNME:-medium}"
KOK="${TUR_KOK:-$PWD}"
# 18 Eyl 2026 (PROJEF Tur318, ölçüldü): DeepSeek bir araç sonucundan sonra YALNIZ düşünce
# içeren (metinsiz, araç çağrısız) bir yanıt döndürdü. OpenClaw bunu "tur bitti" sayıp ajanı
# ARAÇSIZ "son cevabı yaz" kipine aldı (günlük: "settled post-tool turn lacked a final answer —
# running isolated finalization"); ajan henüz kod yazmamıştı, araç çağırınca "Tool exec not found"
# aldı ve tur "The tool run finished, but no final summary was produced." ile boş bitti.
# TUR_OPENCLAW_DEVAM=N (varsayılan 0 = eski davranış): bu kesilme yakalanınca AYNI oturum N kez
# "kaldığın yerden devam et" mesajıyla yeniden çağrılır — geçmiş korunur, araçlar geri gelir.
DEVAM="${TUR_OPENCLAW_DEVAM:-0}"
KESILME_IZI="no final summary was produced"

[ -s "$GIRDI" ] || { echo "girdi promptu boş: $GIRDI" >&2; exit 3; }
if [ -z "$AJAN" ]; then
  echo "TUR_OPENCLAW_AJAN tanımsız — izole ajan olmadan uygulayıcı depoya yazamaz" >&2
  echo "kur: openclaw agents add <ad> --non-interactive --workspace '$KOK' --model '$MODEL'" >&2
  exit 3
fi

TMP=$(mktemp); GIRDI_TEMIZ=$(mktemp); DAMGA=$(mktemp)
trap 'rm -f "$TMP" "$GIRDI_TEMIZ" "$DAMGA"' EXIT

# OpenClaw fatal UTF-8 TextDecoder kullandığından girdiyi koru (openclaw.sh ile aynı)
python3 -c 'import sys, pathlib; p=pathlib.Path(sys.argv[1]); data=p.read_bytes().decode("utf-8", errors="replace").encode("utf-8"); pathlib.Path(sys.argv[2]).write_bytes(data)' "$GIRDI" "$GIRDI_TEMIZ"

# Turun başlangıç damgası — rapor taraması bundan sonrasına bakar
touch "$DAMGA"

kos(){   # $1 = model
  local SID; SID=$(uuidgen 2>/dev/null || python3 -c 'import uuid; print(uuid.uuid4())')
  # Her tur TAZE oturum (Fresh Session): eski bağlam taşınmaz, kota şişmez.
  # Devam çağrıları AYNI oturumdadır — tur içi süreklilik, turlar arası değil.
  local MESAJ="$GIRDI_TEMIZ" deneme=0 EK="0 0 0 0 0"
  local DEVAM_MSJ; DEVAM_MSJ=$(mktemp)
  printf '%s\n' "Önceki adımında oturum araçsız özet kipine düştü ve işin YARIDA kesildi; araçların geri geldi." \
    "Kaldığın yerden DEVAM ET ve turu bitir: kodu yaz, commit'le, bash tools/test_uzak.sh ile ölç, raporu yaz." \
    "Daha önce okuduğun dosyaları yeniden okuma; yalnız düzenleyeceğin dosyayı düzenlemeden hemen önce diskten oku." > "$DEVAM_MSJ"
  while :; do
    openclaw agent --agent "$AJAN" --json --timeout "$ZAMAN" --session-id "$SID" \
      --model "$1" --thinking "$DUSUNME" --message-file "$MESAJ" 2>/dev/null \
      | grep -vE '^\[(diagnostic|model-fallback)' \
      | sed -n '/^{/,$p' > "$TMP"
    [ "$deneme" -lt "$DEVAM" ] || break
    # Kesilme mi? Evetse bu çağrının kullanımını biriktir, aynı oturumu sürdür.
    local KES; KES=$(IZ="$KESILME_IZI" EK="$EK" python3 - "$TMP" <<'PYK'
import json, os, sys
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception:
    print("hayir"); sys.exit()
metin = " ".join(p.get("text", "") for p in d.get("result", {}).get("payloads", []) if p.get("text"))
# İki kesilme biçimi (ölçüldü, Tur318/Tur321): (a) OpenClaw araçsız özet kipine düşer ve iz
# metnini basar; (b) koşu doğrudan çıktı tavanında biter (stopReason/finishReason = length).
meta = json.dumps(d.get("result", {}).get("meta", {}) or {})
tavan = '"stopReason": "length"' in meta or '"finishReason": "length"' in meta
if os.environ["IZ"] not in metin and not tavan:
    print("hayir"); sys.exit()
k = ((d.get("result", {}).get("meta", {}) or {}).get("agentMeta", {}) or {}).get("usage", {}) or {}
e = [float(x) for x in os.environ["EK"].split()]
e[0] += int(k.get("input", 0) or 0); e[1] += int(k.get("output", 0) or 0)
e[2] += int(k.get("reasoningTokens", 0) or 0); e[3] += int(k.get("cacheRead", 0) or 0)
e[4] += float(((k.get("cost") or {}).get("total") or 0) or 0)
print("evet " + " ".join(str(x) for x in e))
PYK
)
    [ "${KES%% *}" = "evet" ] || break
    EK="${KES#evet }"; deneme=$((deneme + 1)); MESAJ="$DEVAM_MSJ"
    echo "⚠ kesilme (araçsız özet kipi) — aynı oturum sürdürülüyor ($deneme/$DEVAM)" >&2
  done
  rm -f "$DEVAM_MSJ"

  EK_KULLANIM="$EK" DEVAM_SAYISI="$deneme" \
  KOK="$KOK" DAMGA="$DAMGA" MODEL="$1" \
  FIY_GIRDI="${TUR_FIYAT_GIRDI:-}" FIY_CIKTI="${TUR_FIYAT_CIKTI:-}" \
  python3 - "$TMP" "$CIKTI" <<'PY'
import json, os, pathlib, sys

try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception as e:
    print(f"ayrıştırma hatası: {e}", file=sys.stderr); sys.exit(3)

meta = json.dumps(d.get("result", {}).get("meta", {}))
if "incomplete_turn" in meta or "timeoutPhase" in meta:
    print("uygulayıcı zaman aşımı — TUR_UYGULAYICI_TIMEOUT artır", file=sys.stderr)
    sys.exit(6)

durum = d.get("status")
if durum not in ("ok", "completed"):
    hata = json.dumps(d.get("error", {}))
    dusuk = hata.lower()
    if any(k in dusuk for k in ("quota", "rate limit", "insufficient", "balance", "kota")):
        print(f"kota/bakiye: {hata}", file=sys.stderr); sys.exit(2)
    if any(k in dusuk for k in ("auth", "unauthorized", "credential", "forbidden")):
        print(f"kimlik: {hata}", file=sys.stderr); sys.exit(5)
    print(f"uygulayıcı status={durum!r} error={hata}", file=sys.stderr); sys.exit(3)

sohbet = "\n".join(p.get("text", "") for p in d.get("result", {}).get("payloads", [])
                   if p.get("text"))

# --- ikiz rapor hükmü (§1c): turda değişmiş raporlardan EN DOLGUN olanı seç ---
kok = pathlib.Path(os.environ["KOK"])
damga = pathlib.Path(os.environ["DAMGA"]).stat().st_mtime
aday = []
rapor_dizin = kok / "reports"
if rapor_dizin.is_dir():
    for y in rapor_dizin.glob("*_raporu.md"):
        try:
            st = y.stat()
        except OSError:
            continue
        if st.st_mtime >= damga and st.st_size > 0:
            aday.append((st.st_size, y))

hedef = pathlib.Path(sys.argv[2])
if aday:
    aday.sort(reverse=True)
    boy, en_dolgun = aday[0]
    # Kanonik dosyanın kendisi adaylardan biriyse dokunma
    if en_dolgun.resolve() != hedef.resolve():
        hedef.write_text(en_dolgun.read_text(encoding="utf-8", errors="replace"),
                         encoding="utf-8")
    print(f"rapor: {en_dolgun.name} ({boy} B, {len(aday)} aday)", file=sys.stderr)
elif sohbet.strip():
    hedef.write_text(sohbet, encoding="utf-8")
    print(f"rapor: sohbet metni ({len(sohbet)} B) — ajan dosya yazmadı", file=sys.stderr)
else:
    print("uygulayıcı boş metin döndürdü ve rapor dosyası yazmadı", file=sys.stderr)
    sys.exit(3)

# --- kullanım ölçümü: sürücü tavanları buradan beslenir ---
ajan_meta = (d.get("result", {}).get("meta", {}) or {}).get("agentMeta", {}) or {}
k = ajan_meta.get("usage", {}) or {}
_ek = [float(x) for x in os.environ.get("EK_KULLANIM", "0 0 0 0 0").split()]
taze = int(k.get("input", 0) or 0) + int(_ek[0])
cik = int(k.get("output", 0) or 0) + int(_ek[1])
akil = int(k.get("reasoningTokens", 0) or 0) + int(_ek[2])
oku = int(k.get("cacheRead", 0) or 0) + int(_ek[3])
gir = taze + oku                     # ham toplam (raporda gösterilir)
sayac = taze + cik + akil            # TAVAN buna bakar — önbellek okuması sayılmaz
usd = float(((k.get("cost") or {}).get("total") or 0) or 0) + _ek[4]
fg = float(os.environ.get("FIY_GIRDI") or 0)
fc = float(os.environ.get("FIY_CIKTI") or 0)
if fg or fc:
    usd = taze / 1e6 * fg + (cik + akil) / 1e6 * fc

_dv = os.environ.get('DEVAM_SAYISI', '0')
_devam_notu = f"\nAynı oturumda devam çağrısı: {_dv} (araçsız özet kipi kesilmesi)" if _dv not in ('', '0') else ''
if sayac:
    fiyat_notu = "" if usd else "  ⚠ sağlayıcı maliyet bildirmedi (token planı) — 0 gösterilir"
    with hedef.open("a", encoding="utf-8") as fh:
        fh.write(f"""

---
## Tur kullanımı (otomatik)
| Model | Girdi (önbellek dahil) | Çıktı | Maliyet |
|---|---:|---:|---:|
| {os.environ.get('MODEL', '?')} | {gir:,} | {cik + akil:,} | ${usd:.4f} |

Girdi dökümü: taze {taze:,} · önbellekten okuma {oku:,}
Çıktı dökümü: metin {cik:,} · akıl yürütme {akil:,}
(Tavan sayacı önbellek okumasını saymaz: {sayac:,}){fiyat_notu}{_devam_notu}
""")
    (kok / ".tur-kullanim").write_text(f"{sayac} 0 {usd:.6f}\n", encoding="utf-8")
    print(f"kullanım: ham {gir:,} · sayaç {sayac:,} (taze {taze:,}+çıktı {cik + akil:,}) · ${usd:.4f}",
          file=sys.stderr)
else:
    print("⚠ ajan meta'sında kullanım sayacı yok — tavan bu turda ölçülemedi", file=sys.stderr)
PY
}

kos "$MODEL"; rc=$?
# Kota (2) ve kimlik (5) yedek modelle de düzelmez; yalnız teknik hatada yedeğe geçilir.
if [ "$rc" -eq 3 ] || [ "$rc" -eq 6 ]; then
  if [ -n "$YEDEK" ] && [ "$YEDEK" != "$MODEL" ]; then
    echo "birincil model başarısız (rc=$rc) — yedeğe geçiliyor: $YEDEK" >&2
    # Yedek model başka düşünme düzeyleri kabul edebilir (ölçüldü 18 Eyl: qwen3.8-max yalnız "off").
    # TUR_UYGULAYICI_YEDEK_DUSUNME verilmezse ana düzey kullanılır — davranış ESKİSİ GİBİ.
    DUSUNME="${TUR_UYGULAYICI_YEDEK_DUSUNME:-$DUSUNME}"
    kos "$YEDEK"; rc=$?
  fi
fi
exit $rc
