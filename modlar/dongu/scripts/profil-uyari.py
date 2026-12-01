#!/usr/bin/env python3
"""Kabuk kodu olarak yüklenen güvenilir yerel profillerin izinlerini uyarır."""
import os
from pathlib import Path
import stat
import sys


def uyar(yol, bilgi=None):
    p = Path(yol)
    try:
        bilgi = bilgi if bilgi is not None else p.stat()
    except OSError:
        return  # Mevcut yükleyici yok/okunamıyor hatasını verir.
    neden = []
    if bilgi.st_uid != os.geteuid():
        neden.append("sahibi geçerli kullanıcı değil")
    if bilgi.st_mode & stat.S_IWOTH:
        neden.append("dünyaya yazılabilir")
    if bilgi.st_mode & stat.S_IWGRP:
        neden.append("gruba yazılabilir")
    if neden:
        print(f"UYARI profil {p}: {', '.join(neden)}; profil kabuk kodu olarak çalıştırılır", file=sys.stderr)


if __name__ == "__main__":
    for yol in sys.argv[1:]:
        uyar(yol)
