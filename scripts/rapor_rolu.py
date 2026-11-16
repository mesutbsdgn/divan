#!/usr/bin/env python3
"""Uygulayıcı rapor alanını inceleyici çıktısından ayır; kanıtlara dokunma."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROL_KAYDI = ".tur-rapor-rolleri.json"
AD = re.compile(r"^(?P<proje>[A-Za-z0-9_-]+?)_[A-Za-z0-9]+_Tur(?P<no>[0-9]+)_(?:.+_)?raporu\.md$")


def imza(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inceleme_basligi(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    # Yalnız ilk başlık veya açık rol damgası; raporda alıntılanan inceleme sayılmaz.
    heading = next((s for s in text.splitlines() if re.match(r"^#{1,6}\s", s)), "")
    heading = heading.casefold().replace("\u0307", "")
    return ("inceleme raporu" in heading or "inceleyici raporu" in heading
            or "<!-- tur-rapor-rolu: inceleyici -->" in text)


def rol_kaydi(reports):
    path = reports / ROL_KAYDI
    return json.loads(path.read_text()) if path.is_file() else {}


def inceleyici_raporu(path, roller=None):
    if roller is None:
        roller = rol_kaydi(path.parent)
    # Aynı yola daha sonra uygulayıcı yazarsa eski rol kaydı onu dışlamaz.
    return inceleme_basligi(path) or roller.get(path.name) == imza(path)


def adaylar(reports, proje=None):
    return sorted(p for p in reports.glob("*_raporu.md")
                  if (m := AD.fullmatch(p.name)) and (proje is None or m["proje"] == proje))


def uygulayici_raporlari(reports, proje=None):
    roller = rol_kaydi(reports)
    return [p for p in adaylar(reports, proje) if not inceleyici_raporu(p, roller)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("islem", choices=("son", "rapor", "anlik", "kaydet"))
    parser.add_argument("--kok", type=Path, default=Path.cwd())
    parser.add_argument("--proje", required=True)
    parser.add_argument("--gunluk", type=Path)
    a = parser.parse_args()
    reports = a.kok.resolve() / "reports"
    files = adaylar(reports, a.proje)

    def bildir(path):
        line = "İNCELEYİCİ RAPORU SAYILMADI: reports/" + path.name + " (dosya korundu)\n"
        print(line, end="", file=sys.stderr)
        if a.gunluk:
            with a.gunluk.open("a") as f:
                f.write(line)

    if a.islem == "anlik":
        print(json.dumps({p.name: imza(p) for p in files}))
        return
    if a.islem == "kaydet":
        before = json.load(sys.stdin)
        roles = rol_kaydi(reports)
        for p in files:
            sha = imza(p)
            if before.get(p.name) != sha:
                roles[p.name] = sha
                bildir(p)
        if roles:
            (reports / ROL_KAYDI).write_text(json.dumps(roles, indent=2) + "\n")
        return
    roles = rol_kaydi(reports)
    valid = []
    for p in files:
        if inceleyici_raporu(p, roles):
            bildir(p)
        else:
            valid.append(p)
    last = max((int(AD.fullmatch(p.name)["no"]) for p in valid), default=0)
    if a.islem == "son":
        print(last)
    elif last:
        # Eski devral/ikiz sözleşmesi: aynı turda en dolgun uygulayıcı raporu.
        print(max((p for p in valid if int(AD.fullmatch(p.name)["no"]) == last),
                  key=lambda p: p.stat().st_size).name)


if __name__ == "__main__":
    main()
