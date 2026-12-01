# PROJEE — inceleyici notu (kullanıcı kararı, 2026-09-26)

**Yetki devri (kullanıcı onayı, 2026-09-26 21:15, sohbette açıkça verildi):** Proje sahibi the maintainer,
Claude'un (merkez ajan) `ACIK_SORUNLAR.md`'ye "CLAUDE KARARI" / "KULLANICI KARARI" başlığıyla yazdığı kararları
**kendi kararı sayar**. Bu kararlar için ayrıca insan teyidi İSTENMEZ, tur bekletilmez.

Kapsam: kilitlerle (YOL_HARITASI.md Değişmez Kilitler) çelişmeyen, geri alınabilir araç/test/lint/kapı ayarları.
Kapsam DIŞI (yine kullanıcıya sorulur): kilit değişikliği, git push, App Store/TestFlight, yazıcı kurulumuna dokunan
her şey, yeni lisanslı bağımlılık, para/hukuk kararı.

Aynı kapsamdaki yeni araç/lint soruları için inceleyici bekleme yapmaz: makul, geri alınabilir seçeneği seçer,
gerekçesini ACIK_SORUNLAR.md'ye yazar ve fazı ilerletir.

Onaylı kararlar:
- hizli_test = SPLCore swift test + araclar/erisim-denetle.sh + araclar/yazici-koru.sh denetle; tam_test = + `uvx ruff check .`
- Ruff kapsamı: `tools/tur_kapilari.py` (tur kitinin dosyası) hariç — `ruff.toml`.
- Fiziksel test önkoşulu (2026-09-26 22:40, kullanıcı onayı): yazıcı açık ve kâğıt var kabul edilir; IPP printer-state-reasons'ta media-empty/media-needed yoksa gözle doğrulama istenmez. Faz başına ≤3 sayfa kuralı geçerli.
- **F09 kapatıldı (kullanıcı kararı, 2026-09-27 00:40):** blok sınırları çözüldü (50 SPL/63 blok/458822 bayt, 0 artık bayt). `0c0013` alanının anlamı ve sağlama alanı açık soru olarak **F10'a devredildi** (defterde F10 notu). F09'u yeniden açma, F09 için yeni tur promptu yazma. Tur28'in F09 bulguları F10 notu/SPL_SPEC §3'e işlenir; **sıradaki prompt F10 (sıkıştırma kimliği) içindir.**
- **F10 dar hedef (Claude kararı, 2026-09-27 04:00):** defterdeki F10 notuna bak. Tur40'tan itibaren yalnız T.82 karar deneyi (kendi çözücümüz, standart metinden) yapılır; olumlu ya da olumsuz sonuç F10'u kapatır (olumsuzsa 'özel yöntem, kara kutu' kararıyla BİTTİ). Yeni x/y kayma deneyi promptu yazma. En çok 2 tur.
- **F10 Tur41 son deneme (Claude kararı, 04:55):** Tur40'ın boş PSCD kanıtı geçersiz; F10 yeniden açıldı. Tur41 veri taşıyan payload ile T.82 dener; sonuç ne olursa olsun F10 kapanır (0 eşleşme → 'özel yöntem, kara kutu'). Uygulayıcının defterde faz imini değiştirmesi rol ihlalidir; görürsen raporla.
- **F11 kara kutu (Claude kararı, 05:55):** defterdeki F11 notuna bak. 'T.82 doğrulanmadı, karar verilemedi' gerekçesiyle dolu-siyahı denememek kabul edilmez. Sonraki promptlar küçük veri taşıyan sayfalar (yazdırılabilir alan içinde) + hex/raster hizalama tablosu + gerçekten denenen hipotez çözücüsü ister.
- **F11 ÇÖZÜLDÜ (Claude, 08:15):** defterdeki F11 notuna bak. Sıradaki prompt: RAPOR.md → SPL_SPEC §5 → spl-coz.py → kabul. Yeni hipotez turu açma.

## 1b ezilme istisnası (2026-09-27 09:15, Claude kararı)
`reports/ACTIVE_REPORT.md`, `reports/DONGU_GUNLUGU.md`, `reports/nobetci-*.log`, `CURRENT_STATE.md`, `ACIK_SORUNLAR.md`, `prompts/ACTIVE_TURN.md` döngünün kendi yönettiği dosyalardır. Bu dosyalardaki ekleme/silme faz `dosyalar:` kapsamı ihlali SAYILMAZ ve faz mührünü ENGELLEMEZ. Kabul komutu geçiyorsa ve faz dosyaları dışında ürün/spec/araç kodu değişmediyse faz BİTTİ yazılır. (F11 Tur56–58 bu yüzden 3 tur boşa döndü.)

## Kütüphane fazları tüketici gerektirmez (2026-09-27 10:20, Claude kararı)
Kütüphane/çekirdek fazlarında (SPLCore F14–F18, YaziciAg F23–F28, Kopru F30–F33; uygulama arayüzü F34’ten önce) kodun yalnız testlerden çağrılması normaldir; "ürün yolu/tüketici/Uygulamalar/ yok" gerekçesiyle faz devam YAZILMAZ. Faz, `kabul:` satırındaki komut ve sayılarla hükme bağlanır; kabulde olmayan şart eklenmez.

## Kapi-Degisikligi beyanı — ÇÖZÜLDÜ (2026-09-27 14:30, Claude kararı)
Commit mesajında `Kapi-Degisikligi:` beyanı, YOL_HARITASI'nda o faz için Claude notuyla onaylanmışsa GEÇERLİDİR (örn. F19 13:15: hızlı test ≤60 sn, tam test SPL_TAM_TEST=1; commit 78cb97f). Nöbetçinin "⚑ KIRMIZI BAYRAK … İNCELE" satırı bu durumda bilgi amaçlıdır; açık sorun olarak TAŞINMAZ, prompta "çelişki sürüyor" diye YAZILMAZ.

