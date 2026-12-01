#!/usr/bin/env python3
"""Aşama 4 — BİRLEŞTİRME KAPISI.

Ajanın yazdığı yeni faz bloğunu yol haritasına ekler, ama önce ispat ister.
Canlı defter, tüm denetimler geçmeden ASLA değişmez: birleştirme geçici dosyada
yapılır, doğrulanır, ancak sonra atomik olarak yerine konur.

Ölçülen tehlike: gözetimsiz koşan bir ajan defterin ortasındaki bir fazı yeniden
yazabilir. Bu betik onu imkânsız kılar — birleşmiş metinden eklenen blok çıkarıldığında
özgün dosyanın BAYT BAYT aynısı çıkmazsa işlem reddedilir.

Çıkış: 0 temiz · 1 uyarı var (yine de uygulandı) · 3 reddedildi (defter değişmedi)

BAĞLANTI ZORUNLU (5.29.0'dan beri VARSAYILAN; yalnız `TUR_BAGLANTI_ZORUNLU=0` kapatır) — ölçüldü 17 Eyl 2026,
PROJEF: döngü F150–F222 arasında 76 modülü "kütüphane" olarak yazdı, hiçbiri bir
uca/işe/araca bağlanmadı; kabul kapıları yalnız modülün kendi birim testine baktığı için
hepsi "bitti" damgası aldı ve 59'u sonradan silindi. Kapı bu yüzden her yeni fazdan,
projede VAR OLAN ve test olmayan en az bir "(değiştirilir)" dosya ister (yeni kodun
tüketicisi). İki isteğe bağlı sıkılaştırma daha:
  · `TUR_BAGLANTI_KAPISI=<alt dize>` — yeni kod dosyası açan faz, bu komutu (örn. bağsız
    modül nöbetçisi) kabulünde ya da atomik işlerinde koşturmak zorunda.
  · `TUR_ONAYSIZ_YUZEY_DESENI=<regex>` — bu desene uyan YENİ dosya (yeni uç, yeni sayfa)
    insan onayı ister; faz olarak yazılamaz, "Karar önerisi"ne gider.
  · Projede kapı kiti (`tools/tur_kapilari.py`) varsa ve `TUR_BAGLANTI_KAPISI` verilmemişse
    kapı komutu varsayılan olarak `tur_kapilari.py bagsiz` olur.

KARAR GEREKTİREN FAZLAR (5.29.0 · aynı günün ikinci dersi): kapıya takılan ajanın en ucuz
çıkışı kapının ayarını gevşetmek ya da başka işin kodunu "temizlik" diye silmektir. Araştırma
böyle bir işi FAZ olarak yazarsa döngü onu gözetimsiz uygular. Bu yüzden:
  · `(silinir)` etiketli dosya taşıyan faz,
  · kapı dosyasına (kit, `.tur-kapilar.json`, `.githooks/`, bağsız/ezilme nöbetçisi,
    kilitli test envanteri) dokunan faz
bir `- karar:` satırı ister ve o satır insan kararının dayanağını (K12 · YYYY-AA-GG ·
commit) göstermelidir. Yoksa faz değil "Karar önerisi"dir.
"""
import argparse, datetime, hashlib, json, os, pathlib, random, re, subprocess, sys, shutil, unicodedata

# -I altında da yalnız fiziksel beceri kökünden içe aktar.
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from faz_kimlik import FAZ_KIMLIK_RE, parcalar

BASLIK = re.compile(rf"^(#{{2,3}}) \[([ x~!\-])\] ({FAZ_KIMLIK_RE})\s*·\s*(.*)$")
META = re.compile(r"^-\s*([A-Za-zçğıöşüÇĞİÖŞÜ_]+)\s*:\s*(.*)$")
CIT = re.compile(r"^\s*```+\s*[A-Za-z]*\s*$")


def fazlar(metin):
    """(kimlik, baslangic_satiri, bitis_satiri, im, baslik) listesi."""
    satirlar = metin.splitlines()
    basliklar = [(i, m.group(3), m.group(2), m.group(4))
                 for i, s in enumerate(satirlar) if (m := BASLIK.match(s))]
    out = []
    for k, (i, fid, im, bas) in enumerate(basliklar):
        son = basliklar[k + 1][0] if k + 1 < len(basliklar) else len(satirlar)
        for j in range(i + 1, son):
            if satirlar[j].startswith("## ") and not BASLIK.match(satirlar[j]):
                son = j
                break
        out.append((fid, i, son, im, bas))
    return out, satirlar


def sadelestir(baslik):
    """Başlığı karşılaştırılabilir hale getirir: küçük harf, noktalama ve boşluk atılır.

    Türkçe'de 'İ'.lower() 'i̇' (birleşik nokta) üretir; NFKD ile ayrıştırıp birleşen
    imleri atmazsak aynı başlığın iki yazımı farklı görünür.
    """
    s = unicodedata.normalize("NFKD", baslik.casefold())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", s)


