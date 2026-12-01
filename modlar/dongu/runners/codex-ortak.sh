#!/usr/bin/env bash
# CODEX ORTAK — codex-uygulayici.sh ve codex-inceleyici.sh'in paylaştığı çağrı. 19 Eyl 2026.
# GPT'yi ChatGPT uygulamasının içindeki Codex komutuyla çağırır (ChatGPT aboneliği; API ücreti yok).
#
# ⚠️ /usr/local/bin/codex bu Mac'te Codex DEĞİL — Antigravity'ye giden bir kısayol; `codex --version`
#   hiçbir şey basmaz. Gerçek komut ChatGPT.app'in içinde (ölçüldü: codex-cli 0.153.4).
# ⚠️ ~/.codex/AGENTS.md PROJEG için yazılmış ("git add -A", rsync yayın). Codex onu her koşuda
#   okur; ayrı CODEX_HOME ile kapatmak oturum anahtarını ikiye böler (yenilemede asıl oturum düşer).
#   Bu yüzden her promptun başına bağlayıcı çerçeve eklenir (ROL_CERCEVESI).
#
# Kullanım (kaynak olarak): codex_kos ROL GIRDI  → $CODEX_TMP/son.txt · olay.jsonl · err.txt
# Çıkış: 0 · 2 kota · 5 oturum/komut yok · 6 zaman aşımı · 3 diğer
# Codex ikilisi: önce codex-app (Mac'te PATH'teki `codex` Antigravity kısayolu olabilir), sonra codex.
if [ -n "${TUR_CODEX_BIN:-}" ]; then CODEX="$TUR_CODEX_BIN"
elif [ -x "$HOME/.local/bin/codex-app" ]; then CODEX="$HOME/.local/bin/codex-app"
else CODEX="$(command -v codex || echo codex)"; fi

codex_kos(){
  local rol="$1" girdi="$2" model efor sure rc
  # Bir profilin inceleyicisi başka bir projenin çalışma dizininden çağrılırsa
  # Codex, --dangerously-bypass-approvals-and-sandbox ile o yabancı ağaca yazar.
  # Adaptörün sözleşmesindeki TUR_KOK, çağrının fiziksel çalışma diziniyle aynı
  # değilse modeli hiç başlatma. Bu bir uyarı değil, proje sınırı kapısıdır.
  local beklenen_kok gercek_kok
  beklenen_kok="${TUR_KOK:-}"
  gercek_kok="$(pwd -P)"
  if [ -z "$beklenen_kok" ] || [ "$gercek_kok" != "$(cd "$beklenen_kok" 2>/dev/null && pwd -P)" ]; then
    echo "codex çalışma dizini uyuşmuyor: PWD=$gercek_kok, TUR_KOK=${beklenen_kok:-yok}" >&2
    return 3
  fi
  if [ "$rol" = inceleyici ]; then
    model="${TUR_INCELEYICI_MODEL_CODEX:-gpt-5.6-terra}"; efor="${TUR_INCELEYICI_EFFORT_CODEX:-high}"
    sure="${TUR_INCELEYICI_TIMEOUT:-3600}"
  else
    model="${TUR_UYGULAYICI_MODEL:-gpt-5.6-terra}"; efor="${TUR_UYGULAYICI_EFFORT_CODEX:-high}"
    sure="${TUR_UYGULAYICI_TIMEOUT:-3600}"
  fi
  [ -x "$CODEX" ] || { echo "codex komutu yok: $CODEX" >&2; return 5; }
  CODEX_TMP=$(mktemp -d); CODEX_BASLANGIC=$(date +%s)
  { printf '%s\n\n' "$ROL_CERCEVESI"; cat "$girdi"; } > "$CODEX_TMP/prompt.md"
  # perl alarm: süre dolunca codex SIGALRM ile kapanır (rc 142) → 6
  perl -e 'alarm shift; exec @ARGV' "$sure" "$CODEX" exec -m "$model" \
      -c "model_reasoning_effort=$efor" -c 'notify=[]' \
      --dangerously-bypass-approvals-and-sandbox -C "$PWD" --json -o "$CODEX_TMP/son.txt" - \
      < "$CODEX_TMP/prompt.md" > "$CODEX_TMP/olay.jsonl" 2> "$CODEX_TMP/err.txt"
  rc=$?
  CODEX_MODEL="$model"
  [ "$rc" = 142 ] && { echo "codex zaman aşımı (${sure} sn) — TUR_*_TIMEOUT artır" >&2; return 6; }
  # Kota/oturum ANCAK codex'in KENDİ hatasıysa sayılır: çıkış kodu ≠ 0 ya da olay akışında satır
  # başında error/turn.failed olayı. Ölçüldü 19 Eyl 2026 (ilk gerçek tur): inceleyicinin koştuğu
  # komutun çıktısındaki "429"/"kota" kelimeleri kota sanıldı → yapılmış inceleme "hata" sayıldı,
  # mühür kapısı ölçmeden çıktı, paket 0 fazla durdu.
  local olay metin
  olay=$(grep -aE '^\{"type":"(error|turn\.failed)"' "$CODEX_TMP/olay.jsonl" | tail -3)
  if [ "$rc" != 0 ] || [ -n "$olay" ]; then
    metin="$olay $(grep -aiE 'error|fail' "$CODEX_TMP/err.txt" | grep -v 'codex_memories' | tail -5)"
    if printf '%s' "$metin" | grep -qiE 'usage limit|rate.?limit|quota|429|too many requests'; then
      echo "codex kota/hız sınırı: $(printf '%s' "$metin" | tr '\n' ' ' | cut -c1-250)" >&2; return 2
    fi
    if printf '%s' "$metin" | grep -qiE 'not logged in|login required|unauthorized|401|refresh token'; then
      echo "codex oturumu yok — ChatGPT uygulamasında Codex'e giriş yap" >&2; return 5
    fi
    echo "codex hata (rc $rc): $(printf '%s' "$metin" | tr '\n' ' ' | cut -c1-300)" >&2; return 3
  fi
  return 0
}

# Olay akışından kullanım: turn.completed usage toplamı → "sayac girdi onbellek cikti"
codex_kullanim(){
  python3 - "$CODEX_TMP/olay.jsonl" <<'PY'
import json, sys
g = o = c = r = 0
for s in open(sys.argv[1], encoding="utf-8", errors="replace"):
    try: d = json.loads(s)
    except Exception: continue
    u = d.get("usage") if d.get("type") == "turn.completed" else None
    if u:
        g += u.get("input_tokens", 0); o += u.get("cached_input_tokens", 0)
        c += u.get("output_tokens", 0); r += u.get("reasoning_output_tokens", 0)
print(g - o + c + r, g, o, c + r)
PY
}
