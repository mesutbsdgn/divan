"""Divan paketi: komut `divan`/`diwan` + tüm dosya ağacı <prefix>/share/divan altına kurulur (bash modları dahil)."""
import os
import pathlib
from setuptools import setup

KOK = pathlib.Path(__file__).resolve().parent
ATLA_KLASOR = {".git", ".venv", "__pycache__", ".pytest_cache", "build", "dist", "divan_cli.egg-info", "incelemeler-20261201"}
ATLA_SON = (".pyc", ".DS_Store", ".tmp")


def veri_dosyalari():
    gruplar = {}
    for dizin, altlar, dosyalar in os.walk(KOK):
        altlar[:] = [a for a in altlar if a not in ATLA_KLASOR and not a.endswith(".egg-info")]
        rel = pathlib.Path(dizin).relative_to(KOK)
        if rel.parts[:1] == ("divan_cli",):
            continue
        for d in dosyalar:
            if d.endswith(ATLA_SON) or d in ("setup.py", "pyproject.toml"):
                continue
            gruplar.setdefault(str(pathlib.Path("share/divan") / rel), []).append(str(rel / d if str(rel) != "." else d))
    return sorted(gruplar.items())


setup(data_files=veri_dosyalari())
