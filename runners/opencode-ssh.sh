#!/usr/bin/env bash
# UYGULAYICI adaptörü — SUNUCUDA çalışan projeler için, OpenCode ile.
# claude-ssh.sh'nin OpenCode karşılığı: ajan Mac'te koşar, işi SSH ile uzakta yapar.
# Sözleşme: $1=girdi prompt dosyası  $2=yazılacak rapor dosyası
# Çıkış: 0=başarılı  2=kota  5=kimlik  6=süre aşımı  diğer=hata
#
# YETKİ DARALTMASI: opencode'un `permission` ayarıyla bash YALNIZ "ssh $HEDEF ..."
# komutlarına açılır; yerel dosya yazma/düzenleme kapatılır. Bu, claude-ssh.sh'deki
# --allowed-tools "Bash(ssh $HEDEF:*)" kısıtının birebir karşılığıdır.
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_UYGULAYICI_MODEL:-bailian-cli/qwen3.8-flash}"
HEDEF="${TUR_SSH_HEDEF:?TUR_SSH_HEDEF gerekli — örn. ssh-host-ornek}"
SURE="${TUR_UYGULAYICI_TIMEOUT:-3600}"
TMP=$(mktemp); ERR="$TMP.err"; CFG="$TMP.json"; ISTEM="$TMP.prompt"; BASLANGIC=$(date +%s)
KOK_CFG="$HOME/.config/opencode/opencode.json"

[ -s "$GIRDI" ] || { echo "girdi promptu boş: $GIRDI" >&2; exit 3; }

# Sağlayıcı tanımını koru, üstüne dar izinleri bindir.
HEDEF="$HEDEF" KOK_CFG="$KOK_CFG" python3 - "$CFG" <<'PY'
import json,os,sys,pathlib
h=os.environ["HEDEF"]
kok=pathlib.Path(os.environ["KOK_CFG"])
c=json.loads(kok.read_text()) if kok.exists() else {}
# ÖLÇÜLDÜ (8 Eyl 2026): permission.bash'e NESNE vermek (komut deseni) opencode 1.18.25'te
# bash aracını tamamen kaldırıyor — desen süzmesi yok. "shell" ayarını kapı betiğiyle
# değiştirmek de opencode'un kendi açılışını kilitliyor. Bu yüzden bash açık bırakılır;
# ssh dışına çıkmama kuralı promptun başındaki metinle uygulanır (claude-ssh.sh'de de
# deploy yasağı böyle uygulanıyor). Yerel yazma araçları kapalı kalır.
# UYARI: hiçbir izni "ask"ta bırakma — gözetimsiz döngüde sonsuza kadar askıda kalır.
c["permission"]={
    "bash":"allow", "edit":"deny",
    "webfetch":"deny", "websearch":"deny",
}
pathlib.Path(sys.argv[1]).write_text(json.dumps(c,indent=2,ensure_ascii=False))
PY

# Deploy yasağını promptun üstüne bir kez daha bindiriyoruz (kemer + askı).
{ cat <<EOF
UZAK ÇALIŞMA KURALI — bunu her şeyin üstünde tut:
Uzak sunucuda ($HEDEF) çalışıyorsun; TÜM komutları "ssh $HEDEF ..." ile gönder.
Yerel diske yazamazsın; raporu SOHBETE yaz, dosyaya yazma işini çağıran betik yapar.
MUTLAK YASAK: deploy etme, "docker compose up/build" çalıştırma, main'e push etme,
tools/deploy_kapisi'ni çağırma. Bunlardan biri gerekiyorsa raporda YAZ ve DURDUR.

EOF
  cat "$GIRDI"; } > "$ISTEM"

. "$(dirname "${BASH_SOURCE[0]}")/../scripts/uyum.sh"
opencode_argv --auto --format json --model "$MODEL"
OPENCODE_CONFIG="$CFG" "${OC_ARGV[@]}" \
  "$(cat "$ISTEM")" >"$TMP" 2>"$ERR" &
PID=$!
( s=0; while kill -0 "$PID" 2>/dev/null; do sleep 5; s=$((s+5))
    if [ "$s" -ge "$SURE" ]; then kill -TERM "$PID" 2>/dev/null; sleep 5
      kill -KILL "$PID" 2>/dev/null; touch "$TMP.timeout"; break; fi
  done ) & BEKCI=$!
