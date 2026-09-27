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
SPLCore fazlarında (F14–F18) kodun yalnız testlerden çağrılması normaldir; "ürün yolu/tüketici/Uygulamalar/ yok" gerekçesiyle faz devam YAZILMAZ. Faz, `kabul:` satırındaki komut ve sayılarla hükme bağlanır; kabulde olmayan şart eklenmez.
