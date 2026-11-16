#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yol-haritasi.py — tur-promptu yol haritası defteri (biçim v1).

Bir projenin fazlarını TEK bir makine-okunur dosyada tutar: YOL_HARITASI.md.
Hem insan elle düzenler, hem döngü otomatik tik atar. İkisi de aynı dosyaya bakar,
o yüzden süreç kesilmez — nerede kaldıysan oradan devam eder.

Dosya biçimi (v1):

    # PROJE — Yol Haritası
    <!-- tur-promptu:yol-haritasi v1 -->

    ## [ ] F01 · X.509 sertifika güven zinciri
    - amac: TLS el sıkışmasındaki sertifikayı saf ASN.1 ile çözmek
    - dosyalar: core/tls.py, tests/test_tls_cert.py
    - kabul: pytest -q ≥1014 passed, 0 failed, 0 skipped
    - bagimli: —
    - sure: 25dk

    (serbest metin: atomik işler, kasten bozma adımları, tuzaklar…)

Durum imleri:  [ ] bekliyor   [x] bitti   [~] devam ediyor   [!] engelli   [-] iptal

Komutlar:
    durum      [--sayi-bitti]           özet tablo / sadece bitmiş faz sayısı
    sonraki    [-n 4] [--liste]         sıradaki uygun fazlar (tam blok ya da tek satır)
    isaretle   FID --kanit "…" [--tur]  fazı BİTTİ yap
    engelle    FID --neden "…"          fazı ENGELLİ yap
    devam      FID [--not "…"]          fazı DEVAM EDİYOR yap
    ac         FID                      engeli/devamı kaldır, BEKLİYOR'a döndür
    not        FID "metin"              durumu değiştirmeden not düş (elle çalışırken)
    uygula     [dosya]                  inceleyici karar dosyasını (.tur-faz-sonuc) işle
    dogrula                             biçim denetimi
    kur        [--proje AD]             boş yol haritası oluştur

