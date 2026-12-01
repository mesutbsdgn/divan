#!/usr/bin/env python3
"""divan sinav — tek test kapısı. Suitleri tests/agac.json içindeki `suitler` bölümünden okur (ağaç tanımıyla aynı dosya).

  divan sinav                 tüm suitler (yaklaşık 4 dk)
  divan sinav --hizli         hızlı suitler (yaklaşık 40 sn): çekirdek, güvenlik/katalog/hata, kapı kiti, koru, doktor
  divan sinav --modul dagit   yalnız bir modülün suitleri (cekirdek|dagit|dongu|koru)
  divan sinav --liste         suitleri ve ağaç kurallarının özetini göster
  divan sinav --json          makine okunur sonuç
Çıkış: 0 hepsi geçti · 1 en az bir suit kaldı · 2 tanım okunamadı.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
TANIM = ROOT / "tests" / "agac.json"


def sayi_ayikla(cikti, rc):
    """Suit çıktısından geçen/kalan sayısı: pytest, 'SONUÇ: N geçti', 'LUNA TEST: a/b', doktor, öz-test."""
    m = re.search(r"(\d+) passed", cikti)
    kalan = re.search(r"(\d+) failed", cikti)
    if m:
        return f"{m.group(1)} geçti" + (f", {kalan.group(1)} kaldı" if kalan else "")
    m = re.findall(r"SONUÇ:\s*(\d+) geçti · (\d+) kaldı", cikti)
    if m:
        return f"{m[-1][0]} geçti, {m[-1][1]} kaldı"
    m = re.search(r"LUNA TEST:\s*(\d+)/(\d+)", cikti)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    m = re.search(r"Sonuç:\s*(\d+) hata, (\d+) uyarı", cikti)
    if m:
        return f"{m.group(1)} hata, {m.group(2)} uyarı"
    if "PASS" in cikti:
        return "PASS"
    return "tamam" if rc == 0 else "başarısız"


def calistir(suit):
    komut = list(suit["komut"])
    if komut[0] == "divan":
        komut[0] = str(ROOT / "divan")
    elif komut[0] == "python3":
        komut[0] = sys.executable
    t0 = time.time()
    # Başlatıcının ihraç ettiği DIVAN_*/DAGIT_*/TUR_* değişkenleri testlere sızmasın: suitler kendi yalıtılmış ortamını kurar
    # (aksi halde dagit testleri kullanıcının gerçek durum klasörünü ve profillerini görür).
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DIVAN_", "DAGIT_", "TUR_"))}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    r = subprocess.run(komut, cwd=str(ROOT / suit.get("cwd", ".")), capture_output=True, text=True, env=env)
    cikti = r.stdout + "\n" + r.stderr
    return {"ad": suit["ad"], "modul": suit["modul"], "rc": r.returncode, "sonuc": sayi_ayikla(cikti, r.returncode),
            "sn": round(time.time() - t0, 1), "cikti": cikti}


def main(argv):
    try:
        tanim = json.loads(TANIM.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"divan sinav: {TANIM} okunamadı ({e})", file=sys.stderr)
        return 2
    suitler = tanim["suitler"]
    if "--modul" in argv:
        suitler = [s for s in suitler if s["modul"] == argv[argv.index("--modul") + 1]]
    if "--hizli" in argv:
        suitler = [s for s in suitler if s.get("hizli")]
    if "--liste" in argv:
        print("Suitler:")
        for s in suitler:
            print(f"  {s['ad']:<14} {s['modul']:<9} {'hızlı' if s.get('hizli') else 'tam  '}  {' '.join(s['komut'])}")
        print(f"\nAğaç kuralları: {len(tanim['kurallar'])} (modüller: {', '.join(tanim['moduller'])})")
        return 0
    if not suitler:
        print("divan sinav: koşulacak suit yok", file=sys.stderr)
        return 2
    sonuclar = []
    for s in suitler:
        print(f"▶ {s['ad']} …", file=sys.stderr, flush=True)
        sonuclar.append(calistir(s))
    if "--json" in argv:
        print(json.dumps([{k: v for k, v in x.items() if k != "cikti"} for x in sonuclar], ensure_ascii=False, indent=1))
    else:
        print(f"\n{'Suit':<15}{'Modül':<10}{'Sonuç':<26}{'Süre':>7}  Durum")
        for x in sonuclar:
            print(f"{x['ad']:<15}{x['modul']:<10}{x['sonuc']:<26}{x['sn']:>6}s  {'✅' if x['rc'] == 0 else '❌'}")
    kalan = [x for x in sonuclar if x["rc"] != 0]
    for x in kalan:
        print(f"\n--- {x['ad']} (rc={x['rc']}) çıktının sonu ---\n" + "\n".join(x["cikti"].strip().splitlines()[-25:]), file=sys.stderr)
    return 1 if kalan else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
