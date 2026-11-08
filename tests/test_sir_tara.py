"""KARŞIT (adversarial) testler: sir_tara.py yerel sır/PII tarayıcısı.

Kaynak dosya DEĞİŞTİRİLMEZ; bu test dosyası yalnızca davranışı yoklar.

Tasarım notu: Aşağıdaki sahte sırlar HER ZAMAN çalışma zamanında parçalardan
birleştirilir (ör. "sk" + "-" + "ant" + "A"*25). Böylece bu test dosyası
kendi düzenli ifadeleriyle kendini yakalayamaz (kaynak satırda düz bir sır
dizisi geçmez).
"""

import base64
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import sir_tara  # noqa: E402


# ---------------------------------------------------------------------------
# Yardımcılar (çalışma zamanında üretim)
# ---------------------------------------------------------------------------

def _h(n, ch="a"):
    return ch * n


def _samples():
    """Her PATTERNS etiketi için tek bir temsili sahte değer üretir."""
    return {
        "anthropic": "sk" + "-" + "ant" + "-" + _h(25),
        "openai-admin": "sk" + "-" + "admin" + "-" + _h(20),
        "openai-project": "sk" + "-" + "proj" + "-" + _h(20),
        "openai": "sk" + "-" + _h(25),
        "google-ai": "AIza" + _h(35, "B"),
        "google-oauth": "ya29" + "." + _h(25),
        "xai": "xai" + "-" + _h(25),
        "groq": "gsk" + "_" + _h(25),
        "huggingface": "hf" + "_" + _h(25),
        "replicate": "r8" + "_" + _h(25),
        "perplexity": "pplx" + "-" + _h(25),
        "databricks": "dapi" + _h(32),
        "dashscope": "sk" + "-" + _h(32),
        "aws": "AKIA" + _h(16, "A"),
        "digitalocean": "dop" + "_v1_" + _h(64),
        "github-pat": "github" + "_pat_" + _h(25),
        "github-token": "ghp" + "_" + _h(36),
        "gitlab": "glpat" + "-" + _h(25),
        "npm": "npm" + "_" + _h(25),
        "pypi": "pypi" + "-AgEIcHlwaS5vcmc" + _h(15),
        "stripe": "sk" + "_live_" + _h(20),
        "square": "sq0atp" + "-" + _h(25),
        "slack-token": "xoxb" + "-" + _h(15),
        "slack-webhook": "https://hooks.slack.com/services/"
        + _h(5, "A") + "/" + _h(5, "B") + "/" + _h(20, "C"),
        "twilio": "SK" + _h(32),
        "sendgrid": "SG" + "." + _h(22) + "." + _h(43, "b"),
        "mailgun": "key" + "-" + _h(32),
        "discord-bot": "M" + _h(23) + "." + _h(6, "b") + "." + _h(20, "c"),
        "telegram-bot": "123456789" + ":" + _h(30),
        "shopify": "shpat" + "_" + _h(20),
        "database-url": "postgres://user:" + _h(8, "p") + "@host/db",
        "pem-private-key": "-----BEGIN " + "RSA " + "PRIVATE KEY-----",
        "jwt": "eyJ" + _h(6) + ".eyJ" + _h(6, "b") + "." + _h(10, "c"),
        "authorization": "Authorization: Bearer " + "AbCdEfGh1234",
        "client-secret": "client_secret = " + "abcd1234efgh",
        "secret-assignment": "password = " + "abcd1234",
        "tr-iban": "TR" + _h(24, "1"),
        "tr-tc-kimlik": _make_tc("123456789"),
        "credit-card": _card_with_check("401288888888188"),
        "tr-mobile": "0" + "5321234567",
    }


def _make_tc(first9):
    """İlk 9 haneden geçerli bir TC kimlik numarası üretir (kontrol basamakları)."""
    d = [int(c) for c in first9]
    d.append((7 * sum(d[0:9:2]) - sum(d[1:8:2])) % 10)
    d.append(sum(d) % 10)
    return "".join(str(x) for x in d)


