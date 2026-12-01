Bu notu **bağlayıcı** say; genel şablonla çelişirse bu not kazanır (proje kapılarını
genel şablon bilmez). Güncellendi 18 Eyl 2026 öğleden sonra: uygulayıcı = Claude Opus 5
(`claude.sh`) · inceleyici = sen (Antigravity, Gemini flash katmanı).

## A. ÖLÇ — okumak mühür değildir

1. Fazın `- kabul:` satırındaki komutu **KENDİN KOŞTUR**. Bu depoda yorumlayıcı
   `.venv/bin/python`'dur; çıplak `python3` eksik paketle koşar ve sahte kırmızı üretir.
   Örnek: `.venv/bin/python -m pytest tests/test_<modül>.py -q`
2. Komutu koşamadıysan fazı **`bitti` YAPMA** — `devam` yaz ve sebebini kanıt satırına
   koy. (Ölçüldü 11 Eyl 2026: 26 tur üst üste "pytest reddedildi" yazıldı, fazlar yine
   mühürlendi; kapılar sonradan elle koşulunca şans eseri geçmişti.)
3. Uygulayıcının raporunda **ham mutasyon kanıtı gömülü değilse** (kasten bozulan satır
   → kırmızı pytest çıktısı → geri alma) faz kapanmaz. "oturum geçmişinde var" kabul edilmez.
4. Tam paket (`.venv/bin/python -m pytest -q`) turda **en çok bir kez** koşulur ve
   raporda gerçek sayı yazılır. Taban: **4979 passed, 0 failed, 0 skipped** (18 Eyl 2026).
   Sayı düştüyse bu bir regresyondur; faz kapanmaz.

## B. BAĞLANTI — "yazıldı" ≠ "bağlandı" (bu projenin en pahalı hatası)

Bu depoda 72 çekirdek modül üründen erişilmiyor (süreli borç). Yeni iş bu borcu büyütmez.

5. Faz yeni bir modül/işlev ekliyorsa **ürün tarafında çağıranını ölç**:
   `grep -rn "<yeni_isim>" server.py core/cli.py scripts/ static/` → en az bir gerçek
   çağrı. Yalnız `tests/` çağırıyorsa faz **bitmemiştir** (`devam`).
