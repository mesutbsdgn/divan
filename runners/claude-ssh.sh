#!/usr/bin/env bash
# Uygulayıcı adaptörü — SUNUCUDA çalışan projeler için.
# Ajan Mac'te koşar, işi SSH ile uzak sunucuda yapar.
# Araç yetkisi bilerek dar: yalnız tanımlı SSH hedefi + köprü dosyaları.
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_UYGULAYICI_MODEL:-sonnet}"
HEDEF="${TUR_SSH_HEDEF:?TUR_SSH_HEDEF gerekli — örn. ssh-host-ornek}"
IZIN="${TUR_IZIN:-acceptEdits}"
TMP=$(mktemp); BASLANGIC=$(date +%s)

# Deploy yasağını promptun üstüne bir kez daha bindiriyoruz (kemer + askı).
EK="Uzak sunucuda ($HEDEF) çalışıyorsun; komutları 'ssh $HEDEF' ile gönder.
MUTLAK: deploy etme, 'docker compose up/build' çalıştırma, main'e push etme,
tools/deploy_kapisi'ni çağırma. Bunlar gerekiyorsa raporda YAZ ve DURDUR.
Raporu stdout'a yaz; dosya yazma işini çağıran betik yapar."

claude -p --output-format json --model "$MODEL" --permission-mode "$IZIN" \
  --append-system-prompt "$EK" \
  --allowed-tools "Bash(ssh $HEDEF:*)" "Read" "Grep" "Glob" \
  < "$GIRDI" > "$TMP" 2>"$TMP.err"

BASLANGIC="$BASLANGIC" python3 - "$TMP" "$CIKTI" <<'PY'
import json,sys,pathlib
try: d=json.load(open(sys.argv[1]))
except Exception as e: print(f"ayrıştırma hatası: {e}",file=sys.stderr); sys.exit(3)
if d.get("is_error"):
    s=json.dumps(d)[:400].lower()
    sys.exit(2 if any(w in s for w in ("quota","rate limit","usage limit")) else 3)
u=d.get("usage",{}) or {}
taze=u.get("input_tokens",0); yaz=u.get("cache_creation_input_tokens",0)
oku=u.get("cache_read_input_tokens",0); cik=u.get("output_tokens",0)
gir=taze+yaz+oku; sayac=taze+yaz+cik
c=d.get("total_cost_usd",0) or 0; n=d.get("num_turns",0)
mdl=next(iter(d.get("modelUsage",{})),"?")
govde=(d.get("result") or "")

# Ajan raporu zaten diske yazdiysa onu EZME; sohbet metni cogu kez kisa ozettir.
# Olculmus vaka (9 Eyl 2026, PROJEA Tur25): kanonik dosyaya 1445 B ozet yazildi,
# ajanin yazdigi asil rapor 6555 B idi; inceleyici kaniti gormeden dogruladi.
import os
p=pathlib.Path(sys.argv[2])
adaylar=[p.read_text(encoding="utf-8") if p.exists() else "", govde]
bas=float(os.environ.get("BASLANGIC","0"))
rd=pathlib.Path("reports")
if rd.is_dir():
    for f in rd.glob("*_raporu.md"):
        try:
            if f.stat().st_mtime >= bas: adaylar.append(f.read_text(encoding="utf-8"))
        except Exception: pass
govde = max(adaylar, key=len)
if not govde.strip():
    print("UYGULAYICI HATASI: ne rapor dosyasi ne sohbet metni uretildi", file=sys.stderr); sys.exit(3)

pathlib.Path(sys.argv[2]).write_text(govde+f"""

---
## Tur kullanımı (otomatik)
| Model | Girdi (önbellek dahil) | Çıktı | İç tur | Maliyet |
|---|---:|---:|---:|---:|
| {mdl} | {gir:,} | {cik:,} | {n} | ${c:.4f} |

Girdi dökümü: taze {taze:,} · önbelleğe yazma {yaz:,} · önbellekten okuma {oku:,}
(Tavan sayacı: {sayac:,})
""", encoding="utf-8")
pathlib.Path(".tur-kullanim").write_text(f"{sayac} 0 {c}\n", encoding="utf-8")
print(f"kullanım: sayaç {sayac:,} · ${c:.4f} · {n} iç tur", file=sys.stderr)
PY
rc=$?; rm -f "$TMP" "$TMP.err"; exit $rc