def _luhn_ok(digits):
    d = [int(c) for c in digits]
    total = 0
    for i, x in enumerate(reversed(d)):
        if i % 2 == 1:
            total += x * 2 - 9 if x * 2 > 9 else x * 2
        else:
            total += x
    return total % 10 == 0


def _card_with_check(prefix):
    for cd in "0123456789":
        cand = prefix + cd
        if _luhn_ok(cand):
            return cand
    raise AssertionError("Luhn kontrol basamağı bulunamadı")


def _labels(metin):
    return [lab for lab, _n, _p in sir_tara.tara(metin)]


def _run_main(argv, capsys):
    """main() çalıştır; (dönüş_kodu, SystemExit_kodu, stdout, stderr) döndürür."""
    raised = None
    rc = None
    try:
        rc = sir_tara.main(argv)
    except SystemExit as e:
        raised = e.code
    cap = capsys.readouterr()
    return rc, raised, cap.out, cap.err


# ---------------------------------------------------------------------------
# 1) Her desen: gerçek sır yakalanır
# ---------------------------------------------------------------------------

_ALL_LABELS = [lab for lab, _rx in sir_tara.PATTERNS]


def test_pattern_count_and_unique_labels():
    assert len(sir_tara.PATTERNS) == 40
    assert len(_ALL_LABELS) == len(set(_ALL_LABELS))


@pytest.mark.parametrize("label", _ALL_LABELS)
def test_each_pattern_detects_sample(label):
    value = _samples()[label]
    found = sir_tara.tara("once " + value + " sonra")
    assert label in [f[0] for f in found]


@pytest.mark.parametrize("label", _ALL_LABELS)
def test_each_pattern_preview_never_contains_full_value(label):
    value = _samples()[label]
    found = sir_tara.tara("x " + value + " y")
    for _lab, _n, preview in found:
        assert value not in preview


@pytest.mark.parametrize("label", _ALL_LABELS)
def test_each_pattern_reports_correct_line_number(label):
    value = _samples()[label]
    found = sir_tara.tara("satir1\n\n" + value + "\nson")
    assert all(n == 3 for _lab, n, _p in found)


def test_multiple_secrets_reported_in_order():
    a = _samples()["anthropic"]
    g = _samples()["google-ai"]
    found = sir_tara.tara(a + " ve " + g)
    labels = [f[0] for f in found]
    assert labels == ["anthropic", "google-ai"]


# ---------------------------------------------------------------------------
# 2) Kanarya / placeholder: yakalanmamalı (izin kuralı)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "placeholder",
    [
        "xxxxxxxx1",          # xxxx
        "****secret1",        # \*{2,}
        "${SECRET_1}",        # ${...}
        "<TOKEN12>",          # <...>
        "YOUR_API_KEY1",      # YOUR_[A-Z0-9_]*
        "examplekey1",        # example
        "dummy_token1",       # dummy
        "changeme123",        # changeme
        "redacted0123",       # redacted
    ],
)
def test_placeholder_assignments_are_ignored(placeholder):
    assert sir_tara.tara("api_key = " + placeholder) == []


def test_placeholder_keyword_anywhere_in_value_ignored():
    assert sir_tara.tara("secret = my-example-token-1") == []


def test_char_repeat_value_ignored():
    # _placeholder: (.)\1{7,} tam eşleşme
    assert sir_tara.tara("token = " + _h(9, "z")) == []


def test_digitless_assignment_ignored_known_limitation():
    # sir_tara.py:90-91 — rakamsız değer atlanır (bilinen sınır)
    assert sir_tara.tara("password = hunterhunter") == []


def test_placeholder_ascii_ornek_ignored():
    assert sir_tara.tara("parola = ornek1234") == []


