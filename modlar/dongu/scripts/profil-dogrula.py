#!/usr/bin/env python3
"""Profili bir kez oku; yalnız denetlenmiş aynı içeriği yükleyiciye döndür.

Tanı çıktıları satırın değerini içermez. --denetle içerik döndürmez.
"""
import os
from pathlib import Path
import re
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util
_spec = importlib.util.spec_from_file_location('profil_uyari', Path(__file__).resolve().with_name('profil-uyari.py'))
uyari = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(uyari)

ATAMA = re.compile(r'^[ \t]*(?:export[ \t]+)?([A-Z_][A-Z0-9_]*)=(.*)$')
DEGISKEN = re.compile(r'(?:HOME|PATH|TUR_[A-Z0-9_]*)')


def genisletme(s, i):
    """$ konumundan izinli değişkenin sonu; `${TUR_*:-...}` iç içe olabilir."""
    if s.startswith('${', i):
        m = DEGISKEN.match(s, i + 2)
        if not m:
            raise ValueError('izin verilmeyen değişken genişletmesi')
        j = m.end()
        if j < len(s) and s[j] == '}':
            return j + 1
        if m.group().startswith('TUR_') and s.startswith(':-', j):
            j += 2
            while j < len(s) and s[j] != '}':
                if s[j] == '$':
                    j = genisletme(s, j)
                else:
                    # Varsayılan içindeki tırnaklar kabuk alıntılamasını değiştirmesin.
                    if s[j] in "'\"\\":
                        raise ValueError('varsayılanda tırnak veya kaçış desteklenmiyor')
                    j += 1
            if j < len(s):
                return j + 1
        raise ValueError('izin verilmeyen parametre işleci veya kapanmamış genişletme')
    m = DEGISKEN.match(s, i + 1)
    if not m or (m.end() < len(s) and (s[m.end()].isalnum() or s[m.end()] == '_')):
        raise ValueError('izin verilmeyen değişken genişletmesi')
    return m.end()


def _bos_ya_yorum(s):
    return not s.strip(' \t') or s.lstrip(' \t').startswith('#')


TEHLIKE = [(r'`', 'backtick yasak'), (r'\$\(', 'komut ikamesi yasak'),
           (r'[<>]\(', 'süreç ikamesi yasak'), (r';', 'noktalı virgül yasak'),
           (r'&&|\|\||\|', 'kabuk zinciri/boru yasak'),
           (r'[<>]', 'yönlendirme yasak'),
           (r'\b(?:eval|source)\b|(?:^|\s)\.\s', 'eval/source/nokta komutu yasak')]
EN_COK_SATIR = 400   # çok satırlı tırnaklı değer sınırı


def _tehlike(deger):
    for desen, neden in TEHLIKE:
        if re.search(desen, deger):
            raise ValueError(neden)


