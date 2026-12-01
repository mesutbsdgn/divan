#!/usr/bin/env python3
"""references/yonlendirme-kurallari.json + yonlendirme_denetle.py testleri (çevrimdışı)."""
import copy
import json
import pathlib
import subprocess
import sys

import pytest

KOK = pathlib.Path(__file__).resolve().parent.parent
REF = KOK / "references"
sys.path.insert(0, str(REF))
import yonlendirme_denetle as yd  # noqa: E402

KURAL = REF / "yonlendirme-kurallari.json"
DAGIT = KOK / "dagit.sh"


@pytest.fixture(scope="module")
def adlar():
    return yd.dagit_hedefleri(DAGIT)


@pytest.fixture
def veri():
    return json.loads(KURAL.read_text(encoding="utf-8"))


def hatalar(v, adlar):
    return yd.denetle(v, adlar)[0]


def _is(v, kimlik):
    return next(i for i in v["is_turleri"] if i["kimlik"] == kimlik)


# ---------------------------------------------------------------- gerçek dosya
def test_dagit_hedef_listesi_gercek(adlar):
    beklenen = {"ara", "kod", "kod17", "kod-oku", "kod17-oku", "codex", "codex-oku", "sol", "sol-oku",
                "sonnet", "sonnet-oku", "haiku", "opus", "opus-oku", "glm", "kimi", "k3", "oto", "oto-kod",
                "q4", "q4-oku", "qmax", "qmax-oku",
                "agy", "agy-oku", "neon", "neon-oku", "argon", "argon-oku", "carbon", "carbon-oku",
                "hidrojen", "hidrojen-oku", "hydra", "hydra-oku"}
    assert adlar == beklenen


def test_kural_dosyasi_gecerli(veri, adlar):
    h, u = yd.denetle(veri, adlar)
    assert h == []
    assert u == []   # dagit.sh'taki her hedef kurallarda var


