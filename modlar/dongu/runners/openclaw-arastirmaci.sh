#!/usr/bin/env bash
# ARAŞTIRMACI / PLANCI adaptörü — OpenClaw ile.
#
# Adaptör sözleşmesi: $1=girdi prompt dosyası  $2=yazılacak sohbet özeti
# Çıkış: 0=tamam  2=kota  3=hata  5=kimlik  6=süre aşımı
#
# ⚠️ ÖLÇÜLMÜŞ SINIR (9 Eyl 2026, tur döngüsü): OpenClaw ajanı DOSYA YAZAMADIĞI için
# inceleyici rolünde sonraki promptu üretememişti. Araştırma tarafında aynı sınır
# geçerlidir: ajan `eksen-<slug>.md` / `yeni-fazlar.md` dosyasını KENDİSİ yazamazsa
# bu adaptör çıktıyı sohbet metninden kurtarır ve hedef dosyaya kendisi yazar.
# Hedef yol promptun içinde yazılıdır; buradan okunur.
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_ARASTIRMA_MODEL:?TUR_ARASTIRMA_MODEL gerekli}"
ZAMAN="${TUR_ARASTIRMA_TIMEOUT:-1800}"
# ÖLÇÜLDÜ 21 Eyl 2026 (PROJEC): birden çok ajan tanımlıysa `openclaw agent` sahipsiz tur
# kabul etmiyor — "Multiple agents are configured, but agent turn has no explicit owner".
# Uygulayıcı ve inceleyici adaptörleri `--agent` veriyordu, araştırmacı VERMİYORDU; bu yüzden
# araştırma turu çoklu ajan kurulumunda hiç koşamıyordu. Aynı kalıp buraya da kondu.
AJAN="${TUR_ARASTIRMA_AJAN:-${TUR_OPENCLAW_AJAN:-}}"
AJAN_ARG=(); [ -n "$AJAN" ] && AJAN_ARG=(--agent "$AJAN")
TMP=$(mktemp); trap 'rm -f "$TMP" "$TMP.err"' EXIT

[ -s "$GIRDI" ] || { echo "girdi promptu boş: $GIRDI" >&2; exit 3; }

openclaw agent "${AJAN_ARG[@]}" --json --timeout "$ZAMAN" --model "$MODEL" \
  --message-file "$GIRDI" 2>"$TMP.err" \
  | grep -vE '^\[(diagnostic|model-fallback)' \
  | sed -n '/^{/,$p' > "$TMP"

GIRDI="$GIRDI" python3 - "$TMP" "$CIKTI" <<'PY'
import json, os, re, sys, pathlib
try:
    d = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception as e:
    print(f"ayrıştırma hatası: {e}", file=sys.stderr); sys.exit(3)
meta = json.dumps(d.get("result", {}).get("meta", {}))
if "incomplete_turn" in meta or "timeoutPhase" in meta:
    print("araştırmacı zaman aşımı — TUR_ARASTIRMA_TIMEOUT artır", file=sys.stderr); sys.exit(6)
if d.get("status") not in ("ok", "completed"):
    h = json.dumps(d.get("error", {})).lower()
    print(f"araştırmacı status={d.get('status')!r}", file=sys.stderr)
    if any(w in h for w in ("quota", "rate limit", "usage limit")): sys.exit(2)
    if any(w in h for w in ("unauthorized", "authenticate", "api key")): sys.exit(5)
    sys.exit(3)
metin = "\n".join(p.get("text", "") for p in d.get("result", {}).get("payloads", []) if p.get("text")).strip()
if not metin:
    print("araştırmacı boş yanıt", file=sys.stderr); sys.exit(3)

# Ajan dosyayi yazamadiysa kurtar: hedef yolu promptdan oku, yoksa yaz.
prompt = pathlib.Path(os.environ["GIRDI"]).read_text(encoding="utf-8")
m = re.search(r"(/\S*(?:eksen-[a-z-]+|yeni-fazlar)\.md)", prompt)
if m:
    hedef = pathlib.Path(m.group(1))
    if not hedef.exists() or hedef.stat().st_size == 0:
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(metin + "\n", encoding="utf-8")
        print(f"not: ajan dosyayı yazmadı, sohbet metninden kurtarıldı → {hedef}", file=sys.stderr)
pathlib.Path(sys.argv[2]).write_text(metin + "\n", encoding="utf-8")
pathlib.Path(sys.argv[2] + ".kullanim").write_text("0 0\n", encoding="utf-8")
PY
rc=$?
[ "$rc" -ne 0 ] && [ -s "$TMP.err" ] && sed 's/^/  openclaw stderr: /' "$TMP.err" | head -10 >&2
exit $rc