def atama_isle(satirlar, i):
    """satirlar[i] bir atama: (anahtar, bos_mu_degil, sonraki_indeks).

    Tek tırnak içi kabukta tamamen zararsızdır (komut ikamesi, `;`, `|`, `&&`, satır
    sonu yorumlanmaz); bu yüzden tek tırnaklı değerler çok satırlı olabilir ve içerik
    denetlenmez. Çift tırnakta yalnız izinli $DEĞİŞKEN genişletmesi ve kaçış kalır;
    tırnaksız değer eskisi kadar sıkıdır.
    """
    s = satirlar[i]
    m = ATAMA.fullmatch(s)
    if not m:
        raise ValueError('yalnız ANAHTAR=DEĞER ataması kabul edilir')
    anahtar, v = m.group(1), m.group(2)
    if v.startswith(("'", '"')):
        tirnak = v[0]
        buf, j, k = v[1:], 0, i
        icerik = []
        while True:
            bitti = False
            while j < len(buf):
                c = buf[j]
                if tirnak == "'":
                    if c == "'":
                        bitti = True; break
                    j += 1; continue
                if c == '\\':
                    if j + 1 >= len(buf):
                        raise ValueError('satır devamı yasak')
                    j += 2; continue
                if c == '"':
                    bitti = True; break
                if c == '`':
                    raise ValueError('backtick yasak')
                if c == '$':
                    j = genisletme(buf, j); continue
                j += 1
            icerik.append(buf[:j])
            if bitti:
                break
            k += 1
            if k >= len(satirlar) or k - i > EN_COK_SATIR:
                raise ValueError('kapanmamış tırnak')
            ln = satirlar[k]
            if '\0' in ln or '\r' in ln:
                raise ValueError('NUL/CR desteklenmiyor')
            buf, j = ln, 0
        kalan = buf[j + 1:]
        if tirnak == '"':
            # Çift tırnak içinde `;`, `|`, `&&`, `<`, `>` kabukta yorumlanmaz; yalnız eval/source
            # sözcüğü ilke olarak engellenir (backtick ve `$(` zaten ayrıştırıcıda reddedilir).
            if re.search(r'\b(?:eval|source)\b|(?:^|\s)\.\s', '\n'.join(icerik)):
                raise ValueError('eval/source/nokta komutu yasak')
        deger = '\n'.join(icerik)
        sonraki = k + 1
    else:
        if s.endswith('\\'):
            raise ValueError('satır devamı yasak')
        j = 0
        while j < len(v) and not v[j].isspace():
            if v[j] in "'\"\\(){}&":
                # { } yalnız doğrulanmış ${...} içinde tüketilir.
                raise ValueError('tırnaksız değerde kabuk sözdizimi veya kaçış yasak')
            if v[j] == '$':
                j = genisletme(v, j); continue
            j += 1
        if j == 0 and v:
            raise ValueError('değer öncesi boşluk kabul edilmez')
        deger, kalan, sonraki = v[:j], v[j:], i + 1
        _tehlike(deger)
    if kalan and not re.fullmatch(r'[ \t]*(?:[ \t]#.*)?', kalan):
        raise ValueError('değerden sonra yalnız boşluk ve # yorum kabul edilir')
    return anahtar, deger, sonraki


def satir_dogrula(s):
    """Tek satırlık uyumluluk API'si (tur-gorev.py üretilen profil satırlarını bununla denetler)."""
    if '\0' in s or '\r' in s:
        raise ValueError('NUL/CR desteklenmiyor')
    if _bos_ya_yorum(s):
        return
    atama_isle([s], 0)


def dogrula_metin(metin, yol, ic_ice=False):
    """(sorun_var_mı, çıktı_metni). Seçmeli ek dosya: TUR_ENV_DAHIL_OPSIYONEL."""
    satirlar = metin.split('\n')
    cikti, sorun, i = [], False, 0
    while i < len(satirlar):
        s = satirlar[i]
        try:
            if '\0' in s or '\r' in s:
                raise ValueError('NUL/CR desteklenmiyor')
            if _bos_ya_yorum(s):
                cikti.append(s); i += 1; continue
            anahtar, deger, sonraki = atama_isle(satirlar, i)
        except ValueError as e:
            print(f'{yol}:{i + 1}: {e}', file=sys.stderr)
            sorun = True; i += 1; cikti.append(s)
            continue
        cikti.extend(satirlar[i:sonraki])
        if anahtar == 'TUR_ENV_CEK_OPSIYONEL':
            try:
                ek = _cek(deger)
            except ValueError as e:
                print(f'{yol}:{i + 1}: {e}', file=sys.stderr)
                sorun = True; ek = None
            if ek:
                cikti.append(ek)
        if anahtar == 'TUR_ENV_DAHIL_OPSIYONEL':
            try:
                ek = _ek_dosya(deger, ic_ice)
            except ValueError as e:
                print(f'{yol}:{i + 1}: {e}', file=sys.stderr)
                sorun = True; ek = None
            if ek:
                cikti.append(ek)
        i = sonraki
    return sorun, '\n'.join(cikti)