Dosya seçimi: --dosya YOL  ·  yoksa $TUR_YOL_HARITASI  ·  o da yoksa ./YOL_HARITASI.md
"""
import argparse
import datetime
import os
import pathlib
import re
import sys

# -I altında da yalnız fiziksel beceri kökünden içe aktar.
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from faz_kimlik import FAZ_KIMLIK_RE, bagimliliklar

BICIM = "<!-- tur-promptu:yol-haritasi v1 -->"

# Durum imi → (ad, döngü için uygun mu)
DURUMLAR = {
    " ": ("bekliyor", True),
    "x": ("bitti", False),
    "~": ("devam", True),
    "!": ("engelli", False),
    "-": ("iptal", False),
}
IM = {ad: im for im, (ad, _) in DURUMLAR.items()}

BASLIK = re.compile(rf"^#{{2,3}}\s+\[(.)\]\s+({FAZ_KIMLIK_RE})\s*·\s*(.+?)\s*$")
BASLIK_IMSIZ = re.compile(rf"^#{{2,3}}\s+({FAZ_KIMLIK_RE})\s*·\s*(.+?)\s*$")
META = re.compile(r"^-\s*\*{0,2}(amac|dosyalar|kabul|bagimli|sure|bitti|engel|not):\*{0,2}\s*(.*)$", re.I)
KARAR = re.compile(rf"^\s*({FAZ_KIMLIK_RE})\s+(bitti|engelli|devam)\b\s*[·:-]?\s*(.*)$", re.I)


def bugun():
    return datetime.date.today().isoformat()


class Faz:
    def __init__(self, im, fid, baslik, bas, son, heading_level=2):
        self.im = im
        self.fid = fid
        self.baslik = baslik
        self.bas = bas          # başlık satırının indeksi
        self.son = son          # bloğun son satırından SONRAKİ indeks
        self.heading_level = heading_level
        self.meta = {}
        self.tanimli = set()

    @property
    def durum(self):
        return DURUMLAR.get(self.im, ("bilinmiyor", False))[0]

    @property
    def uygun(self):
        return DURUMLAR.get(self.im, ("bilinmiyor", False))[1]

    @property
    def bagimli(self):
        ham = self.meta.get("bagimli", "")
        try:
            return bagimliliklar(ham, self.tanimli)
        except ValueError as e:
            hata(f"{self.fid} bagimli: {e}")


class Harita:
    def __init__(self, yol):
        self.yol = pathlib.Path(yol)
        if not self.yol.is_file():
            hata(f"yol haritası yok: {self.yol}\n"
                 f"  kurmak için:  yol-haritasi.py kur --dosya {self.yol}")
        self.satirlar = self.yol.read_text(encoding="utf-8").splitlines()
        self.fazlar = []
        self._ayristir()
        self.arsiv_bitmis = self._arsiv_bitmisleri()
        self.arsiv_kirik = self._arsiv_imleri({"!", "-"})
        tanimli = {f.fid for f in self.fazlar} | self._arsiv_imleri(set(DURUMLAR))
        for f in self.fazlar:
            f.tanimli = tanimli

    def _arsiv_imleri(self, imler):
        """Arsive tasinmis fazlarin kimlikleri — verilen imlerle sinirli.

        5.16.0 — _arsiv_bitmisleri() yalniz [x] okuyordu. IPTAL [-] ya da ENGELLI [!]
        bir faz arsive tasinirsa erisilmez() onu goremez: ona bagli acik faz artik
        "kirik zincir" sayilmaz, plana yazilir ve dongu her turda kapatamayacagi isi
        kovalar. Olculdu 23 Eyl 2026, PROJEF: arsivde zaten 1 adet [-] faz vardi.
        """
        bulunan = set()
        for ad in (self.yol.stem + "_ARSIV" + self.yol.suffix,
                   "YOL_HARITASI_ARSIV.md", "ARCHIVE_LOG.md"):
            a = self.yol.parent / ad
            if not a.is_file() or a == self.yol:
                continue
            try:
                ham = a.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            for satir in ham.splitlines():
                m = BASLIK.match(satir)
                if m and m.group(1) in imler:
                    bulunan.add(m.group(2).upper())
        return bulunan

    def _arsiv_bitmisleri(self):
        """Arsive tasinmis kapanmis fazlarin kimlikleri.

        5.14.0 — Defter buyuyunce inceleyici kapanmis fazlari ayri bir arsiv
        dosyasina tasiyor. Arac yalnizca canli defteri okudugu icin arsivdeki
        bir faza 'bagimli' olan her faz SONSUZA DEK atlanir: bagimli kimlik
        'bitmisler' kumesinde yok, dolayisiyla kosul hicbir zaman saglanmaz.
        Olculdu 11 Eyl 2026, PROJEA: F41 'bagimli: F13' tasiyordu, F13 arsive
        gitmisti; faz her turda atlandi ve sonunda bagimlilik ELLE silindi —
        yani defter, aracin kusuru yuzunden tahrif edildi.
        """
        bitmis = set()
        for ad in (self.yol.stem + "_ARSIV" + self.yol.suffix,
                   "YOL_HARITASI_ARSIV.md", "ARCHIVE_LOG.md"):
            a = self.yol.parent / ad
            if not a.is_file() or a == self.yol:
                continue
            try:
                ham = a.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            for satir in ham.splitlines():
                m = BASLIK.match(satir)
                if m and m.group(1) == "x":
                    bitmis.add(m.group(2).upper())
        return bitmis

    def _ayristir(self):
        imsiz = []
        basliklar = []
        for i, s in enumerate(self.satirlar):
            m = BASLIK.match(s)
            if m:
                basliklar.append((i, m.group(1), m.group(2), m.group(3)))
                continue
            m2 = BASLIK_IMSIZ.match(s)
            if m2:
                imsiz.append((i + 1, m2.group(1)))
        if imsiz and not basliklar:
            hata("Yol haritasında durum imi yok. Başlıklar '## [ ] F01 · konu' biçiminde olmalı.\n"
                 "  Örnek satır %d: %s" % (imsiz[0][0], self.satirlar[imsiz[0][0] - 1]))
        for k, (i, im, fid, baslik) in enumerate(basliklar):
            son = basliklar[k + 1][0] if k + 1 < len(basliklar) else len(self.satirlar)
            # sonraki '## ' başlığı faz değilse blok orada biter
            for j in range(i + 1, son):
                if self.satirlar[j].startswith("## ") and not BASLIK.match(self.satirlar[j]):
                    son = j
                    break
            heading_level = len(self.satirlar[i]) - len(self.satirlar[i].lstrip("#"))
            f = Faz(im, fid, baslik, i, son, heading_level)
            for j in range(i + 1, son):
                m = META.match(self.satirlar[j])
                if m:
                    f.meta.setdefault(m.group(1).lower(), m.group(2).strip())
            self.fazlar.append(f)
        self.imsiz = imsiz

    # --- sorgular -----------------------------------------------------------
    def bul(self, fid):
        fid = fid.upper()
        for f in self.fazlar:
            if f.fid == fid:
                return f
        hata(f"faz yok: {fid}   (tanımlı: {', '.join(x.fid for x in self.fazlar) or 'hiç'})")

    def bitmisler(self):
        return {f.fid for f in self.fazlar if f.im == "x"} | getattr(self, "arsiv_bitmis", set())

    def sonraki(self, adet):
        bitti = self.bitmisler()
        secilen, atlanan = [], []
        for f in self.fazlar:
            if len(secilen) >= adet:
                break
            if not f.uygun:
                continue
            eksik = [d for d in f.bagimli if d not in bitti]
            if eksik:
                atlanan.append((f, eksik))
                continue
            secilen.append(f)
        return secilen, atlanan

    def erisilmez(self):
        """Bagimlilik zinciri ENGELLI [!] ya da IPTAL [-] bir faza dayanan fazlar.

        Bunlar o kosuda ASLA kapanmaz: engel disaridan (anahtar, onay, erisim)
        kalkmadikca zincir acilmaz. Plana yazmak dongunun kapatamayacagi bir isi
        kovalamasidir. Olculdu 9 Eyl 2026, PROJEC: 5 tur, 0 faz — plan F03/F05/
        F06/F07 diyordu, F03 -> F02[!], F05 -> F04[!], F06 -> F05, F07 -> F06."""
        kirik = ({f.fid for f in self.fazlar if f.im in ("!", "-")}
                 | getattr(self, "arsiv_kirik", set()))
        while True:
            yeni = {f.fid for f in self.fazlar
                    if f.fid not in kirik and any(d in kirik for d in f.bagimli)}
            if not yeni:
                return kirik
            kirik |= yeni

    def sirali(self, adet):
        """Plan sirasindaki ilk N acik faz.

        'sonraki' SU AN baslatilabilir olani verir; 'sirali' kosunun plan
        listesini verir — zincirli haritada F02 henuz baslatilamaz ama ayni
        kosuda F01'den sonra kapanacagi icin plana yazilir. Zincir engelli bir
        faza dayaniyorsa yazilmaz; bkz. erisilmez()."""
        kirik = self.erisilmez()
        return [f for f in self.fazlar if f.uygun and f.fid not in kirik][:adet]

    def blok(self, f):
        return "\n".join(self.satirlar[f.bas:f.son]).rstrip()

    # --- yazma --------------------------------------------------------------
    def _im_yaz(self, f, yeni_im):
        self.satirlar[f.bas] = f"{'#' * f.heading_level} [{yeni_im}] {f.fid} · {f.baslik}"
        f.im = yeni_im

    def _meta_yaz(self, f, anahtar, deger):
        """Meta satırını ekler ya da değiştirir; başlığın hemen altındaki blokta durur."""
        yeni = f"- {anahtar}: {deger}"
        for j in range(f.bas + 1, f.son):
            m = META.match(self.satirlar[j])
            if m and m.group(1).lower() == anahtar:
                self.satirlar[j] = yeni
                return
        # yoksa: başlıktan sonraki ilk satıra ekle
        self.satirlar.insert(f.bas + 1, yeni)
        for g in self.fazlar:
            if g.bas > f.bas:
                g.bas += 1
                g.son += 1
        f.son += 1

    def _meta_sil(self, f, anahtar):
        for j in range(f.bas + 1, f.son):
            m = META.match(self.satirlar[j])
            if m and m.group(1).lower() == anahtar:
                del self.satirlar[j]
                for g in self.fazlar:
                    if g.bas > f.bas:
                        g.bas -= 1
                        g.son -= 1
                f.son -= 1
                return True
        return False

    def _not_ekle(self, f, metin):
        yeni = f"- not: {bugun()} · {metin}"
        yer = f.bas + 1
        for j in range(f.bas + 1, f.son):
            if META.match(self.satirlar[j]):
                yer = j + 1
            else:
                break
        self.satirlar.insert(yer, yeni)
        for g in self.fazlar:
            if g.bas > f.bas:
                g.bas += 1
                g.son += 1
        f.son += 1

    def kaydet(self):
        gecici = self.yol.with_suffix(self.yol.suffix + ".yeni")
        gecici.write_text("\n".join(self.satirlar).rstrip() + "\n", encoding="utf-8")
        os.replace(gecici, self.yol)


def hata(mesaj, kod=1):
    print(mesaj, file=sys.stderr)
    sys.exit(kod)


def dosya_sec(arg):
    if arg:
        return arg
    ort = os.environ.get("TUR_YOL_HARITASI", "").strip()
    if ort:
        return ort
    return "YOL_HARITASI.md"


# --- komutlar ---------------------------------------------------------------
def k_durum(a):
    h = Harita(dosya_sec(a.dosya))
    if a.sayi_bitti:
        print(len(h.bitmisler()))
        return 0
    if a.sayi_kalan:
        # Bagimliligi GOZETMEZ: F02 su an F01'i bekliyor olabilir ama bu kosuda
        # F01 bitince sirasi gelir. Butce hesabi bu sayiya bakar.
        print(len([f for f in h.fazlar if f.uygun]))
        return 0
    sayac = {}
    for f in h.fazlar:
        sayac[f.durum] = sayac.get(f.durum, 0) + 1
    print(f"{h.yol}  ·  {len(h.fazlar)} faz")
    print()
    for f in h.fazlar:
        bilgi = f.meta.get("bitti") or f.meta.get("engel") or f.meta.get("amac", "")
        print(f"  [{f.im}] {f.fid}  {f.durum:<9} {f.baslik[:46]:<46} {bilgi[:40]}")
    print()
    print("  " + " · ".join(f"{ad}: {sayac.get(ad, 0)}"
                            for ad in ("bitti", "devam", "bekliyor", "engelli", "iptal")))
    sec, atl = h.sonraki(1)
    if sec:
        print(f"  sıradaki: {sec[0].fid} · {sec[0].baslik}")
    elif atl:
        f, eksik = atl[0]
        print(f"  sıradaki YOK — {f.fid} şunları bekliyor: {', '.join(eksik)}")
    else:
        print("  sıradaki YOK — tüm fazlar kapandı")
    return 0


def k_sonraki(a):
    h = Harita(dosya_sec(a.dosya))
    sec, atl = h.sonraki(a.n)
    if not sec:
        print("(uygun faz yok)", file=sys.stderr)
        for f, eksik in atl:
            print(f"  {f.fid} bekliyor: {', '.join(eksik)}", file=sys.stderr)
        return 3
    if a.liste:
        for f in sec:
            print(f"{f.fid} · {f.baslik}")
        return 0
    for f in sec:
        print(h.blok(f))
        print()
    return 0


def _arsivden_blok(h, fid):
    """Arsive tasinmis fazin blogunu bulur — 'goster' arsivi de gormeli.

    5.16.0 — Arsivleme sonrasi kapanmis faz canli defterde yok; `goster F174` "faz yok"
    diyip ajani yine kabuk komutlariyla dosya aramaya iterdi. Kapi ile aracin gorusu
    ayni olmali: dogrula arsivdeki fazi tanimli sayiyorsa goster de basabilmeli.
    """
    fid = fid.upper()
    for ad in (h.yol.stem + "_ARSIV" + h.yol.suffix, "YOL_HARITASI_ARSIV.md", "ARCHIVE_LOG.md"):
        a = h.yol.parent / ad
        if not a.is_file() or a == h.yol:
            continue
        satirlar = a.read_text(encoding="utf-8", errors="replace").splitlines()
        bas = None
        for i, satir in enumerate(satirlar):
            m = BASLIK.match(satir)
            if m and m.group(2).upper() == fid:
                bas = i
            elif bas is not None and satir.startswith("## "):
                return a.name, "\n".join(satirlar[bas:i]).rstrip()
        if bas is not None:
            return a.name, "\n".join(satirlar[bas:]).rstrip()
    return None, None


def k_goster(a):
    """Fazi KIMLIGINE gore basar — defterde arama yapmadan.

    5.15.0 — Olculdu 23 Eyl 2026, PROJEF: defter 522 KB / 211 faz. Tur promptu
    fazin kimligini veriyor ama blogu vermiyordu; kimlige gore basan komut da yoktu.
    Uygulayici blogu bulmak icin her turda 5-8 deneme-yanilma kabugu kosturuyordu
    (`grep -A 40 "^- \\[ \\] F247"` gibi yanlis desenler, sonra ust uste binen
    `sed -n '2697,2800p'` pencereleri); her cagri tum konusmayi yeniden gonderdigi
    icin bedeli blogun kendisinin (2,6 KB) kat kat ustundeydi. Tek komut = tek blok.
    """
    h = Harita(dosya_sec(a.dosya))
    ilk = True
    tanimli = {x.fid for x in h.fazlar}
    for fid in a.faz:
        if fid.upper() not in tanimli:
            ad, blok = _arsivden_blok(h, fid)
            if blok:
                if not ilk:
                    print()
                ilk = False
                print(f"<!-- {fid.upper()} arşivde: {ad} -->")
                print(blok)
                continue
        f = h.bul(fid)
        if not ilk:
            print()
        ilk = False
        print(h.blok(f))
        if a.bagimli:
            bitti = h.bitmisler()
            if f.bagimli:
                print()
                print("<!-- bagimliliklar (bu blok disindan) -->")
                for d in f.bagimli:
                    if d in h.arsiv_bitmis:
                        print(f"- {d} · [x] arsivde (kapanmis)")
                        continue
                    hedef = next((x for x in h.fazlar if x.fid == d), None)
                    if hedef is None:
                        print(f"- {d} · TANIMSIZ — defterde yok")
                    else:
                        print(f"- {d} · [{hedef.im}] {hedef.baslik}"
                              + ("" if d in bitti else "  ← HENUZ KAPANMADI"))
    return 0


def k_arsivle(a):
    """Kapanmis [x] fazlari arsive tasir — canli defteri kucultur, hicbir satiri silmez.

    5.16.0 — Olculdu 23 Eyl 2026, PROJEF: canli defter 522 KB / 211 faz, bunun
    205'i KAPANMIS. Uygulayici her turda o defterin icinde blok ariyor; arsiv dosyasi
    zaten vardi ama kapanmislar tasinmamisti. Tasima guvenli: _arsiv_bitmisleri()
    arsivdeki [x] kimlikleri 'bitmisler' kumesine katar, yani 'bagimli: F13' zinciri
    kirilmaz (bkz. 5.14.0). Arastirma kapisinin 'eski bloklar bayt bayt ayni' denetimi
    de kirilmaz: o denetim TEK birlestirme isleminin oncesi/sonrasini karsilastirir,
    tasima sonrasi yeni taban kendiliginden gecerli olur.

    Canli defterde KALANLAR: acik/engelli/iptal her faz · son N kapanmis faz (--son-bitti)
    · acik bir fazin 'bagimli:' satirinda adi gecen kapanmis fazlar (zinciri tek dosyada
    okunur tutmak icin).
    """
    import hashlib
    import subprocess
    h = Harita(dosya_sec(a.dosya))
    ars = pathlib.Path(a.arsiv) if a.arsiv else h.yol.parent / (h.yol.stem + "_ARSIV" + h.yol.suffix)
    if ars.resolve() == h.yol.resolve():
        hata("arşiv dosyası defterin kendisi olamaz")

    tasinabilir_im = {"x", "-"} if getattr(a, "iptalleri_de", False) else {"x"}
    kapanmis = [f for f in h.fazlar if f.im in tasinabilir_im]
    son_kume = {f.fid for f in kapanmis[-a.son_bitti:]} if a.son_bitti > 0 else set()
    acik_bagimli = {d for f in h.fazlar if f.im != "x" for d in f.bagimli}
    tasinacak = [f for f in kapanmis if f.fid not in son_kume and f.fid not in acik_bagimli]

    if not tasinacak:
        print("taşınacak kapanmış faz yok")
        return 0

    eski_satir = list(h.satirlar)
    eski_ars = ars.read_text(encoding="utf-8").splitlines() if ars.is_file() else []
    eski_bitmis = h.bitmisler()
    eski_sonraki = [f.fid for f in h.sirali(99)]
    eski_erisilmez = h.erisilmez()
    bloklar = {f.fid: hashlib.md5(h.blok(f).encode()).hexdigest() for f in tasinacak}

    kume = {f.bas: (f.son, f.fid) for f in tasinacak}
    bugun_str = bugun()
    yeni_satir, tasinan_satir, isaretciler, i, grup = [], [], [], 0, []
    while i < len(eski_satir):
        if i in kume:
            son, fid = kume[i]
            tasinan_satir.extend(eski_satir[i:son])
            grup.append(fid)
            i = son
            continue
        if grup:
            isaretciler.append(f"- {grup[0]}–{grup[-1]} ({len(grup)} kapanmış faz) → `{ars.name}` ({bugun_str})"
                               if len(grup) > 1 else
                               f"- {grup[0]} (kapanmış) → `{ars.name}` ({bugun_str})")
            yeni_satir.append(isaretciler[-1])
            grup = []
        yeni_satir.append(eski_satir[i]); i += 1
    if grup:
        isaretciler.append(f"- {grup[0]}–{grup[-1]} ({len(grup)} kapanmış faz) → `{ars.name}` ({bugun_str})"
                           if len(grup) > 1 else
                           f"- {grup[0]} (kapanmış) → `{ars.name}` ({bugun_str})")
        yeni_satir.append(isaretciler[-1])

    ars_basligi = f"## Arşive taşındı — {bugun_str} ({h.yol.name} · {len(tasinacak)} faz)"
    yeni_ars = eski_ars + ["", ars_basligi, ""] + tasinan_satir

    kb_once = sum(len(s) + 1 for s in eski_satir) / 1024
    kb_sonra = sum(len(s) + 1 for s in yeni_satir) / 1024
    print(f"defter: {h.yol.name} · {len(h.fazlar)} faz ({len(kapanmis)} kapanmış) · {kb_once:.1f} KB")
    print(f"taşınacak: {len(tasinacak)} kapanmış faz · kalan defter {kb_sonra:.1f} KB "
          f"(%{100 * (1 - kb_sonra / kb_once):.0f} küçülür)")
    print(f"kalıyor: {len(h.fazlar) - len(tasinacak)} faz "
          f"(açık/engelli {len([f for f in h.fazlar if f.im != 'x'])} · "
          f"son {len(son_kume)} kapanmış · açık fazın bağımlısı {len(acik_bagimli & {f.fid for f in kapanmis})})")

    zaten_arsivde = set()
    for satir in eski_ars:
        m = BASLIK.match(satir)
        if m and m.group(2).upper() in bloklar:
            zaten_arsivde.add(m.group(2).upper())
    if zaten_arsivde:
        print(f"UYARI: {len(zaten_arsivde)} fazın arşivde ESKİ bir kopyası zaten var "
              f"({', '.join(sorted(zaten_arsivde)[:6])}{'…' if len(zaten_arsivde) > 6 else ''}); "
              f"canlı defterdeki kopya sona eklenir, eskisi silinmez.")

    # --- güvenceler ---------------------------------------------------------
    import collections as _c
    fark = (_c.Counter(eski_satir) + _c.Counter(eski_ars)) - (_c.Counter(yeni_satir) + _c.Counter(yeni_ars))
    kayip = {k: v for k, v in fark.items() if k.strip()}
    if kayip:
        hata(f"REDDEDİLDİ — {sum(kayip.values())} satır kayboldu: {list(kayip)[:2]}", 3)

    # Dogrulama, defter ve arsiv YAN YANA ve KENDI ADLARIYLA dururken yapilir: arac
    # arsivi "<defter kok>_ARSIV.md" diye arar; aday dosyayi tek basina denetlersek
    # tasidigimiz fazlari "tanimsiz" gorur. Olculdu 23 Eyl 2026, PROJEF: F178 -> F174.
    import tempfile
    _gec = tempfile.TemporaryDirectory(prefix="arsivle-")
    aday = pathlib.Path(_gec.name) / h.yol.name
    aday_ars = pathlib.Path(_gec.name) / ars.name
    aday.write_text("\n".join(yeni_satir) + "\n", encoding="utf-8")
    aday_ars.write_text("\n".join(yeni_ars) + "\n", encoding="utf-8")
    try:
        betik = pathlib.Path(__file__)
        r = subprocess.run([sys.executable, str(betik), "--dosya", str(aday), "dogrula"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print((r.stdout or r.stderr).strip()[:600])
            hata("REDDEDİLDİ — biçim denetimi kırmızı", 3)

        yeni_h = Harita(aday)
        yeni_ars_kumesi = set()
        for satir in yeni_ars:
            m = BASLIK.match(satir)
            if m and m.group(1) == "x":
                yeni_ars_kumesi.add(m.group(2).upper())
        if (yeni_h.bitmisler() | yeni_ars_kumesi) != eski_bitmis:
            eksik = eski_bitmis - (yeni_h.bitmisler() | yeni_ars_kumesi)
            hata(f"REDDEDİLDİ — kapanmış faz kümesi değişti (kayıp: {sorted(eksik)[:5]})", 3)
        if [f.fid for f in yeni_h.sirali(99)] != eski_sonraki:
            hata("REDDEDİLDİ — sıradaki faz listesi değişti", 3)
        if yeni_h.erisilmez() != eski_erisilmez:
            f1 = eski_erisilmez ^ yeni_h.erisilmez()
            hata(f"REDDEDİLDİ — erişilmez faz kümesi değişti: {sorted(f1)[:5]}", 3)
        # Dogrulama YALNIZ bu calismada eklenen kuyrukta yapilir: arsivde ayni kimlikten
        # ESKI bir kopya bulunabiliyor (olculdu 23 Eyl 2026, PROJED: F15 hem defterde
        # hem arsivde vardi, icerikleri farkliydi). Bastan tarayan denetim eski kopyayi
        # bulup "bayt bayt ayni degil" der — yanlis alarm; otorite canli defterden gelen
        # kopyadir, o da kuyruktadir.
        kuyruk = yeni_ars[len(eski_ars):]
        for fid, md5 in bloklar.items():
            gov = []
            al = False
            for satir in kuyruk:
                m = BASLIK.match(satir)
                if m:
                    if al:
                        break
                    al = (m.group(2).upper() == fid)
                if al:
                    gov.append(satir)
            if hashlib.md5("\n".join(gov).rstrip().encode()).hexdigest() != md5:
                hata(f"REDDEDİLDİ — {fid} bloğu arşivde bayt bayt aynı değil", 3)
        print(f"güvence: satır kaybı yok · biçim geçerli · kapanmış küme aynı ({len(eski_bitmis)}) · "
              f"sıradaki liste aynı ({len(eski_sonraki)}) · erişilmez küme aynı "
              f"({len(eski_erisilmez)}) · {len(bloklar)} blok md5 eşit")
    finally:
        pass

    if not a.uygula:
        _gec.cleanup()
        print("\nKURU KOŞUM — hiçbir dosya değişmedi (--uygula ile taşınır)")
        return 0

    damga = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    h.yol.with_suffix(h.yol.suffix + f".arsivle-yedek-{damga}").write_text(
        "\n".join(eski_satir) + "\n", encoding="utf-8")
    if eski_ars:
        ars.with_suffix(ars.suffix + f".arsivle-yedek-{damga}").write_text(
            "\n".join(eski_ars) + "\n", encoding="utf-8")
    import shutil
    shutil.move(str(aday), str(h.yol))
    shutil.move(str(aday_ars), str(ars))
    _gec.cleanup()
    print(f"\nTAŞINDI · defter {kb_sonra:.1f} KB · arşiv {sum(len(s) + 1 for s in yeni_ars) / 1024:.1f} KB "
          f"· yedek: *.arsivle-yedek-{damga}")
    return 0


def k_isaretle(a):
    h = Harita(dosya_sec(a.dosya))
    f = h.bul(a.fid)
    if f.im == "x":
        print(f"{f.fid} zaten bitti — dokunulmadı ({f.meta.get('bitti', '')})")
        return 0
    bitti = h.bitmisler()
    eksik = [d for d in f.bagimli if d not in bitti]
    if eksik and not a.zorla:
        hata(f"{f.fid} bağımlı olduğu {', '.join(eksik)} bitmeden kapatılamaz "
             f"(gerekiyorsa --zorla).", 4)
    parcalar = [bugun()]
    if a.tur:
        parcalar.append(a.tur)
    parcalar.append(a.kanit)
    h._im_yaz(f, "x")
    h._meta_yaz(f, "bitti", " · ".join(p for p in parcalar if p))
    h.kaydet()
    kalan = len([x for x in h.fazlar if x.uygun])
    print(f"✓ {f.fid} bitti — {f.baslik}   (kalan uygun faz: {kalan})")
    return 0


def k_engelle(a):
    h = Harita(dosya_sec(a.dosya))
    f = h.bul(a.fid)
    if f.im == "x":
        # Bitmis faz geri acilmaz: eski/bayat bir prompttan gelen karar elle
        # kapatilmis fazi sessizce [!]/[~] yapiyordu (23 Eyl 2026, PROJEC F249:
        # 15:12'de elle [x], 20:09'da bayat Tur349 promptu "F249 engelli" istedi).
        print(f"{f.fid} zaten bitti — geri açılmadı ({f.meta.get('bitti', '')})")
        return 0
    h._im_yaz(f, "!")
    h._meta_yaz(f, "engel", f"{bugun()} · {a.neden}")
    h.kaydet()
    print(f"! {f.fid} engelli — {a.neden}")
    return 0


def k_devam(a):
    h = Harita(dosya_sec(a.dosya))
    f = h.bul(a.fid)
    if f.im == "x":
        # Bitmis faz geri acilmaz: eski/bayat bir prompttan gelen karar elle
        # kapatilmis fazi sessizce [!]/[~] yapiyordu (23 Eyl 2026, PROJEC F249:
        # 15:12'de elle [x], 20:09'da bayat Tur349 promptu "F249 engelli" istedi).
        print(f"{f.fid} zaten bitti — geri açılmadı ({f.meta.get('bitti', '')})")
        return 0
    h._im_yaz(f, "~")
    if a.notu:
        h._not_ekle(f, a.notu)
    h.kaydet()
    print(f"~ {f.fid} devam ediyor")
    return 0


def k_ac(a):
    h = Harita(dosya_sec(a.dosya))
    f = h.bul(a.fid)
    eski_bitti = f.meta.get("bitti")
    h._im_yaz(f, " ")
    silindi = h._meta_sil(f, "engel")
    if eski_bitti:
        # Eski kanit satiri kalirsa "bekliyor" satiri bitmis gibi gorunur; nota tasi.
        h._meta_sil(f, "bitti")
        h._not_ekle(f, f"yeniden açıldı — önceki kapanış: {eski_bitti}")
    h.kaydet()
    ek = []
    if silindi:
        ek.append("engel kaydı silindi")
    if eski_bitti:
        ek.append("önceki kapanış nota taşındı")
    print(f"  {f.fid} bekliyor durumuna döndü" + (" · " + ", ".join(ek) if ek else ""))
    return 0


def k_not(a):
    h = Harita(dosya_sec(a.dosya))
    f = h.bul(a.fid)
    h._not_ekle(f, a.metin)
    h.kaydet()
    print(f"· {f.fid} nota işlendi")
    return 0


def _coklu_uygula(a, kd, ham, kararlar):
    """Birden cok karar satirini sirayla isler (17 Eyl 2026).

    Her satir icin tek-kararli yolun aynisini kullanir: gecici bir karar dosyasi
    yazip `k_uygula`yi yeniden cagirir. Boylece bagimlilik kapisi, `.islenemedi`
    tasimasi ve idempotenslik tek yerde kalir — kural kopyalanmaz.

    Dosya, YALNIZ hepsi basariyla islenirse silinir. Biri duserse kalan ham icerik
    (dusen satirlar) `.islenemedi` dosyasina tasinir; kanit ucmaz.
    """
    import tempfile
    dusen, ilk_hata = [], 0
    for satir, _ in kararlar:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False,
                                         dir=str(kd.parent), suffix=".tur-karar") as fh:
            fh.write(satir + "\n")
            gecici = pathlib.Path(fh.name)
        alt = argparse.Namespace(**vars(a))
        alt.karar = str(gecici)
        try:
            rc = k_uygula(alt)
        finally:
            gecici.unlink(missing_ok=True)
            gecici.with_suffix(gecici.suffix + ".islenemedi").unlink(missing_ok=True)
        if rc not in (0, None):
            dusen.append(satir)
            ilk_hata = ilk_hata or rc
    if dusen:
        hedef = kd.with_suffix(kd.suffix + ".islenemedi")
        hedef.write_text("# islenemedi: {} karardan {} tanesi\n{}\n".format(
            len(kararlar), len(dusen), "\n".join(dusen)), encoding="utf-8")
        kd.unlink(missing_ok=True)
        print(f"  {len(dusen)} karar işlenemedi, saklandı: {hedef}", file=sys.stderr)
        return ilk_hata
    kd.unlink(missing_ok=True)
    return 0


def k_uygula(a):
    """İnceleyicinin yazdığı karar dosyasını işler. Dosya yoksa HİÇBİR ŞEY yapmaz —
    tik atılmaması güvenli varsayılandır."""
    kd = pathlib.Path(a.karar or ".tur-faz-sonuc")
    if not kd.is_file():
        print(f"karar dosyası yok ({kd}) — tik atılmadı", file=sys.stderr)
        return 3
    ham = kd.read_text(encoding="utf-8", errors="replace").strip()

    def sakla(sebep):
        """Isleyemedigimiz karari SILME — kanit ucar.

        Eski surum dosyayi okur okumaz siliyordu; karar reddedilince olcum yalnizca
        DONGU_GUNLUGU satirinda kaliyordu. Olculdu 10 Eyl 2026, PROJEC: F27 ve F30
        gercekten bitmisti, tik bagimlilik yuzunden reddedildi ve kanit dosyasi
        silindi. Artik yanina sebebiyle birlikte tasiniyor; sonraki tur onu karar
        sanmasin diye adi degisiyor."""
        hedef = kd.with_suffix(kd.suffix + ".islenemedi")
        hedef.write_text(f"# islenemedi: {sebep}\n{ham}\n", encoding="utf-8")
        kd.unlink(missing_ok=True)
        print(f"  karar saklandi: {hedef}", file=sys.stderr)

    if not ham:
        kd.unlink(missing_ok=True)
        print("karar dosyası boş — tik atılmadı", file=sys.stderr)
        return 3

    # COK KARARLI DOSYA (17 Eyl 2026 duzeltmesi). Eski surum `ham.splitlines()[0]`
    # okuyup dosyayi siliyordu: bir turda IKI faz kapandiginda ikinci karar iz
    # birakmadan ucuyordu. Olculdu 15 Eyl 2026, PROJEF: Tur170 F73+F75'i kapatti,
    # F73 ve F76 deftere islendi ama F75 hic tiklenmedi ve 41 tur boyunca
    # ACIK_SORUNLAR'da "muhtemelen kayip" diye durdu. Artik TUM karar satirlari
    # sirayla islenir; biri duserse dosya SILINMEZ, kalanlariyla .islenemedi'ye tasinir.
    satirlar = [s for s in (x.strip() for x in ham.splitlines())
                if s and not s.startswith("#")]
    eslesen = [(s, KARAR.match(s)) for s in satirlar]
    kararlar = [(s, mm) for s, mm in eslesen if mm]
    if not kararlar:
        sakla("karar satırı çözülemedi")
        print(f"karar satırı çözülemedi: {satirlar[0][:120]}", file=sys.stderr)
        return 3
    if len(kararlar) > 1:
        print(f"  {len(kararlar)} karar satırı bulundu — hepsi sırayla işlenecek",
              file=sys.stderr)
        return _coklu_uygula(a, kd, ham, kararlar)

    _, m = kararlar[0]
    fid, karar, kanit = m.group(1).upper(), m.group(2).lower(), m.group(3).strip()
    ns = argparse.Namespace(dosya=a.dosya, fid=fid, kanit=kanit or "kanıt yazılmadı",
                            tur=a.tur, zorla=False, neden=kanit or "gerekçe yazılmadı",
                            notu=kanit or None)
    if karar != "bitti":
        kd.unlink(missing_ok=True)
        return k_engelle(ns) if karar == "engelli" else k_devam(ns)

    # BITTI kapisi: bagimlisi kapanmamis fazi tikleme — sira iddiasi yalan olur.
    # Ama is OLCULDU; kanit not olarak defterde kalir, faz acik kalir, insan karar verir.
    h = Harita(dosya_sec(a.dosya))
    f = h.bul(fid)
    eksik = [d for d in f.bagimli if d not in h.bitmisler()]
    if eksik and f.im != "x":
        sakla(f"{fid} bağımlısı {', '.join(eksik)} kapanmadan tiklenemez")
        h._meta_yaz(f, "not", f"{bugun()} · {a.tur or ''} · ÖLÇÜLDÜ ama tik atılmadı "
                             f"({', '.join(eksik)} açık): {kanit}".strip())
        h.kaydet()
        print(f"{fid}: bağımlı olduğu {', '.join(eksik)} kapanmadı — tik atılmadı, "
              f"kanıt not olarak işlendi.", file=sys.stderr)
        return 4
    kd.unlink(missing_ok=True)
    return k_isaretle(ns)


TALIMAT_BAS = "<!-- tur-promptu:faz-talimati BASLANGIC -->"
TALIMAT_SON = "<!-- tur-promptu:faz-talimati SON -->"


def k_talimat(a):
    """Koşunun talimatını ACIK_SORUNLAR.md'nin TEPESİNE sabitler (SKILL §6.D D1).

    Talimat, inceleyicinin fiilen okuduğu dosyada durmalıdır; atıf verilen ayrı bir
    dosya bağlayıcı sayılmaz — bu ölçülmüş bir arızadır (9 Eyl 2026, PROJEF Tur69-70).
    Blok damgalıdır: her koşuda değiştirilir, üst üste yığılmaz.
    """
    h = Harita(dosya_sec(a.dosya))
    sec = h.sirali(a.n)
    if not sec:
        hata("açık faz yok — talimat yazılmadı", 3)
    acik = pathlib.Path(a.acik)
    metin = acik.read_text(encoding="utf-8") if acik.is_file() else "# Açık Sorunlar\n\n_(henüz yok)_\n"
    metin = re.sub(re.escape(TALIMAT_BAS) + r".*?" + re.escape(TALIMAT_SON) + r"\n*",
                   "", metin, flags=re.S)
    liste = "\n".join(f"  {i}. {f.fid} · {f.baslik}" for i, f in enumerate(sec, 1))
    ad = h.yol.name
    blok = "\n".join([
        TALIMAT_BAS,
        f"## ⚑ BU KOŞUNUN TALİMATI ({bugun()})",
        "",
        f"Bu koşuda **{len(sec)} faz** kapatılacak. Sıra `{ad}` dosyasındadır:",
        "",
        liste,
        "",
        "Kurallar:",
        f"1. Kapsamı `{ad}` dosyasından al; kendi başına yeni iş icat etme.",
        "2. Her turun sonunda fazın `- kabul:` kapısını KENDİN ölç ve `.tur-faz-sonuc`",
        "   dosyasına tek satır karar yaz:",
        "   `F0N bitti · <kanıt>`  ·  `F0N devam · <ne kaldı>`  ·  `F0N engelli · <neden>`",
        f"3. `{ad}` dosyasını ELLE DÜZENLEME — imleri ve kanıt satırlarını betik yazar.",
        "4. Ürettiğin her promptun §1 bölümünde `FAZ_ID: F0N` satırı bulunmalı.",
        "5. Plan dışına çıkman gerekiyorsa DUR-VE-BİLDİR: gerekçeni yaz, kullanıcı kararı bekle.",
        TALIMAT_SON,
        "",
        "",
    ])
    acik.write_text(blok + metin.lstrip(), encoding="utf-8")
    print(f"· talimat sabitlendi: {acik.name} tepesine {len(sec)} faz yazıldı")
    for f in sec:
        print(f"    {f.fid} · {f.baslik}")
    return 0


def k_dogrula(a):
    h = Harita(dosya_sec(a.dosya))
    sorun = []
    damgalar = {"<!-- tur-promptu:yol-haritasi v1 -->", "<!-- tur-promptu:yol-haritasi v2 -->"}
    if not damgalar.intersection(h.satirlar[:10]):
        sorun.append("biçim damgası ilk 10 satırda yok: tur-promptu:yol-haritasi v1 veya v2")
    gorulen = set()
    for f in h.fazlar:
        if f.fid in gorulen:
            sorun.append(f"{f.fid} birden fazla kez tanımlı")
        gorulen.add(f.fid)
        if f.im not in DURUMLAR:
            sorun.append(f"{f.fid} bilinmeyen durum imi: '{f.im}'")
        for anahtar in ("amac", "kabul"):
            if not f.meta.get(anahtar):
                sorun.append(f"{f.fid} '{anahtar}:' satırı eksik")
        if f.im == "x" and not f.meta.get("bitti"):
            sorun.append(f"{f.fid} bitti işaretli ama 'bitti:' kanıt satırı yok")
    # 5.16.0 — arsivdeki faz TANIMSIZ degildir: [x] gibi [-]/[!] imli tasinmis fazlar da
    # gercek tanimdir. Yoksa iptal bir fazi arsive tasimak ona bagli fazi sahipsiz gosterir.
    arsiv = getattr(h, "arsiv_bitmis", set()) | getattr(h, "arsiv_kirik", set())
    for f in h.fazlar:
        for d in f.bagimli:
            if d not in gorulen and d not in arsiv:
                sorun.append(f"{f.fid} tanımsız faza bağımlı: {d}")
            if d == f.fid:
                sorun.append(f"{f.fid} kendine bağımlı")
    for satir_no, fid in getattr(h, "imsiz", []):
        sorun.append(f"satır {satir_no}: {fid} başlığında durum imi yok")
    if not h.fazlar:
        sorun.append("hiç faz yok")
    if sorun:
        print(f"{h.yol}: {len(sorun)} sorun")
        for s in sorun:
            print(f"  ✗ {s}")
        return 1
    print(f"{h.yol}: biçim geçerli · {len(h.fazlar)} faz · {len(h.bitmisler())} bitti")
    return 0


SABLON = """# {proje} — Yol Haritası
{damga}

