#!/usr/bin/env python3
"""SKILL.md bölmesini özgün yedekten bayt/satır ve başlık bazında doğrula."""
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
SOURCE = "SKILL.md.yedek-20261018-bolme"
# Kapalı satır aralıkları özgün dosyanın TAMAMINI bir kez kapsar.
PARTS = (
    (1, 15, "SKILL.md"),
    (16, 164, "resources/cagri_ve_kurulum.md"),
    (165, 265, "resources/roller_ve_adaptorler.md"),
    (266, 307, "resources/dosya_koprusu.md"),
    (308, 424, "resources/yol_haritasi.md"),
    (425, 528, "resources/arastirma_akisi.md"),
    (529, 591, "resources/saglik_denetimi.md"),
    (592, 627, "resources/proje_karti.md"),
    (628, 632, "SKILL.md"),
    (633, 701, "resources/model_kombinasyonu.md"),
    (702, 711, "SKILL.md"),
    (712, 728, "resources/kademeli_yukleme.md"),
    (729, 750, "resources/proje_profili.md"),
    (751, 766, "resources/rapor_incelemesi.md"),
    (767, 836, "SKILL.md"),
    (837, 929, "resources/kalici_kurallar.md"),
    (930, 952, "SKILL.md"),
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def inspect():
    original = (ROOT / SOURCE).read_bytes()
    lines = original.splitlines(keepends=True)
    core = (ROOT / "SKILL.md").read_bytes()
    pieces = []
    next_line = 1
    retained = moved = 0
    for start, end, target in PARTS:
        check(start == next_line, f"Kaynak aralığında boşluk/çakışma: {start}")
        next_line = end + 1
        payload = b"".join(lines[start - 1:end])
        content = (ROOT / target).read_bytes()
        check(bool(payload) and content.count(payload) == 1,
              f"Özgün parça aynen ve tek kez bulunamadı: {start}-{end} → {target}")
        offset = content.index(payload)
        extracted = content[offset:offset + len(payload)]
        check(extracted == payload, f"Bayt farkı: {target}")
        check(len(extracted.splitlines(keepends=True)) == end - start + 1,
              f"Satır sayısı farkı: {target}")
        destination_line = content[:offset].count(b"\n") + 1
        pieces.append((start, end, target, destination_line, payload))
        if target == "SKILL.md":
            retained += len(payload)
        else:
            # Yeni kaynakların tamamı özgün parçadır: ekleme/özetleme de yakalanır.
            check(content == payload, f"Kaynak dosyada ek/eksik metin: {target}")
            moved += len(payload)
    check(next_line == len(lines) + 1, "Kaynağın sonu kapsanmadı")
    check(hashlib.sha256(original).hexdigest() == SOURCE_SHA256, "Özgün yedek değişmiş")
    check(b"".join(p[4] for p in pieces) == original, "Geri kurulum farklı")
    check(retained + moved == len(original), "Toplam bayt sayısı farklı")
    check(15_000 <= len(core) <= 20_000, f"Çekirdek hedef dışında: {len(core)} B")

    # §5'in TAMAMI çekirdekte aynıdır; Blok A açıklaması ve ayraç örnekleri dahil.
    anatomy = b"".join(lines[766:836])
    check(core.count(anatomy) == 1, "§5 / Blok A değişmiş")
    template = (ROOT / "resources/prompt_template.md").read_bytes()
    # Bu görevden önceki şablon; tamamının özeti Blok A ve gerçek Blok B ayracını korur.
    check(hashlib.sha256(template).hexdigest() == TEMPLATE_SHA256,
          "resources/prompt_template.md değişmiş")
    check(re.findall(rb"(?m)^=== BLOK B[^\n]*", template) ==
          ["=== BLOK B: TURUN KAPSAMI & GÖREVİ (DİNAMİK SUFFIX) ===".encode()],
          "Şablonun Blok B ayracı farklı")

    # Kod çitindeki örnek ## başlığı dahil her eski başlığın tam metni taşınır.
    header_map = []
    for number, line in enumerate(lines, 1):
        if line.startswith(b"## "):
            start, end, target, destination_line, _ = next(
                p for p in pieces if p[0] <= number <= p[1])
            header_map.append((number, line.decode().strip(), target,
                               destination_line + number - start))
    map_text = (ROOT / "resources/skill_bolme_haritasi.md").read_text()
    for start, end, target, destination_line, payload in pieces:
        row = (f"| {start}–{end} | `{target}:{destination_line}` | "
               f"{len(payload)} / {len(payload)} | {end - start + 1} / {end - start + 1} |")
        check(row in map_text, f"Aralık dökümü eksik/bayat: {start}-{end}")
    check(f"**{len(core)} bayt / {len(core.splitlines())} satır**" in map_text,
          "Haritadaki çekirdek boyutu/satır sayısı bayat")
    for number, heading, target, destination_line in header_map:
        row = f"| {number} | {heading} | `{target}:{destination_line}` |"
        check(row in map_text, f"Başlık haritası eksik/bayat: {number}")
    for number, line in enumerate(lines[836:929], 837):
        if line.startswith(b"### "):
            check(line in core.splitlines(keepends=True),
                  f"Kalıcı kural başlığı çekirdekte yok: {number}")
    # Çekirdekteki göreli Markdown bağlantıları kırık olmamalı.
    for target in re.findall(r"\]\(([^)]+)\)", core.decode()):
        if "://" not in target and not target.startswith("#"):
            check((ROOT / target.split("#")[0]).is_file(), f"Kırık işaretçi: {target}")
    return original, core, pieces, header_map, retained, moved


SOURCE_SHA256 = "f2caec30d86de1449974e5e122e3edca930f67e9541c2866101411281f705873"
TEMPLATE_SHA256 = "bf4cfbe4d27823f5240349145e03da8015a5eb9500b259e6ab5ca37d3b214811"


def main():
    try:
        original, core, pieces, headers, retained, moved = inspect()
    except (OSError, ValueError) as exc:
        print(f"✗ SKILL bölme: {exc}")
        return 1
    for start, end, target, destination_line, payload in pieces:
        print(f"✓ {start}-{end} → {target}:{destination_line}: "
              f"{len(payload)} B / {end - start + 1} satır aynen")
    print(f"✓ Geri kurulum: {len(original)} B = {retained} B çekirdekte özgün "
          f"+ {moved} B taşınan; {len(original.splitlines())} satır korundu")
    print(f"✓ Yeni çekirdek: {len(core)} B; yeni özet/indeks farkı: {len(core) - retained} B")
    print(f"✓ {len(headers)}/{len(headers)} başlık eşlendi; §5, şablon ve Blok B ayracı aynı")
    print("SONUÇ: SKILL bölme bütünlüğü PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