def arsiv_kimlikleri(harita):
    """Arşive taşınmış faz kimlikleri ve başlıkları.

    NİÇİN: kanıt betiği sıradaki kimliği canlı + arşiv birleşiminden hesaplar, ama
    plancı o talimatı tutmayabilir. Kapı yalnız canlı deftere bakarsa arşivdeki bir
    kimliğin ikinci kez kullanılması fark edilmez ve fazın geçmişi ikiye bölünür —
    tam olarak yol haritası biçiminin birinci kuralının yasakladığı şey.
    """
    kimlik, baslik = set(), {}
    adaylar = [harita.with_name(harita.stem + "_ARSIV" + harita.suffix),
               harita.parent / "YOL_HARITASI_ARSIV.md",
               harita.parent / "ARCHIVE_LOG.md"]
    for a in adaylar:
        if not a.is_file() or a == harita:
            continue
        try:
            ham = a.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for satir in ham.splitlines():
            if m := BASLIK.match(satir):
                kimlik.add(m.group(3).upper())
                baslik[sadelestir(m.group(4))] = m.group(3).upper()
    return kimlik, baslik


def cit_soy(metin):
    """Plancının çıktısını sardığı kod çitlerini ve önsözü atar.

    Ölçüldü 12 Eyl 2026: çitli blok birleştirildiğinde bütünlük denetimi doğru
    reddediyordu ama sebebi 'F67 bloğu değişmiş' diye gösteriyordu — yanlış teşhis,
    insanı olmayan bir hatanın peşine düşürür. Çit zararsız bir biçim kazasıdır;
    reddetmek yerine temizlenir, temizlenemiyorsa asıl sebep adıyla söylenir.
    """
    satirlar = metin.splitlines()
    while satirlar and not satirlar[0].strip():
        satirlar.pop(0)
    while satirlar and not satirlar[-1].strip():
        satirlar.pop()
    if satirlar and CIT.match(satirlar[0]):
        satirlar.pop(0)
        if satirlar and CIT.match(satirlar[-1]):
            satirlar.pop()
    # ilk '## ' başlığından öncesini at (plancının sohbet önsözü)
    for i, s in enumerate(satirlar):
        if re.match(r"^#{2,3} ", s):
            return "\n".join(satirlar[i:]).strip("\n"), i > 0
    return "\n".join(satirlar).strip("\n"), False


# 18 Eyl 2026 düzeltmesi — ölçüldü: eski desen `[^\s,()`]+` yol içinde parantezi dışlıyordu.
# Next.js yol grubu `frontend/app/(auth)/giris/page.tsx` → yol `/giris/page.tsx`'e kırpılıyor,
# "projede yok" diye REDDEDİLİYORDU. `(dashboard)` de aynı: araştırma notunun GEÇERLİ tüketici
# dediği `frontend/app/(dashboard)/<sayfa>/page.tsx` türü kapıdan geçemiyordu. PROJEF
# araştırmasında 24 fazlık liste bu yüzden bütünüyle reddedildi (F262 · F267 · F268).
# Yol grubu yalnız ardından `/` gelirse yolun parçası sayılır; sondaki `(değiştirilir)` notu
# boşlukla ayrılır ve `/` ile devam etmez. Ters tırnaklı yol da artık tanınır.
DOSYA = re.compile(r"((?:[^\s,()`]|\([^()\s/]+\)(?=/))+)`?\s*\(([^)]*)\)")
KAPI_DOSYASI = re.compile(r"(^|/)(\.tur-kapilar\.json|tur_kapilari\.py|\.githooks/|[\w-]*bagsiz[\w-]*\.py|"
                          r"[\w-]*ezilme[\w-]*\.py|KILITLI_TESTLER\.md)", re.IGNORECASE)
KARAR_DAYANAGI = re.compile(r"(\b[Kk]\d{1,4}\b|\b\d{4}-\d{2}-\d{2}\b|\b(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b)")