> Bu dosya sürecin tek gerçek kaynağıdır. Elle de düzenlenir, döngü de tik atar.
> Durum imleri: `[ ]` bekliyor · `[x]` bitti · `[~]` devam · `[!]` engelli · `[-]` iptal
> Tik ATMA kuralı: imi elle değiştirebilirsin ama `yol-haritasi.py isaretle` kanıtı da yazar.

## [ ] F01 · ilk fazın tek cümlelik başlığı
- amac: bu faz bittiğinde sistemde NE değişmiş olacak (tek cümle)
- dosyalar: src/modul.py, tests/test_modul.py
- kabul: ölçülebilir kapı — "pytest -q ≥120 passed, 0 failed" gibi
- bagimli: —
- sure: 25dk

Atomik işler:
1. …
2. …

Kasten bozma: hangi satırı bozunca hangi test kırmızı olmalı.

## [ ] F02 · ikinci faz
- amac: …
- dosyalar: …
- kabul: …
- bagimli: F01
- sure: 25dk
"""


def k_kur(a):
    yol = pathlib.Path(dosya_sec(a.dosya))
    if yol.exists():
        hata(f"zaten var: {yol}  (üzerine yazmam)", 2)
    proje = a.proje or os.environ.get("TUR_PROJE") or yol.parent.resolve().name
    yol.write_text(SABLON.format(proje=proje, damga=BICIM), encoding="utf-8")
    print(f"kuruldu: {yol}")
    print("Fazları doldur, sonra:  yol-haritasi.py dogrula")
    return 0


def main():
    p = argparse.ArgumentParser(prog="yol-haritasi.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dosya", help="yol haritası dosyası (öntanımlı: $TUR_YOL_HARITASI ya da ./YOL_HARITASI.md)")
    alt = p.add_subparsers(dest="komut", required=True)

    s = alt.add_parser("durum", help="özet")
    s.add_argument("--sayi-bitti", action="store_true", dest="sayi_bitti",
                   help="sadece bitmiş faz sayısını yaz (döngü kullanır)")
    s.add_argument("--sayi-kalan", action="store_true", dest="sayi_kalan",
                   help="açık faz sayısını yaz — bağımlılık gözetmez (bütçe hesabı)")
    s.set_defaults(fn=k_durum)

    s = alt.add_parser("sonraki", help="sıradaki uygun fazlar")
    s.add_argument("-n", type=int, default=1)
    s.add_argument("--liste", action="store_true", help="tam blok yerine tek satır")
    s.set_defaults(fn=k_sonraki)

    s = alt.add_parser("goster", help="fazi kimligine gore bas (defterde arama yapma)")
    s.add_argument("faz", nargs="+", help="F313 [F314 ...]")
    s.add_argument("--bagimli", action="store_true", help="bagimli fazlarin durum + basligini da bas")
    s.set_defaults(fn=k_goster)

    s = alt.add_parser("arsivle", help="kapanmis fazlari arsive tasi (canli defteri kucult)")
    s.add_argument("--arsiv", help="hedef dosya (varsayilan: <defter>_ARSIV.md)")
    s.add_argument("--son-bitti", type=int, default=10, help="son N kapanmis faz defterde kalir")
    s.add_argument("--iptalleri-de", action="store_true", help="IPTAL [-] fazlari da tasi")
    s.add_argument("--uygula", action="store_true")
    s.set_defaults(fn=k_arsivle)

    s = alt.add_parser("isaretle", help="fazı bitti yap")
    s.add_argument("fid")
    s.add_argument("--kanit", required=True)
    s.add_argument("--tur", default="")
    s.add_argument("--zorla", action="store_true", help="bağımlılık bitmemişse bile kapat")
    s.set_defaults(fn=k_isaretle)

    s = alt.add_parser("engelle", help="fazı engelli yap")
    s.add_argument("fid")
    s.add_argument("--neden", required=True)
    s.set_defaults(fn=k_engelle)

    s = alt.add_parser("devam", help="fazı devam ediyor yap")
    s.add_argument("fid")
    s.add_argument("--not", dest="notu", default=None)
    s.set_defaults(fn=k_devam)

    s = alt.add_parser("ac", help="engeli kaldır, bekliyor yap")
    s.add_argument("fid")
    s.set_defaults(fn=k_ac)

    s = alt.add_parser("not", help="durumu değiştirmeden not düş")
    s.add_argument("fid")
    s.add_argument("metin")
    s.set_defaults(fn=k_not)

    s = alt.add_parser("uygula", help="inceleyici karar dosyasını işle")
    s.add_argument("karar", nargs="?", default=".tur-faz-sonuc")
    s.add_argument("--tur", default="")
    s.set_defaults(fn=k_uygula)

    s = alt.add_parser("talimat", help="koşu talimatını ACIK_SORUNLAR.md tepesine sabitle")
    s.add_argument("--acik", default="ACIK_SORUNLAR.md")
    s.add_argument("-n", type=int, default=1)
    s.set_defaults(fn=k_talimat)

    s = alt.add_parser("dogrula", help="biçim denetimi")
    s.set_defaults(fn=k_dogrula)

    s = alt.add_parser("kur", help="boş yol haritası oluştur")
    s.add_argument("--proje", default=None)
    s.set_defaults(fn=k_kur)

    a = p.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