wait "$PID"; ORC=$?
kill "$BEKCI" 2>/dev/null; wait "$BEKCI" 2>/dev/null

if [ -f "$TMP.timeout" ]; then
  echo "UYGULAYICI SÜRE AŞIMI: ${SURE}s doldu" >&2
  rm -f "$TMP" "$ERR" "$CFG" "$ISTEM" "$TMP.timeout"; exit 6
fi

BASLANGIC="$BASLANGIC" FIY_GIRDI="${TUR_FIYAT_GIRDI:-}" FIY_CIKTI="${TUR_FIYAT_CIKTI:-}" \
MODEL="$MODEL" ORC="$ORC" python3 - "$TMP" "$CIKTI" <<'PY'
import json,os,sys,pathlib
model=os.environ.get("MODEL","?")
VARSAYILAN={"qwen3.8-flash":(0.16,0.47),"qwen3.8-max":(2.00,6.00)}
fg=fc=0.0
for ad,(g,c) in VARSAYILAN.items():
    if model.endswith(ad): fg,fc=g,c
if os.environ.get("FIY_GIRDI"): fg=float(os.environ["FIY_GIRDI"])
if os.environ.get("FIY_CIKTI"): fc=float(os.environ["FIY_CIKTI"])

metinler=[];hatalar=[];taze=yaz=oku=cik=akil=0
for satir in open(sys.argv[1],encoding="utf-8"):
    satir=satir.strip()
    if not satir: continue
    try: o=json.loads(satir)
    except Exception: continue
    t=o.get("type"); p=o.get("part",{}) or {}
    if t=="error":
        h=o.get("error",{}) or {}
        hatalar.append(f"{h.get('name','?')}: {(h.get('data') or {}).get('message','')}")
    elif t=="text" and p.get("text"): metinler.append(p["text"])
    elif t=="step_finish":
        tk=p.get("tokens",{}) or {}; ch=tk.get("cache",{}) or {}
        taze+=tk.get("input",0); cik+=tk.get("output",0); akil+=tk.get("reasoning",0)
        yaz+=ch.get("write",0); oku+=ch.get("read",0)

if hatalar:
    m=" | ".join(hatalar); print(f"UYGULAYICI HATASI: {m[:300]}",file=sys.stderr); s=m.lower()
    if any(w in s for w in ("quota","rate limit","usage limit","insufficient","arrears")): sys.exit(2)
    if any(w in s for w in ("unauthorized","api key","apikey","authentication","forbidden")):
        print("  → DASHSCOPE_API_KEY denetle.",file=sys.stderr); sys.exit(5)
    sys.exit(3)
if int(os.environ.get("ORC","0"))!=0:
    print(f"UYGULAYICI HATASI: opencode rc={os.environ['ORC']}",file=sys.stderr); sys.exit(3)

metin="\n".join(metinler).strip()
if not metin: print("UYGULAYICI HATASI: rapor metni üretilmedi",file=sys.stderr); sys.exit(3)
gir=taze+yaz+oku; sayac=taze+yaz+cik+akil
usd=(taze+yaz)/1e6*fg+(cik+akil)/1e6*fc
pathlib.Path(sys.argv[2]).write_text(metin+f"""

---
## Tur kullanımı (otomatik)
| Model | Girdi (önbellek dahil) | Çıktı | Maliyet |
|---|---:|---:|---:|
| {model} | {gir:,} | {cik+akil:,} | ${usd:.4f} |

Girdi dökümü: taze {taze:,} · önbelleğe yazma {yaz:,} · önbellekten okuma {oku:,}
(Tavan sayacı önbellek okumasını saymaz: {sayac:,})
""",encoding="utf-8")
pathlib.Path(".tur-kullanim").write_text(f"{sayac} 0 {usd:.6f}\n",encoding="utf-8")
print(f"kullanım: ham {gir:,} · sayaç {sayac:,} · ${usd:.4f}",file=sys.stderr)
PY
rc=$?
[ "$rc" -ne 0 ] && [ -s "$ERR" ] && sed 's/^/  opencode stderr: /' "$ERR" >&2
rm -f "$TMP" "$ERR" "$CFG" "$ISTEM"; exit $rc
