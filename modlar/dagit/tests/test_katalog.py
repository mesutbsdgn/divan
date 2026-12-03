"""Hedef/model kataloğu tutarlılığı: dagit.sh · yonlendirme-kurallari.json · modeller.json · icerik_sinifi birbiriyle çelişemez."""
import json, pathlib, re, subprocess, sys

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
import katalog  # noqa: E402
import icerik_sinifi  # noqa: E402

KUR = json.loads((KOK / "references/yonlendirme-kurallari.json").read_text(encoding="utf-8"))
KAT = json.loads((KOK / "references/modeller.json").read_text(encoding="utf-8"))
DAGIT_SH = (KOK / "dagit.sh").read_text(encoding="utf-8")


def test_her_dagit_hedefinin_modeli_katalogda_cozulur():
    for ad, k in KUR["hedefler"].items():
        if k["tur"] != "dagit":
            continue
        for m in katalog.hedef_modelleri(k):
            assert m, f"{ad}: model '{k['model']}' modeller.json'da çözülmüyor (modeller veya model_takma_adlari'na ekle)"


def test_yedek_zincirindeki_modeller_katalogda_var():
    for ad, k in KUR["hedefler"].items():
        for adim in k.get("dagit_yedek_zinciri", []):
            if "|" not in adim:
                continue   # harici hedeflerde zincir yalnız hedef adıdır
            model = adim.split("|", 1)[1]
            assert katalog.model_coz(model) or model in ("haiku",), f"{ad}: yedek '{adim}' katalogda yok"


def test_askeri_izinli_hedefler_yalniz_claude_gpt_gemini():
    izinli = katalog.askeri_izinli_hedefler()
    assert {"sonnet", "opus", "haiku", "codex", "sol", "neon", "argon", "carbon", "hidrojen", "agy"} <= izinli
    for yasak in ("kod", "kod17", "ara", "q4", "qmax", "glm", "kimi", "k3", "oto-kod", "oto"):
        assert yasak not in izinli, yasak
    for ad in izinli:
        assert katalog.aile(KUR["hedefler"][ad]["model"]) in ("claude", "gpt", "gemini")


def test_icerik_sinifi_katalogtan_turetilir():
    assert icerik_sinifi.IZINLI_HEDEF == katalog.askeri_izinli_hedefler()
    assert icerik_sinifi.hedef_izinli("carbon")[0] and icerik_sinifi.hedef_izinli("carbon-oku")[0]
    assert not icerik_sinifi.hedef_izinli("kod")[0]


def test_carbon_dagit_shte_tanimli_ve_xhigh_yok():
    assert re.search(r"carbon\)\s+HEDEF=agy;\s+AGY_AILE=carbon", DAGIT_SH)
    assert re.search(r"carbon-oku\)\s+HEDEF=agy-oku;\s+AGY_AILE=carbon", DAGIT_SH)
    assert "*-argon|*-carbon" in DAGIT_SH and "gemini-4-carbon|" in DAGIT_SH
    assert "xhigh" not in KAT["modeller"]["gemini-4-carbon"]["eforlar"]


def test_model_adi_cozumu():
    for ad, beklenen in {"gemini-4-neon-high": "gemini-4-neon", "gemini-4-carbon-low": "gemini-4-carbon",
                         "qwen-token-plan/deepseek-v4.1-flash": "deepseek-v4.1-flash", "claude-sonnet-5-5": "claude-sonnet-5-5",
                         "haiku": "claude-haiku-5-5", "ollama/kimi-k3:cloud": "ollama-kimi-k3"}.items():
        assert katalog.model_coz(ad) == beklenen, ad
    assert katalog.model_coz("bilinmeyen-model-x") is None


def test_fiyat_hesabi():
    assert abs(katalog.fiyat_hesapla("claude-sonnet-5-5", 1_000_000, 1_000_000) - 12) < 1e-9
    assert abs(katalog.fiyat_hesapla("claude-haiku-5-5", 100_000, 20_000) - 0.02) < 1e-9
    assert katalog.fiyat_hesapla("gpt-6.2-sol", 10, 10) is None          # fiyat bilinmiyor: uydurma yok
    assert katalog.fiyat_hesapla("bilinmeyen", 10, 10) is None