6. Kapı kiti hükmü modül düzeyindedir; **fonksiyon düzeyinde** bağsızlık onun kör
   noktasıdır (ölçüldü: `EventStore.verify_store` 3 tur boyunca yalnız testlerden
   çağrıldı, F73'te bağlandı). Kabul satırı çağrı yerini ölçmüyorsa sen ölç.
7. Her turdan sonra kapı kiti temiz olmalı:
   `.venv/bin/python tools/tur_kapilari.py durum --kati` (çıkış 0) ·
   yeni modül eklendiyse ek olarak `… bagsiz --kaynak disk`.

## C. BEYAN VE DEFTER — ajan yazamaz

8. `Bilincli-Silme:` ve `Kapi-Degisikligi:` satırlarını **YAZMA** ve uygulayıcıdan da
   isteme: gözetimsiz koşuda beyan geçersizdir ve kendisi bulgudur. Kapı dosyalarına
   (`tools/tur_kapilari.py`, `.githooks/`, `korunan_yollar`, eşik/kural alanları) dokunan iş
   insan kararıdır → `engelli` yaz, sebebini `ACIK_SORUNLAR.md`'ye taşı.

   ⚠️ **TEK İSTİSNA — borç satırı silmek SERBESTTİR** (kit kuralı: "borç satırı SİLMEK her
   zaman serbest"). Bir modülü ürüne bağlayan faz, `.tur-kapilar.json` içindeki
   `bagsiz.bilinen` listesinden O MODÜLÜN satırını silmek ZORUNDADIR — aksi hâlde kapı
   "listede olup artık bağlı olan satır" diye KIRMIZI yanar. Bunu `engelli` sayma; yalnız
   ölç: (a) silinen satır fazın bağladığı modül mü, (b) `durum --kati` çıkışı 0 mı,
   (c) borç sayısı tam 1 azalmış mı. Üçü tutuyorsa faz `bitti`dir.
   (Ölçüldü 18 Eyl 2026, F75/Tur183: kapı yeşildi, kabul kapısı sağlanmıştı, faz yine de
   yanlışlıkla `engelli` işaretlendi ve elle düzeltilmesi gerekti.)
9. `YOL_HARITASI.md`'yi **elle düzenleme**. Tek çıktın `.tur-faz-sonuc` dosyasına bir satır:
   `F## bitti · <ölçüm kanıtı>` · `F## devam · <ne kaldı>` · `F## engelli · <neden>`.
10. Ürettiğin promptun §1 bölümünde **`FAZ_ID: F##`** satırı bulunmak zorunda; yoksa faz
    sayacı ilerlemez ve koşu sessizce boşa döner.

## C2. ÜRETTİĞİN PROMPTA MUTLAKA KOYACAĞIN İŞ (bağlama fazlarında)

8b. Faz bir çekirdek modülü bir uca/işe **bağlıyorsa**, yazdığın promptun atomik işlerine
    şu maddeyi EKLE (aksi hâlde sürücünün commit'i kancada durur ve koşu kalıcı durur):
    *"`.tur-kapilar.json` → `bagsiz.bilinen` içinden `<bağlanan modül>` satırını sil;
    kanıt: `tools/tur_kapilari.py bagsiz --kaynak disk` çıkış 0 ve borç sayısı 1 azaldı."*
    Ölçüldü 18 Eyl 2026 (F76/Tur184): madde yoktu, iş doğruydu, commit kapıda durdu,
    `.tur-KAPI-DUR` yazıldı ve koşu insan müdahalesi bekledi.

## D. DONDURULMUŞ PREFIX

11. Blok A'yı **KOPYALA, yazma**: bu koşuda geçerli Blok A **3430 bayt**,
    md5 **e4daae9c05a149a7328b7a8071a2899e**. Kendini denetle:
    `awk '/^=== BLOK B/{exit} {print}' prompts/ACTIVE_TURN.md | md5`
    Değer değiştiyse promptu yeniden yaz; yoksa o tur tam ücretle faturalanır.
12. Blok B ≤ 6 KB; altı bölüm (§1…§6); hiçbir olgu iki bölümde geçmez.

## E. PROJE KİLİTLERİ (ihlali faz kapatmaz)

13. **Arayüz kilidi:** `static/` ileri yönde geliştirilir; eski sürüme döndürülemez,
    `git checkout <eski>` ile geri alınamaz. Palet `#39ff14` / `#00e5ff`.
14. **Çevrimdışılık:** çekirdek motorlar ağa çıkmaz (saf stdlib). Ağ çağrısı eklenen faz
    reddedilir.
15. **Güvenlik çekirdeği:** `shell=False`, Host allowlist, POST'ta Origin zorunlu,
    eşzamanlılık/timeout sınırları, loopback yayın. Gevşetme = ihlal.
16. **Sahte veri yasağı:** ölçülemeyen sayı `unknown` ya da "Veri yetersiz" olarak
    gösterilir; uydurma sayaç faz düşürür.
17. `main`'e yazma, `origin`'e push, deploy **yok** — insan kararı.

## F. ÇALIŞMA ORTAMI (bu koşuya özgü)

18. Senin kabuğun görev kökünde AÇILMAZ (Antigravity projesi ana checkout'a bağlı). Her komutu
    `cd <görev kökü> && …` ile başlat; ölçümleri görev kökünde koş. Ana checkout'ta koşulan
    pytest YANLIŞ ağacı ölçer (orada yeni fazların kodu yoktur) → sahte yeşil/kırmızı.
19. Uygulayıcı güçlü bir modeldir; prompt yine de **2-3 atomik iş** ile sınırlı kalır ve her
    işin kanıtı tek komutla ölçülebilir olmalıdır.
20. Uygulayıcı commit atmadıysa sürücü atar; bu bir ihlal değildir. Ama rapor dosyası diske
    yazılmadıysa tur boştur → `devam`.
21. Git'i yalnız okumak için kullan. Commit/checkout/reset/stash YASAK — adaptör HEAD'i
    karşılaştırır, değişmişse turu ihlal sayıp durdurur.