# ── KAYNAK NİTELİĞİ (5.31.0) ────────────────────────────────────────────────
# Ölçüldü 17 Eyl 2026: kapı yalnız "kaynak satırı var mı" diye bakıyordu; tek bir öğretici
# bağlantısı yeterliydi. Araştırma bu yüzden ikinci elden, tarihsiz ve sürümsüz iddialar
# üretebiliyordu. Artık her faz bir KATMAN (K1 birincil · K2 nitelikli ikincil) ve yayın
# tarihi taşır; tek dayanağı zayıf (K3) olan faz reddedilir.
BAGLANTI = re.compile(r"(https?://\S+|\bdoi:\s*\S+|\b10\.\d{4,9}/\S+|\bISBN[-\s:]*[\d\-Xx]{10,17})", re.I)
KATMAN = re.compile(r"\bK([123])\b")
YAYIN_TARIHI = re.compile(r"\b(19|20)\d{2}(-\d{2})?(-\d{2})?\b")
#: Birincil alan adları — standart gövdeleri, resmi belge, hakemli yayın, danışma kayıtları.
BIRINCIL_ALAN = ("rfc-editor.org", "ietf.org", "w3.org", "whatwg.org", "iso.org", "nist.gov",
                 "iana.org", "unicode.org", "owasp.org", "cwe.mitre.org", "cve.org",
                 "nvd.nist.gov", "osv.dev", "cisa.gov", "arxiv.org", "doi.org", "acm.org",
                 "ieee.org", "springer.com", "sciencedirect.com", "pubmed.ncbi.nlm.nih.gov",
                 "python.org", "postgresql.org", "sqlite.org", "kernel.org", "gnu.org",
                 "developer.mozilla.org", "docs.python.org", "peps.python.org", "github.com",
                 "gitlab.com", "readthedocs.io", "kubernetes.io", "docker.com", "openjdk.org",
                 "duckdb.org", "nodejs.org", "typescriptlang.org", "rust-lang.org", ".gov", ".edu")
#: Zayıf alan adları — öğretici çiftlikleri, SEO listeleri, tek soru-cevap.
ZAYIF_ALAN = ("w3schools.com", "geeksforgeeks.org", "tutorialspoint.com", "javatpoint.com",
              "guru99.com", "simplilearn.com", "educba.com", "programiz.com", "quora.com",
              "answers.microsoft.com", "hackr.io", "codegrepper.com", "sitepoint.com",
              "medium.com", "dev.to", "hashnode.dev", "blogspot.com", "wordpress.com",
              "stackoverflow.com", "reddit.com", "linkedin.com/pulse")


def kaynak_katmani(metin: str) -> str:
    """Kaynak satırının katmanı: 'K1' · 'K2' · 'K3' · '' (bağlantı yok).

    Ajan yazdığı katmanı beyan eder; alan adı ONU EZER: birincil alan K1, zayıf alan K3.
    Bilinmeyen alan adı, yayın tarihi varsa K2 sayılır (satıcı blogu ya da kitap olabilir).
    """
    if not BAGLANTI.search(metin or ""):
        return ""
    kucuk = (metin or "").lower()
    if any(a in kucuk for a in ZAYIF_ALAN):
        zayif = True
    else:
        zayif = False
    if any(a in kucuk for a in BIRINCIL_ALAN) and not zayif:
        return "K1"
    if re.search(r"\bdoi:|\b10\.\d{4,9}/|\bISBN", metin or "", re.I):
        return "K1"
    beyan = KATMAN.search(metin or "")
    if zayif:
        return "K3"
    if beyan and beyan.group(1) == "1":
        return "K2"          # beyan K1 ama alan adı bilinmiyor → en çok K2 sayılır
    if beyan and beyan.group(1) == "3":
        return "K3"
    return "K2" if YAYIN_TARIHI.search(metin or "") else "K3"


def kaynak_denetimi(fid: str, meta: dict) -> tuple[list, list]:
    """(sorunlar, uyarılar) — bağlantı · katman · yayın tarihi."""
    sorun, uyari = [], []
    kaynak = meta.get("kaynak", "")
    if not BAGLANTI.search(kaynak):
        sorun.append(f"{fid} kaynak satırı bağlantı taşımıyor (URL · DOI · ISBN): {kaynak[:70]}")
        return sorun, uyari
    katman = kaynak_katmani(kaynak)
    if katman == "K3":
        sorun.append(f"{fid} tek dayanağı ZAYIF kaynak (tarihsiz blog · öğretici çiftliği · "
                     f"soru-cevap · SEO listesi): {kaynak[:70]} — K1/K2 kaynak bul ya da "
                     "'Karar önerisi'ne taşı")
    if not YAYIN_TARIHI.search(kaynak):
        uyari.append(f"{fid} kaynak satırında yayın tarihi yok — bayat iddia riski: {kaynak[:60]}")
    return sorun, uyari
def _bag_temizle(u: str) -> str:
    """Cümle sonu noktalamasını at, ama '...' kısaltmasını koru: model bağı kısaltmışsa
    (hdiac.dtic.mil/...) kırpmak onu canlı ana sayfaya çevirir ve kapı kandırılır."""
    if u.endswith("...") or u.endswith("\u2026"):
        return u
    return u.rstrip(".,;)")