def _cek(deger):
    """Tek değişkeni aday dosyalardan ÇEKER; dosyayı kabukta ÇALIŞTIRMAZ.

    Biçim: DEGISKEN:yol1:yol2 (yollar yalnız $HOME altında). Değişken ortamda zaten
    doluysa dokunmaz. İlk bulunan düz `[export ]DEGISKEN=değer` satırı alınır; değer
    yalnız güvenli karakterlerden oluşabilir. Çıktı: tek tırnaklı güvenli export satırı.
    Değer hiçbir yere yazdırılmaz.
    """
    parcalar = deger.strip('"').split(':')
    ad, yollar = parcalar[0], parcalar[1:]
    if not re.fullmatch(r'[A-Z_][A-Z0-9_]*', ad) or not yollar:
        raise ValueError('TUR_ENV_CEK_OPSIYONEL biçimi: DEGISKEN:yol1[:yol2]')
    if os.environ.get(ad):
        return None
    kok = Path.home().resolve()
    for ham in yollar:
        d = ham.replace('${HOME}', str(Path.home())).replace('$HOME', str(Path.home()))
        if '$' in d or '..' in d.split('/') or not d.startswith('/'):
            raise ValueError('çekme yolunda yalnız $HOME kullanılabilir')
        yol = Path(d)
        if not yol.is_file():
            continue
        if kok not in yol.resolve().parents:
            raise ValueError('çekme dosyası $HOME altında olmalı')
        with open(yol, encoding='utf-8', newline='') as f:
            uyari.uyar(str(yol), os.fstat(f.fileno()))
            for ln in f.read().split('\n'):
                m = re.fullmatch(r'[ \t]*(?:export[ \t]+)?' + re.escape(ad) + r'=([A-Za-z0-9._~+/=:@%-]+)[ \t]*', ln)
                if m and m.group(1):
                    return f"export {ad}='{m.group(1)}'"
    return None


def _ek_dosya(deger, ic_ice):
    """İsteğe bağlı ortam dosyası: aynı sıkı dilbilgisi, yalnız $HOME altında, iç içe yok."""
    if ic_ice:
        raise ValueError('ek dosyada TUR_ENV_DAHIL_OPSIYONEL kullanılamaz')
    d = deger.strip('"').replace('${HOME}', str(Path.home())).replace('$HOME', str(Path.home()))
    if '$' in d or '..' in d.split('/'):
        raise ValueError('ek dosya yolunda yalnız $HOME kullanılabilir')
    yol = Path(d)
    kok = Path.home().resolve()
    if not yol.is_absolute() or kok not in (yol.resolve().parents if yol.exists() else yol.parents):
        raise ValueError('ek dosya $HOME altında olmalı')
    if not yol.exists():
        return None                      # isteğe bağlı: yoksa atla (eski `[ -f … ] &&` davranışı)
    try:
        with open(yol, encoding='utf-8', newline='') as f:
            uyari.uyar(str(yol), os.fstat(f.fileno()))
            ek = f.read()
    except (OSError, UnicodeError):
        raise ValueError('ek dosya okunamadı')
    sorun, metin = dogrula_metin(ek, str(yol), ic_ice=True)
    if sorun:
        raise ValueError('ek dosya katı dilbilgisine uymuyor')
    return metin.rstrip('\n')


def oku(yol, kip):
    try:
        with open(yol, encoding='utf-8', newline='') as f:
            uyari.uyar(yol, os.fstat(f.fileno()))
            metin = f.read()
    except (OSError, UnicodeError):
        print(f'{yol}:0: profil okunamadı', file=sys.stderr)
        return None
    if kip == 'kapali':
        return metin
    sorun, cikti = dogrula_metin(metin, yol)
    if sorun and kip == 'zorla':
        return None
    return metin if sorun else cikti


def main():
    args = sys.argv[1:]; denetle = '--denetle' in args
    if denetle: args.remove('--denetle')
    if len(args) != 1:
        return 2
    kip = os.environ.get('TUR_PROFIL_KATI', 'zorla')
    if kip not in ('zorla', 'uyar', 'kapali'):
        print(f'{args[0]}:0: TUR_PROFIL_KATI zorla/uyar/kapali olmalı', file=sys.stderr)
        return 2
    metin = oku(args[0], kip)
    if metin is None: return 2
    if not denetle:
        sys.stdout.write(metin)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