def test_cli_rc0():
    r = subprocess.run([sys.executable, "-I", str(REF / "yonlendirme_denetle.py"), "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout)["gecerli"] is True


def test_haiku_saldiri_teknigi_yasakli(veri):
    assert "saldiri-teknigi" in veri["hedefler"]["haiku"]["yasakli_is_turleri"]
    assert "saldiri-teknigi" in veri["hedefler"]["agent-haiku"]["yasakli_is_turleri"]


# ---------------------------------------------------------------- şema ihlalleri
def test_sema_surumu_eksik(veri, adlar):
    del veri["sema_surumu"]
    assert any("sema_surumu" in x for x in hatalar(veri, adlar))


def test_sema_surumu_desteklenmeyen(veri, adlar):
    veri["sema_surumu"] = "2.0"
    assert any("desteklenmeyen" in x for x in hatalar(veri, adlar))


def test_yol_gecersiz(veri, adlar):
    veri["hedefler"]["kod"]["yol"] = "ssh"
    assert any("hedefler.kod.yol" in x for x in hatalar(veri, adlar))


def test_hedef_alani_eksik(veri, adlar):
    del veri["hedefler"]["codex"]["salt_okunur"]
    assert any("hedefler.codex: 'salt_okunur'" in x for x in hatalar(veri, adlar))


def test_bool_tip_ihlali(veri, adlar):
    _is(veri, "kod-rutin")["dogrulama"]["git_diff"] = "evet"
    assert any("dogrulama.git_diff" in x for x in hatalar(veri, adlar))


def test_yinelenen_is_kimligi(veri, adlar):
    veri["is_turleri"].append(copy.deepcopy(veri["is_turleri"][0]))
    assert any("yinelenen" in x for x in hatalar(veri, adlar))


# ---------------------------------------------------------------- bilinmeyen hedef
def test_bilinmeyen_dagit_hedefi(veri, adlar):
    veri["hedefler"]["kod"]["dagit_hedefi"] = "kod99"
    assert any("bilinmeyen dagit hedefi 'kod99'" in x for x in hatalar(veri, adlar))


def test_aday_bilinmeyen_hedef(veri, adlar):
    _is(veri, "kod-rutin")["adaylar"][0]["hedef"] = "gpt-yok"
    assert any("bilinmeyen hedef 'gpt-yok'" in x for x in hatalar(veri, adlar))


def test_dagit_sh_hedefi_kurallarda_yoksa_uyari(veri, adlar):
    del veri["hedefler"]["k3"]
    for it in veri["is_turleri"]:
        it["adaylar"] = [a for a in it["adaylar"] if a["hedef"] != "k3"] or [{"hedef": "codex", "kosul": "x"}]
    _, u = yd.denetle(veri, adlar)
    assert any("k3" in x for x in u)


# ---------------------------------------------------------------- eksik yedek
def test_yedek_zinciri_alani_eksik(veri, adlar):
    del _is(veri, "kod-rutin")["yedek_zinciri"]
    assert any("eksik yedek" in x and "kod-rutin" in x for x in hatalar(veri, adlar))


def test_bos_yedek_nedensiz(veri, adlar):
    it = _is(veri, "kod-rutin"); it["yedek_zinciri"] = []
    assert any("yedek_yok_nedeni" in x for x in hatalar(veri, adlar))


def test_bos_yedek_nedenli_gecer(veri, adlar):
    it = _is(veri, "kod-rutin"); it["yedek_zinciri"] = []; it["yedek_yok_nedeni"] = "test"
    assert hatalar(veri, adlar) == []


def test_dagit_hedefi_yedek_zinciri_bos(veri, adlar):
    veri["hedefler"]["sonnet"]["dagit_yedek_zinciri"] = []
    assert any("hedefler.sonnet.dagit_yedek_zinciri" in x for x in hatalar(veri, adlar))


def test_ilk_aday_kendi_yedegi_olamaz(veri, adlar):
    it = _is(veri, "kod-rutin"); it["yedek_zinciri"] = ["kod"]
    assert any("kendi yedeği" in x for x in hatalar(veri, adlar))


# ---------------------------------------------------------------- kural ihlalleri
def test_haiku_sizma_testine_verilemez(veri, adlar):
    _is(veri, "saldiri-teknigi")["adaylar"].insert(0, {"hedef": "haiku", "kosul": "x"})
    assert any("'haiku' bu iş türü için yasaklı" in x for x in hatalar(veri, adlar))


def test_ara_web_arastirmasina_yedek_olamaz(veri, adlar):
    _is(veri, "web-arastirma-kaynakli")["yedek_zinciri"].append("ara")
    assert any("'ara' bu iş türü için yasaklı" in x for x in hatalar(veri, adlar))


def test_salt_okunur_ise_yazan_hedef(veri, adlar):
    _is(veri, "kritik-inceleme")["adaylar"].append({"hedef": "sol", "kosul": "x"})
    assert any("yazabilen hedef 'sol'" in x for x in hatalar(veri, adlar))


def test_yazan_kodda_test_zorunlu(veri, adlar):
    _is(veri, "kod-rutin")["dogrulama"]["test"] = False
    assert any("git_diff ve test zorunlu" in x for x in hatalar(veri, adlar))


def test_oto_kod_genel_yonlendirmede_kullanilmaz(veri, adlar):
    _is(veri, "kod-rutin")["adaylar"].insert(0, {"hedef": "oto-kod", "kosul": "x"})
    assert any("genel yönlendirmede" in x for x in hatalar(veri, adlar))


def test_ollama_ilk_aday_olamaz(veri, adlar):
    _is(veri, "on-yuz")["adaylar"].insert(0, {"hedef": "glm", "kosul": "x"})
    assert any("son çare" in x for x in hatalar(veri, adlar))


def test_bilinmeyen_yasakli_is_turu(veri, adlar):
    veri["hedefler"]["haiku"]["yasakli_is_turleri"].append("uydurma-is")
    assert any("bilinmeyen iş türü 'uydurma-is'" in x for x in hatalar(veri, adlar))


def test_cli_ihlalde_rc1(tmp_path, veri):
    del veri["sema_surumu"]
    p = tmp_path / "k.json"; p.write_text(json.dumps(veri), encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(REF / "yonlendirme_denetle.py"), str(p)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1 and "HATA" in r.stdout


def test_cli_bozuk_json_rc2(tmp_path):
    p = tmp_path / "k.json"; p.write_text("{", encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(REF / "yonlendirme_denetle.py"), str(p)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 2


def test_fable_kimligi_belgelerle_tutarli(veri):
    """agent-fable hedefi güncel Fable kimliğini kullanır; SKILL.md ve targets.md aynı kimliği anar."""
    hedef = veri["hedefler"]["agent-fable"]
    assert hedef["model"] == "claude-fable-5-2"
    assert "claude-fable-5-2" in hedef["komut"]
    assert "claude-fable-5-1" not in hedef["komut"]
    for ad in ("MOD.md", "references/targets.md"):
        metin = (KOK / ad).read_text(encoding="utf-8")
        assert "claude-fable-5-2" in metin, ad
    # Fable satırı SKILL.md'de eski kimliğe düşmemeli
    assert "claude-fable-5-1" not in (KOK / "MOD.md").read_text(encoding="utf-8")
