#!/usr/bin/env bash
# İnceleyici adaptörü — Claude Code ile (OpenClaw'a alternatif).
# Rapor doğrular, CURRENT_STATE + ACIK_SORUNLAR günceller, sonraki promptu YAZAR.
# Dosya yazması gerektiği için Write/Edit yetkisi var; kod dizinlerine dokunmaz.
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
MODEL="${TUR_INCELEYICI_MODEL_CLAUDE:-sonnet}"
# 19 Eyl 2026 — TUR_CLAUDE_BIN (isteğe bağlı): çağrılacak claude ikilisi. Döngü bir oturumdan
# başlatılınca PATH Homebrew'un eski claude 2.0.24'ünü buluyordu: "hesabın Claude Code erişimi
# yok — /login" ve --effort bilinmiyor (ölçüldü, PROJEC/PROJED). Verilmezse ESKİSİ GİBİ `claude`.
CLAUDE_BIN="${TUR_CLAUDE_BIN:-claude}"
HEDEF="${TUR_SSH_HEDEF:-}"
TMP=$(mktemp)

EK="Sen İNCELEYİCİSİN, kod yazmazsın. Yalnız köprü dosyalarını güncellersin:
prompts/, reports/, CURRENT_STATE.md, ACIK_SORUNLAR.md, ARCHIVE_LOG.md.
Ürün kaynak kodunu DEĞİŞTİRME. Commit atma. Deploy etme.

ÖLÇ, OKUMAKLA YETİNME: kabul kapısı bir komut söylüyorsa O KOMUTU ÇALIŞTIR.
Test sayısını grep ile saymak ölçüm DEĞİLDİR. Komut çalışmıyorsa sebebini
kanıt satırına yaz ve fazı 'bitti' YAPMA — 'devam' de."
[ -n "$HEDEF" ] && EK="$EK
Doğrulama için uzak sunucuya 'ssh $HEDEF' ile salt-okunur komut gönderebilirsin."

ARACLAR=(Read Grep Glob Write Edit)
[ -n "$HEDEF" ] && ARACLAR+=("Bash(ssh $HEDEF:*)")
ARACLAR+=("Bash(git log:*)" "Bash(git show:*)" "Bash(git diff:*)" "Bash(git status:*)")

# ÖLÇÜM KOMUTLARI — inceleyicinin ASIL işi kapıyı ölçmektir. Eski liste yalnız git
# komutlarına izin veriyordu; "pytest → ≥N passed" diyen her kabul kapısı inceleyici
# için ÖLÇÜLEMEZDİ. Ölçüldü 11 Eyl 2026, PROJED: inceleyici 26 tur üst üste
# "canlı pytest reddedildi" yazıp kaynak okumaya düştü, fazlar yine de mühürlendi.
# Bağımsız denetim aynı kapıları elle koşturdu ve hepsi geçti — ama bu ŞANSTI,
# döngü ölçmeden mühürlüyordu.
# Yazma değil OKUMA/ÖLÇME komutları; commit ve push hâlâ yok.
OLCUM_VARSAYILAN="pytest python3 python ruff rg node npm tools/test_kos.sh scripts/test"
for _k in ${TUR_INCELEYICI_OLCUM:-$OLCUM_VARSAYILAN}; do ARACLAR+=("Bash($_k:*)"); done

# 5.14.0 — PROJENIN KENDI SANAL ORTAMI. Ciplak `python3` cogu projede eksik
# paketle kosar: olculdu 11 Eyl 2026, PROJEC'te 39 toplama hatasi ("No module
# named 'duckdb'"), ayni paket `.venv/bin/python` ile 1595 gecti. Inceleyicinin
# yorumlayicisi gelistiricininkiyle ayni olmali, yoksa kapi insanda yesil
# dongude kirmizi cikar ve faz haksiz yere 'devam'da kalir.
for _v in .venv venv; do
  if [ -x "$_v/bin/python" ]; then
    ARACLAR+=("Bash($_v/bin/python:*)" "Bash($_v/bin/pytest:*)" "Bash($_v/bin/ruff:*)")
    EK="$EK
Bu projenin kendi sanal ortami var: olcum komutlarini '$_v/bin/python -m ...' ile
kos. Ciplak 'python3' eksik paketle kosar ve sahte kirmizi uretir."
    break
  fi