KOD_UZANTI = {".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".go", ".sh", ".swift", ".kt"}


def alinti_yardimi(yfaz, ysat, uyari, sorun, kaynak_ornek):
    """Denetle alinti metaverisini kaynak_oku.py ile; ağsız modda tek uyarıyla atla."""
    if not yfaz:
        return
    if os.environ.get("TUR_ARASTIRMA_AGSIZ") or kaynak_ornek == 0:
        uyari.append("alıntı denetimi ağsız kipte atlandı")
        return
    jobs, faz_alintilari = [], {}
    for fid, bas, son, _, _ in yfaz:
        meta = {}
        for line in ysat[bas + 1:son]:
            if m := META.match(line):
                meta[m.group(1).lower()] = m.group(2).strip()
        raw = meta.get("alinti", "")
        if not raw:
            message = f"{fid} alıntı satırı yok"
            (sorun if os.environ.get("TUR_ALINTI_ZORUNLU") == "1" else uyari).append(message)
            continue
        quotes = [x.strip().strip('"“”\'‘’') for x in raw.split("|") if x.strip()]
        for quote_text in quotes:
            count = len(quote_text.split())
            if not 8 <= count <= 40:
                sorun.append(f"{fid} alıntı 8–40 kelime olmalı: {quote_text[:60]}")
        source = next((line for line in ysat[bas + 1:son]
                       if re.match(r"^\s*[-*]?\s*kaynak\s*:", line, re.I)), "")
        urls = re.findall(r"https?://\S+", source)
        if not urls:
            sorun.append(f"{fid} alıntı denetimi için kaynak satırında URL yok")
            continue
        faz_alintilari[fid] = quotes
        jobs.append({"faz": fid, "url": _bag_temizle(urls[0]), "alintilar": quotes})
    if not jobs:
        return
    reader = pathlib.Path(__file__).with_name("kaynak_oku.py")
    py = os.environ.get("TUR_SCRAPLING_PY", str(pathlib.Path.home() / ".venvs/scrapling/bin/python"))
    try:
        checked = subprocess.run([py, str(reader), "--alinti-denetle"], input=json.dumps(jobs, ensure_ascii=False),
                                 capture_output=True, text=True, timeout=180)
        if checked.returncode != 0:
            raise RuntimeError("kaynak_oku.py başarısız")
        results = json.loads(checked.stdout)
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError, RuntimeError):
        uyari.append("alıntı denetimi tamamlanamadı (okuyucu çöktü veya 180 sn zaman aşımı)")
        return
    by_faz = {r.get("faz"): r for r in results}
    for fid, _, _, _, _ in yfaz:
        if fid not in faz_alintilari:
            continue
        result = by_faz.get(fid)
        if not result or result.get("durum") == "dogrulanamadi" or result.get("metin_uzunlugu", 0) < 200:
            note = result.get("not") if result else "okuyucu sonuç vermedi"
            uyari.append(f"{fid} alıntısı doğrulanamadı ({note or 'metin yetersiz'})")
            continue
        for quote_text, (kind, percent) in zip(faz_alintilari[fid], result.get("eslesmeler", [])):
            if kind == "yok":
                sorun.append(f"{fid} alıntısı kaynakta bulunamadı: {quote_text[:60]}")
            elif kind == "yakin":
                uyari.append(f"{fid} alıntısı yakın eşleşme %{percent}")


def test_dosyasi(yol):
    parca = pathlib.PurePosixPath(yol).parts
    ad = parca[-1] if parca else ""
    return ("tests" in parca or "__tests__" in parca or ad.startswith("test_")
            or ".test." in ad or ".spec." in ad or ad.endswith("_test.go"))


