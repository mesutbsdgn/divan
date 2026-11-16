"""Faz kimliği dilbilgisinin tek kaynağı; kabuk ERE'si de buradan okunur."""
import re
import sys

FAZ_KIMLIK_ERE = r"[A-Z]{1,3}(-[A-Z]{1,3})?[0-9]+"
# Python tüketicileri için yalnız gruplamayı yakalamaz yap (grup numaraları korunur).
FAZ_KIMLIK_RE = FAZ_KIMLIK_ERE.replace("(", "(?:")


def parcalar(fid):
    """(önek, sayı metni); F/G sıfır dolgusu aralık açılırken korunur."""
    m = re.fullmatch(FAZ_KIMLIK_RE, fid)
    if not m:
        raise ValueError("geçersiz faz kimliği")
    n = re.search(r"[0-9]+$", fid)
    return fid[:n.start()], n.group()


def aralik_ac(ham):
    """UX-D1..D5 veya UX-D1..UX-D5; farklı önek/ters aralık reddedilir."""
    ilk, ayrac, son = ham.partition("..")
    onek, bas = parcalar(ilk)
    if not ayrac:
        return [ilk]
    # Kısa sağ uç yalnız tireli son bileşeni atabilir: UX-D1..D5.
    if "-" in onek and son.startswith(onek.rsplit("-", 1)[1]):
        son = onek.rsplit("-", 1)[0] + "-" + son
    son_onek, bit = parcalar(son)
    if onek != son_onek or int(bit) < int(bas):
        raise ValueError("aralık aynı önekle ve artan sırada olmalı")
    genislik = len(bas) if bas.startswith("0") else 0
    return [onek + str(i).zfill(genislik) for i in range(int(bas), int(bit) + 1)]


def bagimliliklar(ham, tanimli):
    """Yalnız haritada/arşivde TANIMLI tam kimlikleri ve aralıkları kabul et."""
    bulunan = []
    # Sözcük içinden alt eşleşme alma: HTTP2, SHA256, UTF-8 bağımlılık değildir.
    desen = rf"(?<![\w-]){FAZ_KIMLIK_RE}(?:\.\.{FAZ_KIMLIK_RE})?(?![\w-]|\.\.)"
    for m in re.finditer(desen, ham):
        metin = m.group()
        if ".." in metin:
            if metin.partition("..")[0] not in tanimli:
                continue
            ids = aralik_ac(metin)
            # Eksik bir aralığı atlamak fazı yanlışlıkla bağımsız yapar: reddet.
            if not all(fid in tanimli for fid in ids):
                raise ValueError("aralıkta tanımsız faz var")
        else:
            ids = [metin] if metin in tanimli else []
        bulunan.extend(ids)
    return bulunan


if __name__ == "__main__":
    if sys.argv[1:] == ["--ere"]:
        print(FAZ_KIMLIK_ERE)
    else:
        raise SystemExit(2)