# ---------------------------------------------------------------------------
# 3) Yanlış pozitif denemeleri: sıradan kod / hash / uuid / sayı dizisi
# ---------------------------------------------------------------------------

def test_sha256_hash_not_flagged():
    digest = _h(64, "f")
    assert sir_tara.tara("checksum = " + digest) == []


def test_uuid_not_flagged():
    uid = "550e8400" + "-e29b-41d4-a716-" + "446655440000"
    assert sir_tara.tara("id = " + uid) == []


def test_ip_address_not_flagged():
    assert sir_tara.tara("host = 192.168.1.1") == []


def test_long_digit_sequence_not_flagged():
    assert sir_tara.tara("n = " + "1" * 30) == []


def test_timestamp_and_version_not_flagged():
    assert sir_tara.tara("gpt-4o-2024-08-06 surum-1.2.3") == []


def test_env_var_placeholder_not_flagged():
    assert sir_tara.tara('API_KEY: "${API_KEY}"') == []


def test_ordinary_env_getter_not_flagged():
    assert sir_tara.tara('api_key = os.getenv("API_KEY_1")') == []


def test_ordinary_dict_access_not_flagged():
    assert sir_tara.tara('password = config["dbpass1"]') == []


# ---------------------------------------------------------------------------
# 4) Yanlış negatif denemeleri: kaçırılan / atlanan biçimler
# ---------------------------------------------------------------------------

def test_secret_split_across_lines_not_detected():
    # Satır-tabanlı tarama: bölünmüş sır yakalanmaz (bilinen sınır)
    assert sir_tara.tara("sk" + "-" + "ant" + "-\n" + _h(25)) == []


def test_base64_encoded_secret_not_detected():
    raw = _samples()["anthropic"].encode()
    blob = base64.b64encode(raw).decode()
    assert sir_tara.tara("payload = " + blob) == []


def test_uppercase_secret_not_detected():
    # Desenler çoğunlukla büyük/küçük harfe duyarlı
    assert sir_tara.tara("SK" + "-" + "ANT" + "-" + _h(25, "A")) == []


def test_unicode_homoglyph_not_detected():
    cyrillic_a = "\u0430"  # 'a' benzeri Kiril harfi
    assert sir_tara.tara("sk" + "-" + cyrillic_a + "nt" + "-" + _h(25)) == []


def test_secret_with_whitespace_split_not_detected():
    # secret-assignment değeri ilk boşlukta kesilir
    assert sir_tara.tara("password = my verylong secret") == []


def test_secret_with_comma_split_not_detected():
    assert sir_tara.tara("api_key = abc,defghijkl") == []


def test_secret_on_very_long_line_still_detected():
    value = _samples()["anthropic"]
    assert "anthropic" in _labels(_h(100000, "z") + " " + value)


def test_secret_inside_binary_looking_text_still_detected():
    value = _samples()["google-ai"]
    assert "google-ai" in _labels("basura \x01\x02 " + value)


# ---------------------------------------------------------------------------
# 5) TC kimlik: kontrol basamakları
# ---------------------------------------------------------------------------

def test_valid_tc_detected():
    tc = _make_tc("123456789")
    assert "tr-tc-kimlik" in _labels("tc " + tc)


def test_tampered_last_digit_not_detected():
    tc = _make_tc("123456789")
    bad = tc[:-1] + str((int(tc[-1]) + 1) % 10)
    assert "tr-tc-kimlik" not in _labels("tc " + bad)


def test_tampered_tenth_digit_not_detected():
    tc = _make_tc("123456789")
    bad = tc[:9] + str((int(tc[9]) + 1) % 10) + tc[10]
    assert "tr-tc-kimlik" not in _labels("tc " + bad)


def test_leading_zero_tc_invalid():
    tc = _make_tc("123456789")
    assert sir_tara._valid_tc("0" + tc[1:]) is False


