#!/usr/bin/env bash
# İnceleyici adaptörü — OpenClaw 2026.9.1 arayüzü.
# NOT: --isolated KULLANMA — ambient config'i yok sayar, sağlayıcılar tanınmaz.
# NOT: 'agent exec' değil 'agent' — exec yolunda gateway.auth.token SecretRef'i çözülemiyor.
# NOT: --fallback 2026.9.1'de KALDIRILDI. Yedek model elle denenir (aşağıdaki döngü).
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_INCELEYICI_MODEL:-qwen-token-plan/qwen3.8-flash}"
ZAMAN="${TUR_INCELEYICI_TIMEOUT:-900}"
YEDEK="${TUR_INCELEYICI_YEDEK:-qwen-token-plan/qwen3.8-flash}"
TMP=$(mktemp); GIRDI_TEMIZ=$(mktemp); trap 'rm -f "$TMP" "$GIRDI_TEMIZ"' EXIT

# OpenClaw fatal UTF-8 TextDecoder kullandığından girdiyi koru
python3 -c 'import sys, pathlib; p=pathlib.Path(sys.argv[1]); data=p.read_bytes().decode("utf-8", errors="replace").encode("utf-8"); pathlib.Path(sys.argv[2]).write_bytes(data)' "$GIRDI" "$GIRDI_TEMIZ"

kos(){
  local SID; SID=$(uuidgen 2>/dev/null || python3 -c 'import uuid; print(uuid.uuid4())')
  # JSON öncesi düz metni (CLI hata satırları) at: ilk '{' satırından başla
  openclaw agent --json --timeout "$ZAMAN" --session-id "$SID" --model "$1" --message-file "$GIRDI_TEMIZ" 2>/dev/null \
    | grep -vE '^\[(diagnostic|model-fallback)' \
    | sed -n '/^{/,$p' > "$TMP"
  python3 - "$TMP" "$CIKTI" <<'PY'
import json, sys, pathlib
try:
    d = json.load(open(sys.argv[1]))
except Exception as e:
    print(f"ayrıştırma hatası: {e}", file=sys.stderr); sys.exit(3)
meta = json.dumps(d.get("result", {}).get("meta", {}))
if "incomplete_turn" in meta or "timeoutPhase" in meta:
    print("inceleyici zaman aşımı — TUR_INCELEYICI_TIMEOUT artır", file=sys.stderr); sys.exit(6)
if d.get("status") not in ("ok", "completed"):
    hata = d.get("error", {})
    dusuk = json.dumps(hata).lower()
    kod = 2 if any(k in dusuk for k in ("quota", "rate limit", "insufficient", "balance", "kota")) else (
          5 if any(k in dusuk for k in ("auth", "unauthorized", "credential", "forbidden")) else 3)
    print(f"inceleyici status={d.get('status')!r} error={hata}", file=sys.stderr); sys.exit(kod)
t = "\n".join(p.get("text", "") for p in d.get("result", {}).get("payloads", []) if p.get("text"))
if not t.strip():
    print("inceleyici boş metin döndürdü", file=sys.stderr); sys.exit(3)
pathlib.Path(sys.argv[2]).write_text(t, encoding="utf-8")
PY
}

kos "$MODEL"; rc=$?
if [ "$rc" -ne 0 ] && [ "$rc" -ne 5 ] && [ "$YEDEK" != "$MODEL" ]; then
  echo "birincil model başarısız (rc=$rc) — yedeğe geçiliyor: $YEDEK" >&2
  kos "$YEDEK"; rc=$?
fi
exit $rc
