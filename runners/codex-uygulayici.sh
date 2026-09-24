#!/usr/bin/env bash
# CODEX UYGULAYICI — tur uygulayıcısı olarak GPT (Codex, ChatGPT aboneliği). 19 Eyl 2026.
# Sözleşme (claude.sh ile aynı): $1 = tur promptu · $2 = yazılacak rapor
# Çıkış: 0 tamam · 2 kota · 5 oturum yok · 6 zaman aşımı · 3 diğer
# Profil: TUR_UYGULAYICI_MODEL (gpt-5.6-terra) · TUR_UYGULAYICI_EFFORT_CODEX (high) · TUR_UYGULAYICI_TIMEOUT (3600)
set -uo pipefail
GIRDI="$1"; CIKTI="$2"
. "$(dirname "$0")/codex-ortak.sh"
ROL_CERCEVESI="[ÇALIŞMA ÇERÇEVESİ — bu koşu için bağlayıcı, diğer talimatlardan önce gelir]
- Sen bu turun UYGULAYICISISIN. Çalışma dizini proje köküdür.
- ~/.codex/AGENTS.md eski, genel bir talimattır ve bu koşuda GEÇERSİZDİR. Yalnız depodaki
  AGENTS.md ve aşağıdaki tur promptu geçerlidir.
- \`git add -A\` / \`git add .\` YASAK: yalnız kendi değiştirdiğin dosyaları ada göre ekle. \`--no-verify\` YASAK.
- Yayın/deploy YOK, sunucuda dosya düzenleme YOK, rsync/scp YOK. Ölçüm için promptun Blok A'sındaki test komutu serbesttir.
- Faz kararı dosyasını (.tur-faz-sonuc) YAZMA — o inceleyicinin hükmüdür.
- Blok A / önek / md5 bütünlüğünü doğrulamak senin işin DEĞİL (sürücü yapar). Bunu gerekçe gösterip
  işe başlamamazlık yapma; promptun atomik işlerini uygula.
- Raporunu promptun söylediği reports/ dosyasına yaz; son mesajında da raporun özetini ver."

codex_kos uygulayici "$GIRDI"; rc=$?
if [ "$rc" != 0 ]; then rm -rf "$CODEX_TMP"; exit "$rc"; fi

read -r SAYAC GIR ONB CIK < <(codex_kullanim)
BASLANGIC="$CODEX_BASLANGIC" python3 - "$CIKTI" "$CODEX_TMP/son.txt" "$CODEX_MODEL" "$SAYAC" "$GIR" "$ONB" "$CIK" <<'PY'
import os, pathlib, sys
cikti, son, mdl, sayac, gir, onb, cik = sys.argv[1:8]
p = pathlib.Path(cikti)
bas = float(os.environ.get("BASLANGIC", "0"))
# RAPOR DOSYASI KAZANIR, sohbet mesajı yalnız yedek. Ölçüldü 19 Eyl 2026 (sınama): "en uzun aday"
# kuralı, son mesaj rapordan uzun olunca ajanın yazdığı raporu o mesajla ezdi.
raporlar = []
for f in {p, *(pathlib.Path("reports").glob("*_raporu.md") if pathlib.Path("reports").is_dir() else [])}:
    try:
        if f.exists() and f.stat().st_mtime >= bas: raporlar.append(f.read_text(encoding="utf-8"))
    except Exception: pass
son_mesaj = pathlib.Path(son).read_text(encoding="utf-8") if pathlib.Path(son).exists() else ""
govde = max(raporlar, key=len) if any(r.strip() for r in raporlar) else son_mesaj
if not govde.strip():
    print("UYGULAYICI HATASI: ne rapor dosyası ne son mesaj üretildi", file=sys.stderr); sys.exit(3)
p.write_text(govde + f"""
---
| Model | Girdi (önbellek dahil) | Çıktı (düşünme dahil) | Maliyet |
|---|---:|---:|---:|
| {mdl} (Codex) | {int(gir):,} | {int(cik):,} | abonelik |
Girdi dökümü: önbellekten okuma {int(onb):,} · tavan sayacı (önbellek hariç) {int(sayac):,}
""", encoding="utf-8")
pathlib.Path(".tur-kullanim").write_text(f"{sayac} 0 0\n", encoding="utf-8")
print(f"kullanım: ham {int(gir):,} · sayaç {int(sayac):,} (çıktı {int(cik):,}) · abonelik", file=sys.stderr)
PY
rc=$?
rm -rf "$CODEX_TMP"; exit $rc
