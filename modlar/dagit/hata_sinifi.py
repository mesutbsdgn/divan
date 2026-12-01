"""Tek hata sınıflandırıcı: bütün arka uçlar (codex, claude, opencode, openclaw, agy) AYNI tabloyu kullanır.

Önceden beş yerde (dagit.sh içinde codex kabuk zinciri, ara/openclaw, opencode, agy ve dagit_yardim.siniflandir_claude)
her biri kendi sözcük listesi ve KENDİ öncelik sırasıyla sınıflandırıyordu; aynı hata metni arka uca göre farklı sınıfa
düşebiliyordu. Artık tek sıra ve tek sözcük tablosu var.

Sınıflar (dış çıkış kodu = `kod`; iç kodlar 7 ve 8 dış kodu değiştirmez, yalnız devre kesici nedenini ayırır):
  KOTA(2)       hız/kota/kullanım sınırı          → sıradaki yedek adım
  KIMLIK(5)     oturum/anahtar/yetki              → sıradaki yedek adım
  GECICI(6)     aşırı yük, 5xx, zaman aşımı, bağlantı → sıradaki yedek adım
  MODEL_YOK(7)  model kimliği bu istemcide tanınmadı → dış rc 5, 10 dk devre kesici
  BAKIYE(8)     API bakiyesi/fatura bitti          → dış rc 2, 1 sa devre kesici
  GOREV(3)      görev/model hatası                → yedeğe GEÇİLMEZ (aynı iş başka modelde de patlar)

Öncelik (üstteki kazanır): BAKIYE > GECICI > KOTA > KIMLIK > MODEL_YOK > GOREV.
Gerekçe: bakiye metni kota sözcüklerini de içerir; "overloaded" ile "rate limit" birlikte geçerse yeniden denemek
doğrudur; 'unrecognized_model' uyarısı her çağrının stderr'inde bulunabilir, bu yüzden en sonda aranır.
Üç haneli durum kodları yalnız sayı sınırıyla eşleşir ("1500" ya da "4290" eşleşmez).
"""
import re
import sys

GOREV, KOTA, KIMLIK, GECICI, MODEL_YOK, BAKIYE = 3, 2, 5, 6, 7, 8
AD = {GOREV: "gorev", KOTA: "kota", KIMLIK: "kimlik", GECICI: "gecici", MODEL_YOK: "model-yok", BAKIYE: "bakiye"}
YEDEGE_GECER = {KOTA, KIMLIK, GECICI, MODEL_YOK, BAKIYE}


def _kod(*kodlar):
    return r"(?<!\d)(?:" + "|".join(kodlar) + r")(?!\d)"


# (sınıf, sözcükler, durum-kodu-deseni) — sözcükler küçük harfli alt dize, durum kodu sayı sınırlı regex.
TABLO = [
    (BAKIYE, ("credit balance", "insufficient credit", "insufficient_quota", "billing", "payment required"), None),
    (GECICI, ("overloaded", "econnreset", "econnrefused", "socket hang up", "timed out", "timeout", "stream disconnected",
              "connection reset", "connection refused", "connection error", "gateway", "service unavailable", "unavailable",
              "temporarily"), _kod("500", "502", "503", "504", "529")),
    (KOTA, ("rate limit", "rate_limit", "ratelimit", "usage limit", "quota", "too many requests", "at capacity",
            "resource_exhausted", "insufficient balance", "limit reached"), _kod("429")),
    (KIMLIK, ("not logged in", "login required", "login", "unauthorized", "unauthenticated", "permission_error", "api key",
              "api-key", "oauth", "authenticate", "session expired", "sign in", "refresh token"), _kod("401", "403")),
    (MODEL_YOK, ("unrecognized_model", "not recognized as a known model", "model not found", "unknown model"), None),
]


def siniflandir(metin):
    """Hata metnini sınıf koduna çevirir (3 görev, 2 kota, 5 kimlik, 6 geçici, 7 model yok, 8 bakiye)."""
    h = (metin or "").lower()
    for sinif, sozcukler, durum in TABLO:
        if any(s in h for s in sozcukler) or (durum and re.search(durum, h)):
            return sinif
    return GOREV


def dis_kod(sinif):
    """Dış çıkış kodu: 7 → 5, 8 → 2 (devre kesici nedeni için iç kod ayrıca taşınır)."""
    return {MODEL_YOK: KIMLIK, BAKIYE: KOTA}.get(sinif, sinif)


def aciklama(sinif):
    return {KOTA: "kota/hız sınırı", KIMLIK: "kimlik/oturum", GECICI: "geçici altyapı hatası", MODEL_YOK: "model kimliği tanınmadı",
            BAKIYE: "API bakiyesi bitti", GOREV: "görev hatası (yedeğe geçilmez)"}[sinif]


if __name__ == "__main__":
    # Kullanım: hata_sinifi.py [--ad|--dis] < metin   → iç sınıf kodu (--ad: adı, --dis: dış çıkış kodu)
    s = siniflandir(sys.stdin.read())
    print(AD[s] if "--ad" in sys.argv else dis_kod(s) if "--dis" in sys.argv else s)
