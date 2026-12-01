"""Ağaç bekçisi: her dosya bir modüle ve bir kapsama bağlıdır; ağaç ile testler birbirinden kopamaz (tests/agac.json)."""
import json, pathlib, re, subprocess
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TANIM = json.loads((ROOT / "tests/agac.json").read_text(encoding="utf-8"))
KURALLAR, SUITLER = TANIM["kurallar"], {s["ad"]: s for s in TANIM["suitler"]}


def dosyalar():
    """İzlenen + henüz eklenmemiş (ama .gitignore dışı) dosyalar: yeni dosya kurala bağlanmadan kalamaz."""
    izlenen = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if izlenen.returncode != 0:
        pytest.skip("git deposu değil")
    yeni = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
    return sorted(set(izlenen.stdout.split("\n") + yeni.stdout.split("\n")) - {""})


def glob_re(g):
    """* tek düzey (/ hariç), ** her derinlik."""
    out, i = "", 0
    while i < len(g):
        if g.startswith("**", i):
            out += ".*"; i += 2
        elif g[i] == "*":
            out += "[^/]*"; i += 1
        else:
            out += re.escape(g[i]); i += 1
    return re.compile("^" + out + "$")


DERLENMIS = [(glob_re(k["glob"]), k) for k in KURALLAR]


def kural(yol):
    return next((k for r, k in DERLENMIS if r.match(yol)), None)


def test_her_dosya_bir_kurala_baglidir():
    yetim = [d for d in dosyalar() if kural(d) is None]
    assert not yetim, "tests/agac.json'a kural ekle (modül/tür/kapsam): " + ", ".join(yetim[:15])


def test_her_kural_en_az_bir_dosyaya_uyar():
    ds = dosyalar()
    olu = [k["glob"] for r, k in DERLENMIS if not any(r.match(d) for d in ds)]
    assert not olu, "hiçbir dosyaya uymayan (ölü) kural: " + ", ".join(olu)


def test_kural_alanlari_gecerli():
    for k in KURALLAR:
        assert k["modul"] in TANIM["moduller"], k
        assert k["tur"] in {"kod", "veri", "belge", "test"}, k


def test_kod_dosyasi_kapsamsiz_kalamaz_ve_kapsam_gercektir():
    for k in KURALLAR:
        if k["tur"] != "kod":
            continue
        kapsam = k.get("kapsam", "")
        tur, _, deger = kapsam.partition(":")
        assert tur in {"test", "sinav", "yok"} and deger.strip(), f"kod kuralı kapsamsız: {k['glob']}"
        if tur == "test":
            assert (ROOT / deger).exists(), f"{k['glob']}: kapsam test yolu yok: {deger}"
        if tur == "sinav":
            assert deger in SUITLER, f"{k['glob']}: tanımsız suit: {deger}"


def test_suitlerin_komutlari_ve_dizinleri_var():
    for ad, s in SUITLER.items():
        assert (ROOT / s.get("cwd", ".")).is_dir(), ad
        assert s["modul"] in TANIM["moduller"], ad
        for parca in s["komut"]:
            if parca.endswith((".py", ".sh")) or parca.startswith("tests/"):
                assert (ROOT / s.get("cwd", ".") / parca).exists() or (ROOT / parca).exists(), f"{ad}: {parca} yok"


def test_dagit_python_modulleri_testlerde_gecer():
    metin = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in (ROOT / "modlar/dagit/tests").glob("*.py"))
    metin += "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in (ROOT / "tests").glob("*.py"))
    for p in (ROOT / "modlar/dagit").glob("*.py"):
        assert p.stem in metin, f"{p.name} hiçbir testte anılmıyor"


def test_sinavin_hizli_suitleri_her_modulu_kapsar():
    hizli = {s["modul"] for s in SUITLER.values() if s.get("hizli")}
    assert {"cekirdek", "dagit", "dongu", "koru"} <= hizli


def test_surum_her_yerde_tutarli():
    v = (ROOT / "VERSION").read_text().strip()
    assert re.search(rf'^version: "{re.escape(v)}"', (ROOT / "SKILL.md").read_text(encoding="utf-8"), re.M), "SKILL.md sürümü VERSION ile aynı olmalı"
    assert v in (ROOT / "assets/badges/surum.svg").read_text(encoding="utf-8"), "rozet: python3 assets/uret.py SÜRÜM SAYI"
    assert v in (ROOT / "assets/banner.svg").read_text(encoding="utf-8")


def test_eski_adlar_kullaniciya_gorunen_belgelerde_calisir_diye_anilmaz():
    for yol in ["SKILL.md", "README.md", "README.en.md", "modlar/dagit/MOD.md", "modlar/dongu/MOD.md",
                "modlar/dongu/resources/cagri_ve_kurulum.md", "modlar/dongu/resources/otomatik_dongu.md"]:
        t = (ROOT / yol).read_text(encoding="utf-8")
        assert "çalışmaya devam eder" not in t, f"{yol}: eski adların çalıştığı iddiası bayat"