def test_valid_tc_embedded_in_longer_digits_not_detected():
    tc = _make_tc("123456789")
    assert "tr-tc-kimlik" not in _labels("x" + tc + "9")


def test_tc_helpers_agree():
    tc = _make_tc("123456789")
    assert sir_tara._valid_tc(tc) is True
    assert len(tc) == 11


@pytest.mark.parametrize("first9", ["111111111", "123456789", "987654321"])
def test_generated_tc_always_valid(first9):
    assert sir_tara._valid_tc(_make_tc(first9)) is True


def test_tc_preview_is_masked_not_raw():
    tc = _make_tc("123456789")
    found = sir_tara.tara("tc " + tc)
    assert found, "TC yakalanmalıydı"
    _lab, _n, preview = found[0]
    assert tc not in preview


def test_tc_preview_masks_all_digits():
    tc = _make_tc("123456789")
    _lab, _n, preview = sir_tara.tara("tc " + tc)[0]
    assert not any(ch.isdigit() for ch in preview.split("(uzunluk")[0])   # önizlemede hane yok; yalnız uzunluk sayısı olabilir


# ---------------------------------------------------------------------------
# 6) Luhn / kredi kartı
# ---------------------------------------------------------------------------

def test_valid_card_detected():
    card = _card_with_check("401288888888188")
    assert "credit-card" in _labels("card " + card)


def test_card_with_spaces_detected():
    card = _card_with_check("401288888888188")
    spaced = " ".join(card[i:i + 4] for i in range(0, 16, 4))
    assert "credit-card" in _labels("card " + spaced)


def test_card_with_dashes_detected():
    card = _card_with_check("401288888888188")
    dashed = "-".join(card[i:i + 4] for i in range(0, 16, 4))
    assert "credit-card" in _labels("card " + dashed)


def test_invalid_luhn_card_not_detected():
    card = _card_with_check("401288888888188")
    bad = card[:-1] + str((int(card[-1]) + 1) % 10)
    assert "credit-card" not in _labels("card " + bad)


def test_repeated_digit_valid_card_not_detected():
    # Tasarım sınırı: len(set(digits)) <= 2 olan kart atlanır (sir_tara.py:95)
    card = "4" + "1" * 14 + "1"
    assert _luhn_ok(card) is True
    assert "credit-card" not in _labels("card " + card)


def test_too_short_number_not_card():
    assert "credit-card" not in _labels("n = " + "4" + "0" * 11)


@pytest.mark.parametrize("prefix", ["401288888888188", "601111111111111", "30569309025904"])
def test_luhn_helper_on_generated_cards(prefix):
    assert sir_tara._valid_luhn(_card_with_check(prefix)) is True


def test_luhn_rejects_tampered():
    card = _card_with_check("401288888888188")
    bad = card[:-1] + str((int(card[-1]) + 1) % 10)
    assert sir_tara._valid_luhn(bad) is False


def test_card_preview_masks_all_digits():
    card = _card_with_check("401288888888188")
    _lab, _n, preview = sir_tara.tara("card " + card)[0]
    assert not any(ch.isdigit() for ch in preview.split("(uzunluk")[0])   # önizlemede hane yok; yalnız uzunluk sayısı olabilir


# ---------------------------------------------------------------------------
# 7) İzin listesi (allowlist) satır işareti
# ---------------------------------------------------------------------------

def test_allowlisted_line_is_skipped():
    value = _samples()["anthropic"]
    assert sir_tara.tara("key " + value + " sir-tara:izin") == []


def test_allowlist_marker_does_not_affect_other_lines():
    value = _samples()["anthropic"]
    found = sir_tara.tara("sir-tara:izin\nkey " + value)
    assert "anthropic" in [f[0] for f in found]


def test_allowlist_marker_midline_substring_matches():
    value = _samples()["anthropic"]
    assert sir_tara.tara(value + " # sir-tara:izin burada") == []