done

IZIN_KIP="${TUR_IZIN:-bypassPermissions}"
# 18 Eyl 2026 (PROJEF, ölçüldü): adaptör düşünme düzeyi vermiyordu; döngü bir Claude oturumundan
# başlatılınca inceleyici o oturumun CLAUDE_EFFORT=xhigh değerini DEVRALDI — tur başına ~95 çağrı,
# 100–130 bin çıktı, 23–26 milyon önbellek okuması. TUR_INCELEYICI_EFFORT (low|medium|high|xhigh|max)
# verilirse açıkça uygulanır ve devralınan değer temizlenir. Verilmezse davranış ESKİSİ GİBİ.
EFOR_ARG=(); ORTAM=(env)
if [ -n "${TUR_INCELEYICI_EFFORT:-}" ]; then
  # 19 Eyl 2026 — ÖLÇÜLDÜ (PROJED): claude CLI 2.0.24 '--effort' bayrağını bilmiyor.
  # Bayrak körlemesine geçirilince claude boş stdout ile düşüyor, adaptör JSON
  # ayrıştıramıyor ("ayrıştırma hatası: Expecting value: line 1 column 1"), devral
  # inceleyiciyi koşturamıyor ve işaretçi hizasız kalıyordu: F114 paketi 0/15 kapandı,
  # aynı hata 23:38 koşusunu da (rc=3) düşürmüştü. Üç profil etkileniyordu:
  # PROJED · PROJEF · PROJEC. Artık yetenek yoklanır: destekleniyorsa
  # uygulanır, desteklenmiyorsa sessizce atlanır — bayrak geri gelirse kendiliğinden işler.
  if "$CLAUDE_BIN" --help 2>/dev/null | grep -q -- '--effort'; then
    EFOR_ARG=(--effort "$TUR_INCELEYICI_EFFORT"); ORTAM=(env -u CLAUDE_EFFORT)
  else
    echo "inceleyici: bu 'claude' sürümü --effort bilmiyor — düşünme düzeyi uygulanmadı (TUR_INCELEYICI_EFFORT=$TUR_INCELEYICI_EFFORT)" >&2
  fi
fi
# bash 3.2 + set -u: boş dizi "${D[@]}" açılımı "unbound variable" verir — ${D[@]+...} kalıbı şart.
"${ORTAM[@]}" "$CLAUDE_BIN" -p --output-format json --model "$MODEL" --permission-mode "$IZIN_KIP" ${EFOR_ARG[@]+"${EFOR_ARG[@]}"} \
  --append-system-prompt "$EK" --allowed-tools "${ARACLAR[@]}" \
  < "$GIRDI" > "$TMP" 2>"$TMP.err"

python3 - "$TMP" "$CIKTI" <<'PY'
import json,sys,pathlib
try: d=json.load(open(sys.argv[1]))
except Exception as e: print(f"ayrıştırma hatası: {e}",file=sys.stderr); sys.exit(3)
if d.get("is_error"):
    mesaj = (d.get("result") or json.dumps(d))[:300]
    print(f"INCELEYICI HATASI: {mesaj}", file=sys.stderr)
    s = (mesaj + " " + json.dumps(d)).lower()
    if any(w in s for w in ("quota", "rate limit", "usage limit")):
        sys.exit(2)
    if any(w in s for w in ("authenticate", "oauth", "unauthorized", "login")):
        print("  → Terminalde 'claude login' calistir.", file=sys.stderr); sys.exit(5)
    sys.exit(3)
t=d.get("result") or ""
if not t.strip(): sys.exit(3)
pathlib.Path(sys.argv[2]).write_text(t, encoding="utf-8")
u=d.get("usage",{}) or {}
sayac=u.get("input_tokens",0)+u.get("cache_creation_input_tokens",0)+u.get("output_tokens",0)
c=d.get("total_cost_usd",0) or 0
pathlib.Path(".tur-kullanim-inceleyici").write_text(f"{sayac} 0 {c}\n", encoding="utf-8")
print(f"inceleyici: sayaç {sayac:,} · ${c:.4f} · {d.get('num_turns',0)} iç tur", file=sys.stderr)
PY
rc=$?; rm -f "$TMP" "$TMP.err"; exit $rc