def test_her_fiyatin_durumu_ve_kaynagi_var():
    for ad, m in KAT["modeller"].items():
        assert m["aile"] in KAT["kaynaklar"], ad
        f = m["fiyat"]
        assert f["durum"] in {"belge", "abonelik", "ucuncu-taraf", "tahmin", "bilinmiyor"}, ad
        if f["girdi"] is not None:
            assert f["girdi"] >= 0 and (f["cikti"] is None or f["cikti"] >= f["girdi"]), ad


def test_haiku_ve_gemini_tabloda_ve_is_turlerinde_yer_alir():
    md = katalog.hedefler_md()
    for ad in ("Claude Haiku 5.5", "Gemini 4 Neon", "Gemini 4 Carbon", "Gemini 4 Hydrogen", "Gemini 4 Argon"):
        assert ad in md, ad
    adaylar = {a["hedef"] for it in katalog.is_turleri() for a in it["adaylar"]}
    assert {"haiku", "carbon-oku", "neon-oku", "hidrojen-oku"} <= adaylar
    assert not {"neon", "carbon", "hidrojen", "argon", "agy"} & adaylar, "yazan Gemini hedefi aday olamaz"


def test_uretilen_tablo_dosyasi_guncel():
    dosya = KOK / "references/gorev-model-tablosu.md"
    assert dosya.read_text(encoding="utf-8") == katalog.hedefler_md(), "güncelle: python3 katalog.py hedefler --md > references/gorev-model-tablosu.md"


def test_maliyet_komutu_kayitsiz_ve_kayitli(tmp_path):
    env = {"DIVAN_DURUM": str(tmp_path), "PATH": "/usr/bin:/bin"}
    r = subprocess.run([sys.executable, str(KOK / "katalog.py"), "maliyet"], capture_output=True, text=True, env=env)
    assert r.returncode == 0 and "no records" in r.stdout
    (tmp_path / "dagit").mkdir()
    import datetime
    t = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    (tmp_path / "dagit/kayit.tsv").write_text("tarih\thedef\tmodel\tdizin\tsure_sn\trc\tgirdi_tok\tcikti_tok\n"
                                              f"{t}\tsonnet\tclaude-sonnet-5-5\t/x\t5\t0\t1000000\t100000\n"
                                              f"{t}\tcodex\tgpt-6-luna\t/x\t5\t0\t1000000\t100000\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(KOK / "katalog.py"), "maliyet"], capture_output=True, text=True, env=env)
    assert "Claude Sonnet 5.5" in r.stdout and "3.00 $" in r.stdout.replace("   ", " ") or "3.00" in r.stdout
    assert "subscription" in r.stdout


def test_tahmin_komutu():
    r = subprocess.run([sys.executable, str(KOK / "katalog.py"), "maliyet", "--tahmin", "100000", "20000"], capture_output=True, text=True)
    assert r.returncode == 0 and "Claude Haiku 5.5" in r.stdout and "0.0200" in r.stdout


def test_gemini_paylasilan_kuralda_is_turu_adayi_degildir():
    """CockpitLLM sözleşmesi (OperationTests): Antigravity hedefleri uygulamada hiçbir iş türünün adayı/yedeği olamaz."""
    gemini = {ad for ad, k in KUR["hedefler"].items() if katalog.aile(k.get("model", "")) == "gemini"}
    assert {"neon", "carbon", "argon", "hidrojen"} <= gemini
    for it in KUR["is_turleri"]:
        for h in [a["hedef"] for a in it["adaylar"]] + it["yedek_zinciri"]:
            assert h not in gemini, f"{it['kimlik']}: {h} paylaşılan kuralda aday olamaz (modeller.json ek_is_adaylari kullan)"
    assert KUR["guncelleme"] == "2026-11-20"