# ---------------------------------------------------------------------------
# 8) _files: dosya seçimi, ikili/UTF-8/büyük/sqlite/sembolik bağ/tekrar
# ---------------------------------------------------------------------------

def test_files_yields_normal_text_file(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("hello")
    assert [p for p in sir_tara._files([str(tmp_path)])] == [f]


def test_files_skips_binary_with_null_byte(tmp_path):
    (tmp_path / "b.dat").write_bytes(b"\x00\x00data")
    (tmp_path / "ok.txt").write_text("hi")
    names = {p.name for p in sir_tara._files([str(tmp_path)])}
    assert names == {"ok.txt"}


def test_files_skips_binary_even_when_passed_directly(tmp_path):
    f = tmp_path / "b.bin"
    f.write_bytes(b"\x00secret")
    assert list(sir_tara._files([str(f)])) == []


def test_files_includes_non_utf8_text(tmp_path):
    f = tmp_path / "latin.txt"
    f.write_bytes(b"caf\xe9 " + _samples()["anthropic"].encode())
    assert list(sir_tara._files([str(f)])) == [f]


def test_files_includes_empty_file(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("")
    assert list(sir_tara._files([str(f)])) == [f]


def test_files_skips_too_large_file(tmp_path):
    f = tmp_path / "big.txt"
    f.write_text("x" * (sir_tara.MAX_BYTES + 1))
    assert list(sir_tara._files([str(f)])) == []


def test_files_includes_file_at_size_limit(tmp_path):
    f = tmp_path / "limit.txt"
    f.write_text("x" * sir_tara.MAX_BYTES)
    assert list(sir_tara._files([str(f)])) == [f]


def test_files_skips_sqlite_named_file(tmp_path):
    f = tmp_path / "cache.sqlite"
    f.write_text("password = abcd1234")
    assert list(sir_tara._files([str(f)])) == []


def test_files_skips_sqlite_case_insensitive(tmp_path):
    f = tmp_path / "DB.SQLite"
    f.write_text("x")
    assert list(sir_tara._files([str(f)])) == []


def test_files_skips_skip_dirs(tmp_path):
    sub = tmp_path / "node_modules"
    sub.mkdir()
    (sub / "x.txt").write_text("password = abcd1234")
    (tmp_path / "keep.txt").write_text("ok")
    names = {p.name for p in sir_tara._files([str(tmp_path)])}
    assert names == {"keep.txt"}


@pytest.mark.parametrize("d", sorted(sir_tara.SKIP_DIRS))
def test_files_skips_each_skip_dir(tmp_path, d):
    sub = tmp_path / d
    sub.mkdir()
    (sub / "x.txt").write_text("sk" + "-" + _h(25))
    assert list(sir_tara._files([str(tmp_path)])) == []


def test_files_deduplicates_symlink_target(tmp_path):
    real = tmp_path / "real.txt"
    real.write_text("sk" + "-" + _h(25))
    link = tmp_path / "link.txt"
    os.symlink(real, link)
    got = list(sir_tara._files([str(tmp_path)]))
    assert len(got) == 1
    assert got[0].name == "real.txt"


def test_files_deduplicates_same_path_twice(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("hi")
    assert len(list(sir_tara._files([str(f), str(f)]))) == 1


def test_files_symlink_only_dir_scanned(tmp_path):
    target = tmp_path / "outside.txt"
    target.write_text("sk" + "-" + _h(25))
    sub = tmp_path / "sub"
    sub.mkdir()
    os.symlink(target, sub / "link.txt")
    got = list(sir_tara._files([str(sub)]))
    assert len(got) == 1
    assert got[0].name == "link.txt"


def test_files_missing_path_raises(tmp_path):
    with pytest.raises(ValueError):
        list(sir_tara._files([str(tmp_path / "nope.txt")]))


# ---------------------------------------------------------------------------
# 9) CLI: çıkış kodu, biçim, JSON
# ---------------------------------------------------------------------------

def _write_secret(tmp_path, name="s.txt"):
    f = tmp_path / name
    f.write_text("satir1\nanahtar " + _samples()["anthropic"] + "\n")
    return f


def test_cli_exit_1_when_found(tmp_path, capsys):
    f = _write_secret(tmp_path)
    rc, raised, out, err = _run_main([str(f)], capsys)
    assert raised is None
    assert rc == 1
    assert "anthropic" in out


def test_cli_exit_0_when_clean(tmp_path, capsys):
    f = tmp_path / "clean.txt"
    f.write_text("merhaba dunya")
    rc, raised, out, err = _run_main([str(f)], capsys)
    assert rc == 0
    assert "0 bulgu" in out


def test_cli_text_output_mark_and_summary(tmp_path, capsys):
    f = _write_secret(tmp_path)
    rc, _raised, out, _err = _run_main([str(f)], capsys)
    assert "⚠" in out
    assert "1 dosya tarandı, 1 bulgu" in out


def test_cli_text_reports_line_number(tmp_path, capsys):
    f = _write_secret(tmp_path)
    _rc, _raised, out, _err = _run_main([str(f)], capsys)
    assert ":2 " in out


def test_cli_never_prints_raw_secret(tmp_path, capsys):
    secret = _samples()["anthropic"]
    f = _write_secret(tmp_path)
    _rc, _raised, out, err = _run_main([str(f)], capsys)
    assert secret not in out
    assert secret not in err


def test_cli_json_valid_and_shape(tmp_path, capsys):
    f = _write_secret(tmp_path)
    _rc, _raised, out, _err = _run_main(["--json", str(f)], capsys)
    data = json.loads(out)
    assert set(data) == {"scanned", "findings", "memory", "info"}
    assert data["scanned"] == 1
    assert data["findings"][0][2] == "anthropic"


def test_cli_json_never_prints_raw_secret(tmp_path, capsys):
    secret = _samples()["anthropic"]
    f = _write_secret(tmp_path)
    _rc, _raised, out, _err = _run_main(["--json", str(f)], capsys)
    assert secret not in out


def test_cli_json_exit_1_when_found(tmp_path, capsys):
    f = _write_secret(tmp_path)
    rc, _raised, _out, _err = _run_main(["--json", str(f)], capsys)
    assert rc == 1


def test_cli_exit_64_for_missing_path(tmp_path, capsys):
    rc, raised, out, err = _run_main([str(tmp_path / "nope.txt")], capsys)
    assert raised is None
    assert rc == 64
    assert "yol bulunamadı" in err


def test_cli_missing_path_message_no_secret(tmp_path, capsys):
    _rc, _raised, out, err = _run_main([str(tmp_path / "nope.txt")], capsys)
    assert _samples()["anthropic"] not in out
    assert _samples()["anthropic"] not in err


def test_cli_exit_64_for_bad_flag(capsys):
    rc, raised, out, err = _run_main(["--badflag"], capsys)
    assert raised == 64
    assert rc is None
    assert "sir-tara:" in err


def test_cli_help_exits_zero(capsys):
    rc, raised, out, err = _run_main(["--help"], capsys)
    assert raised == 0
    assert rc is None
    assert "usage" in out


def test_cli_allowlisted_file_exit_0(tmp_path, capsys):
    f = tmp_path / "a.txt"
    f.write_text("key " + _samples()["anthropic"] + " sir-tara:izin")
    rc, _raised, out, _err = _run_main([str(f)], capsys)
    assert rc == 0
    assert "0 bulgu" in out


def test_cli_multiple_files_aggregate(tmp_path, capsys):
    _write_secret(tmp_path, "a.txt")
    _write_secret(tmp_path, "b.txt")
    rc, _raised, out, _err = _run_main([str(tmp_path / "a.txt"), str(tmp_path / "b.txt")], capsys)
    assert rc == 1
    assert "2 dosya tarandı, 2 bulgu" in out


def test_cli_directory_scan(tmp_path, capsys):
    _write_secret(tmp_path)
    rc, _raised, out, _err = _run_main([str(tmp_path)], capsys)
    assert rc == 1
    assert "1 dosya tarandı, 1 bulgu" in out


def test_cli_json_empty_findings(tmp_path, capsys):
    f = tmp_path / "clean.txt"
    f.write_text("temiz")
    rc, _raised, out, _err = _run_main(["--json", str(f)], capsys)
    data = json.loads(out)
    assert rc == 0
    assert data["findings"] == []
    assert data["scanned"] == 1


# ---------------------------------------------------------------------------
# 10) Çıktı sızıntısı: hiçbir gerçek sır değeri basılmamalı
# ---------------------------------------------------------------------------

def test_output_does_not_leak_any_fixture_secret(tmp_path, capsys):
    samples = _samples()
    body = "baslangic\n" + "\n".join(v for v in samples.values()) + "\n"
    f = tmp_path / "all.txt"
    f.write_text(body)
    _rc, _raised, out, err = _run_main(["--json", str(f)], capsys)
    combined = out + err
    for label, value in samples.items():
        assert value not in combined, "sır sızdı: " + label


def test_output_text_mode_does_not_leak(tmp_path, capsys):
    samples = _samples()
    f = tmp_path / "all.txt"
    f.write_text("\n".join(samples.values()))
    _rc, _raised, out, err = _run_main([str(f)], capsys)
    for value in samples.values():
        assert value not in out
        assert value not in err


def test_preview_is_truncated_to_three_chars_plus_length(tmp_path):
    secret = _samples()["anthropic"]
    (_lab, _n, preview), = sir_tara.tara(secret)
    assert preview.startswith(secret[:3])
    assert "…" in preview
    assert str(len(secret)) in preview


def test_raw_values_not_stored_in_findings(tmp_path):
    secret = _samples()["google-ai"]
    for _lab, _n, preview in sir_tara.tara(secret):
        assert secret != preview


# ---------------------------------------------------------------------------
# 11) --hafiza: hafıza denetimi (ikincil davranış)
# ---------------------------------------------------------------------------

def _make_memory(tmp_path):
    (tmp_path / "MEMORY.md").write_text("# Memory\n- [A](a.md)\n- [B](missing.md)\n")
    (tmp_path / "a.md").write_text(
        "---\nname: a\ndescription: x\nmetadata:\n  type: note\ntype: note\n---\nbody [[ghost]]\n"
    )
    (tmp_path / "orphan.md").write_text("---\nname: o\n---\nbody\n")


def test_audit_memory_reports_missing_target_and_orphan(tmp_path):
    _make_memory(tmp_path)
    findings, notes = sir_tara._audit_memory(tmp_path)
    labels = {f[2] for f in findings}
    assert "indeks-hedefi-yok" in labels
    assert "indekste-olmayan-md" in labels
    assert "eksik-frontmatter" in labels


def test_audit_memory_reports_unresolved_wikilink(tmp_path):
    _make_memory(tmp_path)
    _findings, notes = sir_tara._audit_memory(tmp_path)
    assert any("ghost" in n for n in notes)


def test_audit_memory_missing_memory_md(tmp_path):
    (tmp_path / "x.md").write_text("---\nname: x\n---\n")
    findings, _notes = sir_tara._audit_memory(tmp_path)
    assert any(f[2] == "MEMORY.md-yok" for f in findings)


def test_cli_hafiza_memory_keys_in_json(tmp_path, capsys):
    _make_memory(tmp_path)
    _rc, _raised, out, _err = _run_main(["--json", "--hafiza", str(tmp_path)], capsys)
    data = json.loads(out)
    assert data["memory"]
    assert any("ghost" in n for n in data["info"])