"""İçerik sınıfı: askeri/mevzuat içerik tespiti ve sağlayıcı kısıtı (Divan güvenlik kuralı).

KURAL: Askeri talimname/yönetmelik/doktrin ve benzeri içerik (özet, soru üretimi, denetim, çeviri, kod
içindeki veri dahil) YALNIZ Claude, GPT ya da Gemini ile işlenir. DeepSeek, Qwen, GLM, Kimi, MiniMax ve
benzeri modellere, açık model seçimi ya da yedek zinciri dahil, gönderilmez.
İçerik filtresine takılan metni başka bir etiketle (ör. kurmaca) sağlayıcı denetimini atlatmak için
yeniden sınıflandırmak YASAKTIR.

Sınıf nasıl belirlenir (HERHANGİ biri askeri derse askeridir; "normal" hiçbir askeri sinyali geçersiz kılmaz):
  1. DAGIT_ICERIK=askeri ortam değişkeni (açık beyan);
  2. çalışma dizininde ya da üst dizinlerinde `.divan-icerik` dosyası (ilk satır: askeri);
  3. istem metnindeki terimler: 1 güçlü terim ya da 3 zayıf terim → askeri.
Sınıflandırıcı çalışamazsa çağıran DURUR (fail-closed); sessizce "normal" varsayılmaz.
"""
import os, re, pathlib, unicodedata

# Güçlü terimler: tek başına askeri sayılır.
GUCLU = [
    r"talimname\w*", r"harek[aâ]t\s+(?:emri|plan\w*|sahas\w*)", r"muharebe\w*", r"\btsk\b", r"genelkurmay\w*",
    r"kara\s+kuvvetleri", r"hava\s+kuvvetleri", r"deniz\s+kuvvetleri", r"jandarma\s+genel", r"\bmsb\b",
    r"milli\s+savunma", r"harp\s+(?:okul|akademi|tarih|plan)\w*", r"komutan\w*\s+(?:emri|karar)\w*",
    r"askeri\s+(?:mevzuat|yönetmelik|talimat|doktrin|birlik|harekat|harekât)\w*", r"\bdoktrin\w*",
    r"mühimmat\w*", r"silah\s+sistem\w*", r"karargah\w*|karargâh\w*", r"tabur\s+komutan\w*|tugay\s+komutan\w*|alay\s+komutan\w*",
    r"ordu\s+komutan\w*", r"askerî|askeri", r"\bnato\b", r"field\s+manual", r"military\s+(?:doctrine|regulation|operation)\w*",
    r"order\s+of\s+battle", r"rules\s+of\s+engagement", r"\bordnance\b", r"\bsıkıyönetim\b", r"seferberlik\w*",
]
# Zayıf terimler: tek başına yetmez, üç tanesi birlikte askeri sayılır.
ZAYIF = [
    r"\bbirlik\w*", r"\btabur\w*", r"\bbölük\w*", r"\bkıta\w*", r"\bastsubay\w*", r"\bsubay\w*", r"\bgeneral\w*",
    r"\bkomutan\w*", r"\bgörev\s+emri\b", r"\bsilah\w*", r"\bsavunma\b", r"\bgüvenlik\s+kuvvet\w*", r"\bharp\b",
    r"\bnöbet\w*", r"\bkışla\w*", r"\bterhis\b", r"\byedek\s+subay\w*", r"\bbattalion\b", r"\bsoldier\w*", r"\bweapon\w*",
]
_G = re.compile("|".join(GUCLU), re.I)
_Z = re.compile("|".join(ZAYIF), re.I)

# İzinli sağlayıcılar (hedef adı ya da model adı).
IZINLI_HEDEF = {"sonnet", "sonnet-oku", "opus", "opus-oku", "haiku", "codex", "codex-oku", "sol", "sol-oku",
                "agy", "agy-oku"}
YASAK_ARKA = {"opencode", "opencode-oku", "openclaw"}
YASAK_MODEL = re.compile(r"deepseek|qwen|glm|kimi|k3\b|minimax|yi-|baichuan|ernie|hunyuan|doubao|1017|dsk", re.I)


def _norm(s):
    return unicodedata.normalize("NFC", s)


def sinifla(metin, dizin=None, ortam=None):
    """(sinif, neden) döndürür: sinif 'askeri' | 'normal'.

    KURAL: HERHANGİ bir askeri sinyal yeter (açık beyan, dizin işareti, istem terimleri). "normal" beyanı/işareti
    askeri bir sinyali ASLA geçersiz kılmaz; yalnız hiç sinyal yokken bilgi olarak anılır (Sol incelemesi B3)."""
    ortam = os.environ if ortam is None else ortam
    nedenler = []
    acik = (ortam.get("DAGIT_ICERIK") or "").strip().lower()
    if acik == "askeri":
        nedenler.append("açık beyan (DAGIT_ICERIK=askeri)")
    if dizin:
        p = pathlib.Path(dizin).expanduser().resolve()
        for d in [p, *p.parents][:12]:
            f = d / ".divan-icerik"
            if f.is_file():
                ilk = f.read_text(encoding="utf-8", errors="replace").strip().split("\n", 1)[0].strip().lower()
                if ilk == "askeri":
                    nedenler.append(f"{f} (askeri)")
                    break
    t = _norm(metin)
    g = sorted({m.group(0).lower() for m in _G.finditer(t)})
    if g:
        nedenler.append("güçlü terim: " + ", ".join(g[:5]))
    else:
        z = sorted({m.group(0).lower() for m in _Z.finditer(t)})
        if len(z) >= 3:
            nedenler.append("zayıf terimler: " + ", ".join(z[:6]))
    if nedenler:
        return "askeri", "; ".join(nedenler)
    return "normal", "askeri sinyal yok" + (" (normal beyanı geçerli)" if acik == "normal" else "")


def hedef_izinli(hedef, model=""):
    """Askeri içerik için (hedef, model) izinli mi? (bool, neden)."""
    if hedef in YASAK_ARKA or hedef in ("kod", "kod-oku", "kod17", "kod17-oku", "ara"):
        return False, f"hedef '{hedef}' askeri içeriğe kapalı"
    if model and YASAK_MODEL.search(model):
        return False, f"model '{model}' askeri içeriğe kapalı"
    if hedef not in IZINLI_HEDEF:
        return False, f"hedef '{hedef}' izinli listede değil"
    return True, ""


def zincir_suz(zincir):
    """'ARKA|MODEL' satırlarından askeri içeriğe kapalı olanları çıkarır. -> (kalan, atlanan)"""
    kalan, atlanan = [], []
    for adim in zincir:
        arka, _, model = adim.partition("|")
        if arka in YASAK_ARKA or (model and YASAK_MODEL.search(model)):
            atlanan.append(adim)
        else:
            kalan.append(adim)
    return kalan, atlanan
