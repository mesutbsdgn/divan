#!/usr/bin/env python3
"""Yalıtılmış haritalarda kimlik/aralık tüketicileri ve F/G altın çıktı sözleşmesi."""
import datetime
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / 'scripts'))
from faz_kimlik import FAZ_KIMLIK_ERE, aralik_ac, bagimliliklar

def yukle(ad, yol):
    spec = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def main():
    alan = Path(sys.argv[1]).resolve(); alan.mkdir(parents=True, exist_ok=True)
    yeni = yukle('yeni', KOK / 'scripts/yol-haritasi.py')
    def harita(ad, metin):
        p = alan / ad / 'YOL_HARITASI.md'; p.parent.mkdir(exist_ok=True)
        p.write_text('<!-- tur-promptu:yol-haritasi v1 -->\n'+metin)
        return p
    ux = harita('ux', '''## [x] UX-D1 · bir
- kabul: true ≥1
## [ ] UX-D2 · iki
- bagimli: UX-D1
- kabul: true ≥1
## [ ] UX-D3 · üç
- bagimli: UX-D1..D2
- kabul: true ≥1
''')
    h = yeni.Harita(ux)
    assert [f.fid for f in h.sonraki(9)[0]] == ['UX-D2']
    assert h.bul('UX-D3').bagimli == ['UX-D1', 'UX-D2']
    ux.write_text(ux.read_text().replace('[ ] UX-D2', '[x] UX-D2'))
    assert [f.fid for f in yeni.Harita(ux).sonraki(9)[0]] == ['UX-D3']
    print('✓ UX-D3, UX-D2 bitmeden sıraya girmiyor; tik sonrası açılıyor')
    assert aralik_ac('UX-D1..D5') == [f'UX-D{i}' for i in range(1,6)]
    assert aralik_ac('UX-D1..UX-D2') == ['UX-D1','UX-D2']
    assert aralik_ac('F3..F5') == ['F3','F4','F5']
    assert aralik_ac('G03..G05') == ['G03','G04','G05']
    for metin in ['UX-D1..B3','F3..G5','F5..F3']:
        try: aralik_ac(metin)
        except ValueError: pass
        else: raise AssertionError(metin)
    assert bagimliliklar('UTF-8 HTTP2 SHA256 UX-D1..D2 F1', {'UX-D1','UX-D2','F1'}) == ['UX-D1','UX-D2','F1']
    assert bagimliliklar('XXF1 UX-D11 suffix-F1', {'F1','UX-D1'}) == []
    for ham in ['UX-D1..D9', 'UX-D1..B2']:
        try: bagimliliklar(ham, {'UX-D1', 'UX-D2'})
        except ValueError: pass
        else: raise AssertionError('bozuk aralık sessizce atlandı')
    print('✓ aralık öneki/sıfır dolgusu ve sıradan sözcük sınırları')
    mix = harita('karisik', '''## [x] F01 · bir
- kabul: true ≥1
## [ ] G3 · iki
- kabul: true ≥1
- bagimli: UX-AI1
## [x] UX-AI1 · üç
- kabul: true ≥1
- bagimli: F01
## [ ] UX-B1 · dört
- kabul: true ≥1
- bagimli: G3
''')
    assert [f.fid for f in yeni.Harita(mix).sonraki(9)[0]] == ['G3']
    dog = yukle('dog', KOK / 'scripts/tur-dogrula.py')
    tik = yukle('tik', KOK / 'scripts/defter-tik-koru.py')
    bir = yukle('bir', KOK / 'scripts/arastirma-birlestir.py')
    kit = yukle('kit', KOK / 'kapilar/tur_kapilari.py')
    assert len(dog.fazlar(mix)) == len(tik.fazlar(mix.read_text().splitlines())) == len(bir.fazlar(mix.read_text())[0]) == 4
    assert kit._FAZ_BASLIK.match('## [ ] UX-AI1 · test').group(1) == 'UX-AI1'
    assert kit._faz_anahtari('ux-ai01') == kit._faz_anahtari('UX-AI1') != kit._faz_anahtari('UX-B1')
    print('✓ karışık F/G/UX haritasını bütün Python tüketicileri okuyor')
    # Arşiv tanımı bağımlılık için de geçerlidir.
    (mix.parent / 'YOL_HARITASI_ARSIV.md').write_text('## [x] UX-E1 · eski\n')
    mix.write_text(mix.read_text()+'## [ ] UX-E2 · yeni\n- bagimli: UX-E1\n- kabul: true ≥1\n')
    assert yeni.Harita(mix).bul('UX-E2').bagimli == ['UX-E1']
    assert yeni.Harita(mix).sonraki(9)[0][-1].fid == 'UX-E2'
    # F/G davranışı: aynı dosya yolunda CLI çıktısı ve değiştirilen baytlar eşit.
    fg = harita('fg', '''## [x] F01 · bir
- kabul: true ≥1
## [ ] G03 · iki
- kabul: true ≥1
- bagimli: F01
## [ ] F04 · üç
- kabul: true ≥1
- bagimli: G03
''')
    kod = fg.read_bytes()
    for komut in [('dogrula',), ('durum',), ('sonraki','-n','4','--liste'), ('talimat',),
                  ('isaretle','G03','--kanit','ölçüldü')]:
        fg.write_bytes(kod)
        r = subprocess.run([sys.executable, '-I', str(KOK/'scripts/yol-haritasi.py'), '--dosya', str(fg), *komut], cwd=fg.parent, capture_output=True)
        norm = lambda s: s.replace(str(fg), '<HARITA>').replace(datetime.date.today().isoformat(), '<BUGUN>')
        sonuc = [r.returncode, norm(r.stdout.decode()), norm(r.stderr.decode()), norm(fg.read_text())]
        import json
        altin = json.loads((KOK/'scripts/fixtures/faz-fg-altin.json').read_text())
        assert sonuc == altin[' '.join(komut)], komut
    print('✓ F/G CLI çıktıları ve mühürlenen dosya BAYT BAYT aynı (5 yol)')
    r=subprocess.run(['bash','-c','. "$1/scripts/faz-kimlik.sh"; printf "%s" "$FAZ_KIMLIK_ERE"','test',str(KOK)],capture_output=True,text=True)
    assert r.returncode == 0 and r.stdout == FAZ_KIMLIK_ERE
    print('✓ kabuk ERE = Python tek kaynak')

if __name__ == '__main__':
    main()