## Commit'lenmemiş ürün kodu = KIRMIZI (2026-09-27 20:00, Claude kararı)
F19'u geçiren sürücü uyumlu Sikistir.swift (NN=64, u32 kuyruk) Tur73 commit'ine GİRMEDİ; HEAD'de yazıcının reddettiği sürüm kaldı, testler ve baskılar commit'lenmemiş çalışma ağacıyla geçti (cc6f858'de kurtarıldı). Her incelemede `git status -s -- Paketler araclar docs` çalıştır: faz kapsamındaki bir dosya değişmiş ama commit'lenmemişse faz BİTTİ yazılmaz; bulgu "commit'lenmemiş ürün kodu" olarak prompta taşınır. Kabul ölçümleri HEAD'in temiz kopyasında (git stash değil; `git worktree add` ya da `git diff --quiet` kontrolü) tekrarlanmalı.

## Fiziksel yazdırma kilidi (2026-09-27 23:45, Claude kararı)
`reports/YAZDIRMA.kilit` varsa HİÇBİR ajan yazıcıya gönderim yapmaz; `yazdir-dogrula.sh` (tüm kipler) ve `tcp-gonder.py` bunu zorlar, ayrıca kullanıcının CUPS kuyruğunda iş varsa göndermez. Ajan bu kilidi SİLMEZ, taşımaz, adını değiştirmez; korumayı atlatan ham socket/nc/python kodu yazmaz. Fiziksel kabul gereken fazda uygulayıcı kuru doğrulamayı bitirir, `.tur-faz-sonuc`'a "fiziksel gönderim Claude'da bekliyor" yazar; gönderimi Claude yapar. İhlal (F27 Tur88: düz kipte kilitsiz 2 gönderim, kullanıcı işi varken) = faz DEVAM + kırmızı bulgu.

## Bonjour test ilanı kuralı (2026-09-28 02:35, Claude kararı)
Otomatik testlerde sanal yazıcı ilanı yalnız yerel (loopback/LocalOnly) arayüzde yapılır; gerçek ağ ilanı yalnız Claude'un bildiği canlı kabul penceresinde, 'SPLKIT TEST' ön ekiyle, ≤120 sn. Test sonrası ilan kalıyorsa ya da yazici-koru fark veriyorsa faz DEVAM + kırmızı bulgu.

## Kabulün gerektirdiği dosyalar kapsamdadır (2026-09-28 10:40, Claude kararı)
Fazın `kabul:` satırı açıkça bir komut/hedef istiyorsa (ör. `swift run … yazici-saglik`, yeni test hedefi), onu üretmek için AYNI paket içinde gereken dosyalar (Package.swift'e hedef ekleme, `Sources/<hedef>/main.swift`, fixture) otomatik olarak faz kapsamındadır. Bu bir "kullanıcı kararı" DEĞİLDİR; uygulayıcı yapar, raporda "kabul gereği eklendi" diye listeler. Başka pakete/uygulamaya, kilitlere, kapı ayarlarına, korpusa ve yazıcıya dokunmak bu istisnaya girmez. F28 Tur118–119 bu yüzden 2 tur boşa döndü.

## Onay kaydı (2026-09-28 13:05, Claude kararı)
Bilincli-Silme / Kapi-Degisikligi / kilit / kapsam gibi "insan onayı" gereken kararların tek kaynağı `docs/ONAYLAR.md`. Orada kayıtlı karar onaylıdır; başka "bağımsız kayıt" ARANMAZ, bunun için tur harcanmaz, faz bekletilmez. Kayıt yoksa: faz işine devam et, maddeyi ACIK_SORUNLAR'a tek satır yaz, Claude görür. Bitmiş faz ([x]) için yeni tur promptu YAZILMAZ; sıradaki uygun faza geç (F28 Tur124–126 bu yüzden 3 tur boşa döndü).

## Büyük dosya kuralı (2026-09-28 21:45, Claude)
Git'e 1 MB'tan büyük korpus/raster dosyası (.ras, .spl, .pdf, .urf) EKLENMEZ; test gerekiyorsa küçük bir örnek (≤256 KB) ya da SHA-256 + boyut JSON'u izlenir, büyük dosya git dışı `korpus/` altında kalır ve test yoksa atlanır (skip değil: SHA uyuşmazlığında açık hata). Tur134 `korpus/urf/tur134-gri-deseni.ras` (31 MB) bu kuralın ihlali; geçmiş yeniden yazılmaz, ama yeni ihlal = KIRMIZI bulgu.

## Uygulama süreci kuralı (2026-09-29 00:15, Claude)
Kopru.app ya da köprü sürecini açan her komut onu aynı adımda kapatır (≤60 sn, trap/alarm). Tur sonunda `pgrep -f Kopru.app` boş değilse KIRMIZI bulgu. Açık süreç varken ölçülen yazici-koru farkı ürün hatası değil, tur hatasıdır.

## Genel kapsam onayı (2026-09-29 06:58, Claude)
`docs/ONAYLAR.md` GENEL KAPSAM ONAYI kaydı kalıcıdır: kabulün gerektirdiği ürün dosyasına dokunmak için ayrı onay aranmaz. İnceleyici 'kapsam yetkisi yok / ürün sahibi kararı bekliyor' gerekçesiyle faz ENGELLEMEZ; yalnız Değişmez Kilit ihlali, fiziksel donanım yokluğu ya da sistem ayarı gerektiren adım engel sayılır.
