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

# Metin ASCII'ye katlanır (ı→i, ş→s, ğ→g, ü→u, ö→o, ç→c, â→a …) ve küçük harfe çevrilir; desenler katlanmış yazılır.
# Böylece "harekât / harekat / HAREKAT", "Talimname / talimnâme" ve aksansız yazılmış Türkçe aynı eşleşir.
_KATLA = str.maketrans({"ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g", "ü": "u", "Ü": "u", "ö": "o", "Ö": "o",
                        "ç": "c", "Ç": "c", "â": "a", "Â": "a", "î": "i", "Î": "i", "û": "u", "Û": "u", "ê": "e"})

# GÜÇLÜ terimler: TEK BAŞINA askeri sayılır (ayırt edici: sıradan metinde nadir).
GUCLU = [
    # Türkçe — belge türleri ve kurumlar
    r"talimname\w*", r"harekat\s+(?:emri|plan\w*|sahas\w*|alan\w*)", r"muharebe\w*", r"\btsk\b", r"genelkurmay\w*",
    r"turk\s+silahli\s+kuvvet\w*", r"silahli\s+kuvvetler", r"kara\s+kuvvetleri", r"hava\s+kuvvetleri", r"deniz\s+kuvvetleri",
    r"kuvvet\s+komutanlig\w*", r"jandarma\s+genel", r"\bmsb\b", r"milli\s+savunma", r"harp\s+(?:okul|akademi|tarih|plan|hali|hukuku)\w*",
    r"askeri\s+(?:mevzuat|yonetmelik|talimat|doktrin|birlik|harekat|ceza|disiplin|mahkeme|hakim|personel|ogrenci|hizmet)\w*",
    r"ic\s+hizmet\s+(?:kanun|yonetmelik|talimat)\w*", r"disiplin\s+(?:talimat|yonetmelik)\w*", r"\bdoktrin\w*",
    r"komutan\w*\s+(?:emri|karar|talimat)\w*", r"kurmay\s+(?:subay|baskan|heyet)\w*", r"karargah\w*", r"garnizon\w*",
    r"tabur\s+komutan\w*|tugay\s+komutan\w*|alay\s+komutan\w*|ordu\s+komutan\w*|kolordu\w*|\bkorgeneral\w*|\borgeneral\w*|\btumgeneral\w*|\btuggeneral\w*|\boramiral\w*|\bkoramiral\w*|\btumamiral\w*|\btugamiral\w*",
    r"mumimat\w*|muhimmat\w*|cephane\w*", r"silah\s+sistem\w*", r"seferberlik\w*", r"sikiyonetim\w*", r"olaganüstü\s+hal".replace("ü", "u"),
    r"askeri\w*|askeri", r"\bsiha\b|\bsiha'?lar\w*|insansiz\s+(?:hava|kara|deniz)\s+arac\w*", r"balistik\s+fuze\w*|fuze\s+savunma\w*|savas\s+(?:ucag|gemi|tank)\w*",
    r"operasyon\s+emri\w*|harekat\s+emri\w*", r"\bmskm\b|\bsgk\s+askeri", r"yedek\s+subay\s+(?:okul|egitim)\w*", r"sinir\s+tugay\w*|komando\s+(?:tugay|alay|tabur)\w*",
    # İngilizce
    r"military\s+(?:doctrine|regulation|operation|manual|law|justice|code|personnel|order)\w*", r"field\s+manual", r"army\s+regulation\w*",
    r"joint\s+publication", r"order\s+of\s+battle", r"rules\s+of\s+engagement", r"\bordnance\b", r"\bnato\b", r"\bstanag\b", r"\bucmj\b",
    r"uniform\s+code\s+of\s+military", r"court[- ]martial\w*", r"armed\s+forces", r"ministry\s+of\s+defen[cs]e", r"department\s+of\s+defen[cs]e",
    r"special\s+(?:forces|operations)", r"\bc4isr\b", r"\bopord\b|\bfragord\b|\bwarno\b", r"operation\s+order", r"tactics,?\s+techniques,?\s+and\s+procedures",
    r"weapons?\s+system\w*", r"\bwarheads?\b", r"\bammunition\b", r"warfight\w*", r"combat\s+(?:operation|order|power|support|arms)\w*",
    r"chain\s+of\s+command\s+(?:order|regulation)\w*", r"\brules\s+of\s+war\b|law\s+of\s+armed\s+conflict|geneva\s+convention\w*",
]
# ZAYIF terimler: her biri bir KÖK; aynı kökün çekimleri tek sayılır. FARKLI üç kök birlikte geçerse askeri sayılır.
ZAYIF = [
    r"\bbirlik\w*", r"\btabur\w*", r"\bbolukl\w*|\bbolug\w*|\bbolum\s+komutan\w*", r"\bkita\w*", r"\bastsubay\w*", r"\bsubay\w*", r"\bgeneral\w*",
    r"\bkomutan\w*", r"\bgorev\s+emri\b", r"\bsilah\w*", r"\bsavunma\b", r"\bguvenlik\s+kuvvet\w*", r"\bharp\b|\bsavas\w*",
    r"\bnobet\w*", r"\bkisla\w*", r"\bterhis\b", r"\balbay\w*|\byarbay\w*|\bbinbasi\w*|\byuzbasi\w*|\btegmen\w*|\bastegmen\w*",
    r"\buzman\s+(?:cavus|onbasi)\w*|\bonbasi\w*|\bcavus\w*", r"\bpiyade\w*|\btopcu\w*|\bzirhli\w*|\bistihkam\w*|\bmuhabere\s+(?:birlik|tabur|alay)\w*",
    r"\bfuze\w*|\bmayin\w*|\btorpido\w*|\bdenizalti\w*", r"\btaktik\w*", r"\bradar\w*", r"\bikmal\w*|\blojistik\s+destek\w*", r"\bmuharip\w*",
    r"\bsilahli\b", r"\basker\w*", r"\bnizam\w*|\bemir\s+komuta\b|\bemir-komuta\b",
    r"\bbattalion\w*", r"\bbrigade\w*", r"\bregiment\w*", r"\bplatoon\w*", r"\bsquadron\w*", r"\bgarrison\w*", r"\binfantry\b", r"\bartillery\b",
    r"\bsoldier\w*", r"\btroops?\b", r"\bweapon\w*", r"\bmissile\w*", r"\bcolonel\w*|\blieutenant\w*|\bsergeant\w*|\bcaptain\b|\bmajor\b", r"\bcombat\w*",
    r"\bmilitary\b", r"\bdefen[cs]e\b", r"\bnavy\b|\bnaval\b", r"\bair\s+force\b", r"\bcommander\w*", r"\bdeploy(?:ment|ed)\b", r"\btactic\w*",
]
_G = re.compile("|".join(GUCLU), re.I)
_Z = [re.compile(p, re.I) for p in ZAYIF]

# İzinli hedefler elle sayılmaz: katalogdan (yonlendirme-kurallari.json + modeller.json) türetilir; modeli claude/gpt/gemini
# ailesinde olmayan ya da karma ("a | b") hedefler kapalıdır. Katalog okunamazsa içe aktarma düşer → çağıran rc=66 ile durur.
import katalog
IZINLI_HEDEF = katalog.askeri_izinli_hedefler()
YASAK_ARKA = {"opencode", "opencode-oku", "openclaw"}
YASAK_MODEL = re.compile(r"deepseek|qwen|glm|kimi|k3\b|minimax|yi-|baichuan|ernie|hunyuan|doubao|1017|dsk", re.I)


def _norm(s):
    return unicodedata.normalize("NFC", s).translate(_KATLA).lower()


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
    g = sorted({m.group(0) for m in _G.finditer(t)})
    if g:
        nedenler.append("güçlü terim: " + ", ".join(g[:5]))
    else:
        z = [m.group(0) for r in _Z for m in [r.search(t)] if m]   # her kök en fazla bir kez sayılır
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