def baglanti_denetimi(fid, meta, blok, kok):
    """(sorunlar, uyarılar) — bağsız faz, onaysız yüzey ve bağlantı kapısı."""
    sorun, uyari = [], []
    girdiler = [(y.strip("`"), e.casefold()) for y, e in DOSYA.findall(meta.get("dosyalar", ""))]
    if not girdiler:
        return [f"{fid} bağsız faz: 'dosyalar:' satırı yol (etiket) biçiminde değil"], uyari
    degisen = [y for y, e in girdiler if ("değiştir" in e or "degistir" in e) and not test_dosyasi(y)]
    yeni_kod = [y for y, e in girdiler if "yeni" in e and not test_dosyasi(y)
                and pathlib.PurePosixPath(y).suffix in KOD_UZANTI]
    karar = meta.get("karar", "")
    silinen = [y for y, e in girdiler if "silin" in e or e.strip() == "sil"]
    kapi_dos = [y for y, _ in girdiler if KAPI_DOSYASI.search(y)]
    if (silinen or kapi_dos) and not KARAR_DAYANAGI.search(karar):
        neden = (f"dosya siliyor ({silinen[0]})" if silinen else f"kapı dosyasına dokunuyor ({kapi_dos[0]})")
        sorun.append(f"{fid} {neden} ama '- karar:' satırı insan kararının dayanağını "
                     "(K12 · YYYY-AA-GG · commit) göstermiyor — faz değil, 'Karar önerisi'")
        return sorun, uyari
    if silinen and not degisen and not [y for y, e in girdiler if "yeni" in e]:
        return sorun, uyari          # yalnız karara dayalı silme: tüketici aranmaz
    if kok is None:
        uyari.append(f"{fid} proje kökü bilinmiyor — '(değiştirilir)' dosyalarının varlığı yoklanmadı")
        var = degisen
    else:
        var = [y for y in degisen if (kok / y).is_file()]
        for y in degisen:
            if y not in var:
                sorun.append(f"{fid} '(değiştirilir)' dediği dosya projede yok: {y}")
    if not var:
        sorun.append(f"{fid} bağsız faz: var olan, test olmayan bir '(değiştirilir)' dosya yok — "
                     "yeni kod aynı fazda onu çağıran bir uca/işe/araca bağlanmalı")
    desen = os.environ.get("TUR_ONAYSIZ_YUZEY_DESENI", "").strip()
    if desen:
        for y, e in girdiler:
            if "yeni" in e and re.search(desen, y):
                sorun.append(f"{fid} onaysız yeni ürün yüzeyi açıyor ({y}) — faz değil, 'Karar önerisi'")
    kapi = os.environ.get("TUR_BAGLANTI_KAPISI", "").strip()
    if not kapi and kok is not None and (kok / "tools" / "tur_kapilari.py").is_file():
        kapi = "tur_kapilari.py bagsiz"
    if kapi and yeni_kod and kapi not in blok:
        sorun.append(f"{fid} yeni kod dosyası açıyor ({yeni_kod[0]}) ama bağlantı kapısını "
                     f"('{kapi}') koşturmuyor")
    return sorun, uyari


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--harita", required=True)
    p.add_argument("--yeni", required=True)
    p.add_argument("--yedek", required=True)
    p.add_argument("--sonraki", required=True, help="beklenen ilk yeni kimlik, örn F48 veya G19")
    p.add_argument("--hedef", type=int, default=0, help="istenen faz sayısı (aşılırsa uyarı)")
    p.add_argument("--rapor", default="")
    p.add_argument("--kok", default=os.environ.get("TUR_KOK", ""),
                   help="proje kökü — '(değiştirilir)' dosyalarının varlığı buradan yoklanır")
    p.add_argument("--kaynak-ornek", type=int, default=4,
                   help="kaç kaynak URL'si ağdan yoklanacak (0 = hiç)")
    a = p.parse_args()

    harita = pathlib.Path(a.harita)
    yenidos = pathlib.Path(a.yeni)
    # Eksik dosyada Python yigin izi basmak, gozetimsiz kosuda hatanin sebebini
    # loglarin icinde kaybeder. Kapi her zaman tek satirlik bir sebep soyler.
    for d, ad in ((harita, "yol haritası"), (yenidos, "yeni faz bloğu")):
        if not d.is_file():
            print(f"REDDEDİLDİ — {ad} dosyası yok: {d}")
            return 3
    ozgun = harita.read_text(encoding="utf-8")
    ham = yenidos.read_text(encoding="utf-8")
    shutil.copy2(harita, a.yedek)

    sorun, uyari = [], []
    yeni, onsoz_vardi = cit_soy(ham)
    if onsoz_vardi:
        uyari.append("plancı blokun başına metin koymuştu — ilk faz başlığından öncesi atıldı")
    if ham.strip() != yeni:
        uyari.append("plancı çıktısı kod çiti/önsöz taşıyordu, temizlendi")

    # --- 1. yeni blok kendi içinde tutarlı mı --------------------------------
    yfaz, ysat = fazlar(yeni)
    if not yfaz:
        sorun.append("yeni blokta hiç faz yok (başlık biçimi '## [ ] F48 veya G19 · konu' olmalı)")
    if not re.fullmatch(FAZ_KIMLIK_RE, a.sonraki.upper()):
        print(f"REDDEDİLDİ — sonraki kimlik faz dilbilgisine uymalı: {a.sonraki}")
        return 3
    beklenen_aile, beklenen_sayi = parcalar(a.sonraki.upper())
    beklenen = int(beklenen_sayi)
    efaz, esat = fazlar(ozgun)
    # UX-UI, UX-AI, F ve G fazları aynı yaşayan haritada bulunabilir. Aile karışımı
    # tek başına güvensizlik değildir: yeni kimlik, seçilen ailenin canlı + arşiv
    # geçmişindeki en büyük numaranın ardılı olmalı; çakışma ve başlık tekrarları da
    # aşağıda bütün aileler için ayrıca reddedilir.
    ars_kimlik, ars_baslik = arsiv_kimlikleri(harita)
    aile_numaralari = [int(parcalar(fid)[1]) for fid in
                       [f[0] for f in efaz] + list(ars_kimlik)
                       if parcalar(fid)[0] == beklenen_aile]
    beklenen_sonraki = max(aile_numaralari, default=0) + 1
    if beklenen != beklenen_sonraki:
        sorun.append(f"kimlik sırası bozuk: {a.sonraki} bekleniyordu {beklenen_aile}{beklenen_sonraki:02d} "
                     "(canlı + arşivdeki bu ailenin en büyük kimliğinden sonra)")
    seviye = "###" if any(BASLIK.match(s) and BASLIK.match(s).group(1) == "###" for s in esat) else "##"
    yeni = re.sub(r"^#{2,3}(?= \[)", seviye, yeni, flags=re.M)
    yfaz, ysat = fazlar(yeni)
    for sira, (fid, bas, son, im, fbas) in enumerate(yfaz):
        aile, sayi = parcalar(fid)
        n = int(sayi)
        if aile != beklenen_aile:
            sorun.append(f"faz ailesi uyuşmuyor: {fid}, beklenen {beklenen_aile}")
        if n != beklenen + sira:
            sorun.append(f"kimlik sırası bozuk: {fid} bekleniyordu {beklenen_aile}{beklenen + sira:02d}")
        if im != " ":
            sorun.append(f"{fid} yeni faz ama durum imi '[{im}]' — yeni faz '[ ]' olmalı")
        meta = {}
        for j in range(bas + 1, son):
            if m := META.match(ysat[j]):
                meta[m.group(1).lower()] = m.group(2).strip()
        for anahtar in ("amac", "kabul", "kaynak"):
            if not meta.get(anahtar):
                sorun.append(f"{fid} '{anahtar}:' satırı eksik")
        kabul = meta.get("kabul", "")
        if kabul and not re.search(r"[<>=≥≤]|\d", kabul):
            uyari.append(f"{fid} kabul kapısında sayısal eşik görünmüyor: {kabul[:70]}")
        kaynak = meta.get("kaynak", "")
        if kaynak and "http" not in kaynak and "·" not in kaynak:
            uyari.append(f"{fid} kaynak satırı referans taşımıyor: {kaynak[:70]}")
        if os.environ.get("TUR_KAYNAK_NITELIGI", "1") != "0":
            s, u = kaynak_denetimi(fid, meta)
            sorun += s
            uyari += u
        if kabul.strip().startswith("python3 ") or " python3 " in kabul:
            uyari.append(f"{fid} çıplak python3 kullanıyor — projenin sanal ortamı gerekebilir")
        if os.environ.get("TUR_BAGLANTI_ZORUNLU", "1") != "0":
            kok = pathlib.Path(a.kok) if a.kok and pathlib.Path(a.kok).is_dir() else None
            s, u = baglanti_denetimi(fid, meta, "\n".join(ysat[bas:son]), kok)
            sorun += s
            uyari += u

    alinti_yardimi(yfaz, ysat, uyari, sorun, a.kaynak_ornek)

    # --- 1b. kaynak URL'leri gercekten aciliyor mu -------------------------
    # "Kaynaksiz aday yasak" kurali, kaynagin VARLIGINA bakmakla gercek olmaz: bir dil
    # modeli inandirici ama var olmayan bir bagi yazabilir. Ornekleme ile yoklanir —
    # amac her bagi dogrulamak degil, uydurma aliskanligini yakalamaktir. Ag yoksa
    # denetim sessizce atlanir; kosu asla ag yuzunden durmaz.
    if a.kaynak_ornek > 0 and not os.environ.get("TUR_ARASTIRMA_AGSIZ"):
        faz_baglari = {fid: sorted({_bag_temizle(u) for j in range(bas, son)
                                    for u in re.findall(r"https?://\S+", ysat[j])})
                       for fid, bas, son, _, _ in yfaz}
        bag_faz = {u: fid for fid, urls in faz_baglari.items() for u in urls}
        baglar = sorted(bag_faz)
        if baglar:
            scrap_py = os.environ.get("TUR_SCRAPLING_PY", str(pathlib.Path.home() / ".venvs/scrapling/bin/python"))
            validator = pathlib.Path(__file__).with_name("kaynak-dogrula.py")
            results = None
            if os.path.isfile(scrap_py) and os.access(scrap_py, os.X_OK) and validator.is_file():
                try:
                    checked = subprocess.run([scrap_py, str(validator), "--azami", "40"],
                                             input="\n".join(baglar[:40]) + "\n",
                                             capture_output=True, text=True, timeout=120)
                    if checked.returncode == 0:
                        results = [json.loads(line) for line in checked.stdout.splitlines() if line.strip()]
                        if len(results) != min(40, len(baglar)):
                            results = None
                    if results is None:
                        uyari.append("Scrapling kaynak doğrulaması tamamlanamadı; curl geri dönüşü kullanıldı")
                except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
                    uyari.append("Scrapling kaynak doğrulaması zaman aşımına uğradı veya çöktü; curl geri dönüşü kullanıldı")
            if results is not None:
                by_url = {r.get("url"): r for r in results}
                yoklanabilir = [r for r in results if r.get("durum") in ("canli", "olu", "yumusak404")]
                olu = [r for r in results if r.get("durum") in ("olu", "yumusak404")]
                uyari.append(f"kaynak doğrulaması: {len(results)}/{len(baglar)} bağ, {len(olu)} ölü/yumuşak 404")
                for item in olu:
                    u = item.get("url", "")
                    uyari.append(f"{bag_faz.get(u, 'faz')} kaynağı ölü bağ: {u}")
                # Yoklanabilen bağlarının hiçbiri canlı olmayan faz, uydurma kaynağa dayanıyor
                # demektir: tek başına reddedilir (oran kuralı onu yakalamayabilir).
                canli_faz = {bag_faz.get(r.get("url")) for r in results if r.get("durum") == "canli"}
                for fid in sorted({bag_faz.get(r.get("url")) for r in olu} - canli_faz - {None}):
                    sorun.append(f"{fid} hiçbir canlı kaynağa dayanmıyor (bağları ölü ya da yumuşak 404) "
                                 "— gerçek kaynak bul ya da fazı çıkar")
                for item in results:
                    if item.get("durum") == "dogrulanamadi":
                        uyari.append(f"{bag_faz.get(item.get('url'), 'faz')} kaynağı doğrulanamadı: {item.get('url', '')}")
                if olu and yoklanabilir and len(olu) * 2 >= len(yoklanabilir):
                    sorun.append("kaynakların yarısı ya da fazlası ölü bağ — araştırma güvenilmez")
                bugun = datetime.date.today()
                for fid, bas, son, _, _ in yfaz:
                    kaynak_satiri = next((ysat[j] for j in range(bas, son)
                                          if re.match(r"^\s*[-*]?\s*kaynak\s*:", ysat[j], re.I)), "")
                    for url in re.findall(r"https?://\S+", kaynak_satiri):
                        item = by_url.get(_bag_temizle(url))
                        if not item or not item.get("tarih"):
                            continue
                        page_date = datetime.date.fromisoformat(item["tarih"])
                        explicit_date = re.search(r"\b20\d{2}-\d{2}-\d{2}\b", kaynak_satiri)
                        if page_date <= bugun - datetime.timedelta(days=365 * 3):
                            uyari.append(f"{fid} kaynağı {item['tarih']} tarihli — bayat olabilir")
                        elif not explicit_date:
                            uyari.append(f"{fid} kaynak satırına yayın tarihi eklenebilir: {item['tarih']}")
                        break
            else:
                secim = random.sample(baglar, min(a.kaynak_ornek, len(baglar)))
                olu, bakilan = [], 0
                for u in secim:
                    r = subprocess.run(["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}",
                                        "--max-time", "8", "-L", u],
                                       capture_output=True, text=True)
                    if r.returncode in (6, 7, 28) or not r.stdout.strip():
                        break
                    bakilan += 1
                    if r.stdout.strip() in ("404", "410"):
                        olu.append(u)
                if bakilan:
                    uyari.append(f"kaynak örneklemesi: {bakilan}/{len(baglar)} bağ yoklandı, "
                                 f"{len(olu)} ölü" + (f" → {olu[0][:70]}" if olu else ""))
                    if olu and len(olu) * 2 >= bakilan:
                        sorun.append("kaynakların yarısı ya da fazlası ölü bağ — araştırma güvenilmez")

    if a.hedef and len(yfaz) > a.hedef:
        uyari.append(f"plancı hedefi aştı: {len(yfaz)} faz yazdı, {a.hedef} istenmişti")

    # --- 2. çakışma: kimlik VE başlık, canlı VE arşiv ------------------------
    eski_kimlik = {f[0] for f in efaz}
    eski_baslik = {sadelestir(f[4]): f[0] for f in efaz}
    for fid, _, _, _, fbas in yfaz:
        if fid in eski_kimlik:
            sorun.append(f"{fid} defterde zaten tanımlı")
        if fid in ars_kimlik:
            sorun.append(f"{fid} arşivde zaten kullanılmış — kimlik geri dönüştürülemez")
        anahtar = sadelestir(fbas)
        # Basligin ayni olmasi, arastirmanin kapanmis isi yeniden onermesi demektir.
        # Olculdu 12 Eyl 2026: kapanmis F47'nin basligi birebir kopyalanip yeni kimlikle
        # sunuldu ve kapi kabul etti; dongu ayni isi ikinci kez kodlayacakti.
        if anahtar and anahtar in eski_baslik:
            sorun.append(f"{fid} başlığı {eski_baslik[anahtar]} ile birebir aynı — tekrar iş")
        elif anahtar and anahtar in ars_baslik:
            sorun.append(f"{fid} başlığı arşivdeki {ars_baslik[anahtar]} ile birebir aynı")

    if sorun:
        print(f"REDDEDİLDİ — {len(sorun)} sorun, defter değişmedi:")
        for s in sorun:
            print(f"  ✗ {s}")
        return 3

    # --- 3. birleştir (geçici) ------------------------------------------------
    satirlar = ozgun.splitlines()
    son_faz = max((i for i, s in enumerate(satirlar) if BASLIK.match(s)), default=-1)
    nokta = len(satirlar)
    if son_faz >= 0:
        for j in range(son_faz + 1, len(satirlar)):
            if satirlar[j].startswith("## ") and not BASLIK.match(satirlar[j]):
                nokta = j
                break
    # yeni blok TEK dize degil, SATIR LISTESI olarak eklenir: indeksle geri cikarma
    # ancak boyle tutar (olculdu — tek dize eklenince satir sayisi uyusmuyordu).
    eklenecek = [""] + yeni.splitlines() + [""]
    birlesik = "\n".join(satirlar[:nokta] + eklenecek + satirlar[nokta:])
    if ozgun.endswith("\n"):
        birlesik = birlesik.rstrip("\n") + "\n"

    # --- 4. BÜTÜNLÜK: iki bağımsız kanıt -------------------------------------
    # (a) eklenen satırlar indeksle geri çıkarılınca özgün metin dönmeli
    bsat = birlesik.splitlines()
    geri = "\n".join(bsat[:nokta] + bsat[nokta + len(eklenecek):])
    if geri.rstrip("\n") != ozgun.rstrip("\n"):
        print("REDDEDİLDİ — birleştirme özgün metni bozuyor (bayt karşılaştırması tutmadı).")
        print(f"  özgün md5 {hashlib.md5(ozgun.encode()).hexdigest()[:10]} · "
              f"geri md5 {hashlib.md5(geri.encode()).hexdigest()[:10]}")
        return 3

    # (b) eski her fazın bloğu birleşmiş metinde HARFİ HARFİNE aynı kalmalı.
    # Bu, (a)'nın tekrarı değildir: (a) betiğin kendi hatasını yakalar, (b) defterin
    # ortasındaki bir fazın yeniden yazılmadığını kanıtlar — gözetimsiz koşuda asıl
    # korkulan budur.
    bfaz, _ = fazlar(birlesik)
    bblok = {fid: "\n".join(bsat[bas:son]) for fid, bas, son, _, _ in bfaz}
    for fid, bas, son, _, _ in efaz:
        onceki = "\n".join(esat[bas:son])
        # Son fazin blok SINIRI ekleme yuzunden onceye kayar (eskiden kuyruk bolumune
        # kadar uzaniyordu, simdi yeni bolum basligina kadar). Kayan sey bosluk, icerik
        # degil; bu yuzden karsilastirma kuyruk boslugu kirpilarak yapilir.
        if (bblok.get(fid) or "").rstrip() != onceki.rstrip():
            print(f"REDDEDİLDİ — {fid} bloğu değişmiş; mevcut fazlara dokunulamaz.")
            return 3

    gecici = harita.with_suffix(harita.suffix + ".arastirma-aday")
    gecici.write_text(birlesik, encoding="utf-8")

    # --- 5. resmî biçim denetimi ---------------------------------------------
    dogrula = pathlib.Path(__file__).with_name("yol-haritasi.py")
    r = subprocess.run([sys.executable, str(dogrula), "--dosya", str(gecici), "dogrula"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("REDDEDİLDİ — biçim denetimi kırmızı, defter değişmedi:")
        print(r.stdout.strip() or r.stderr.strip())
        print(f"  aday dosya incelemek için duruyor: {gecici}")
        return 3

    # --- 6. atomik yerine koyma ----------------------------------------------
    gecici.replace(harita)

    eski_n, yeni_n = len(efaz), len(yfaz)
    ozet = [
        f"birleştirildi: {harita}",
        f"  faz sayısı {eski_n} → {eski_n + yeni_n}  (+{yeni_n})",
        f"  yeni kimlikler {yfaz[0][0]}–{yfaz[-1][0]}",
        f"  ekleme satırı {nokta + 1}  ·  yedek {a.yedek}",
        f"  {r.stdout.strip()}",
    ]
    for u in uyari:
        ozet.append(f"  ⚠ {u}")
    print("\n".join(ozet))
    if a.rapor:
        pathlib.Path(a.rapor).write_text("\n".join(ozet) + "\n", encoding="utf-8")
    return 1 if uyari else 0


if __name__ == "__main__":
    sys.exit(main())
