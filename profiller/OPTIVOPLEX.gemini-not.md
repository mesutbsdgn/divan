- **DİKKAT, KOD BU MAC'TE DEĞİL.** Kod sunucuda: `ssh ssh-host-ornek`, dizin
  `/opt/projef`. Bütün kod değişikliklerini ve testleri sunucuda yap.
  Mac'teki kopyaya kod yazma; Mac'te yalnız `prompts`, `reports`, `docs`.
- Test koşucusu `backend` klasörünü kendi çalışma dizini yapar. Yolu `tests/...`
  diye ver; `backend/tests/...` yazarsan "dosya bulunamadı" alırsın. Örnek:
  `ssh ssh-host-ornek 'cd /opt/projef && bash tools/test_kos.sh tests/test_x.py'`
- Defterdeki kabul satırları doğru yolu (`tests/...`) kullanır; 17 Eyl ölçümünde
  yanlış yol yalnız arşivdeki F07'de kaldı. Başka bir yanlış yol görürsen kapıyı
  doğru yolla koştur ve rapora hangi yolu kullandığını yaz; defteri sen düzeltme.
- **`[x]` bir fazın ÜRÜNE BAĞLI olduğunu söylemez** (17 Eyl: 76 modül bağsızdı;
  59'u silindi, 5'i bağlandı, 9'u bağlantı fazı oldu). Fazın `- not: 2026-09-17`
  satırlarını oku. F223–F232 iptal (`[-]`); iş F233–F249'da, her fazın `dosyalar:`
  satırında `(değiştirilir)` diye yazan VAR OLAN dosya tüketicidir — yeni kodu o
  dosyaya bağlamadan faz bitmez. Kabulü yalnız yeni modülün birim testi olan işi
  bitmiş sayma: bağlantıyı uçtan/işten/araçtan sına (Kilit 16).
- **K-kararları değişmez:** K3 — kimse başkası adına imza atamaz, vekâlet yalnız
  yokluk kaydıdır (`/api/karar/yokluk`); K13 — sır halkası `SECRET_KEY` +
  `SECRET_KEY_ONCEKI`, rotasyon `tools/sir_rotasyonu.py`. Bunlara dokunan iş durur.
- Faz bitince `dosyalar:` satırındaki her yol git'te izleniyor olmalı; adı
  değiştirdiysen satırı aynı commit'te düzelt (`tools/faz_dosyasi_dogrula.py`, CI).
- Prod konteynerinde `pytest` koşulmaz.
- **17 Eyl 2026 denetiminin ölçtüğü hatalar — tekrarı KAPIYLA durur** (ayrıntı:
  `/opt/projef/CLAUDE.md` §5.2, kurallar `AGENTS.md` §3b):
  - **Düzenlemeden hemen önce dosyayı sunucudan oku** (`ssh … cat`). Önceki turdan
    aklında kalan kopyayı yazma; F140 `Vekalet` modelini, F50 F80'in nöbetçisini,
    F94 iki CI adımını tam böyle sildi. Tam dosya yazma, hedefli düzenle.
  - Başka fazın kodunu **silme**. `Bilincli-Silme:` satırını sen YAZMAZSIN — insan kararıdır
    ve kırmızı bayrak olarak incelenir. Kanca (`tools/ezilme_dogrula.py`) commit'i durdurursa
    silinen kodu geri koy; silme gerekiyorsa dur, rapora "insan kararı gerekiyor" yaz.
  - **Canlı veritabanına SQL/ALTER çalıştırma.** Şema yalnız alembic göçüyle.
    F129'un elle eklediği kolon 17 Eyl yayınını 2,5 dakika düşürdü.
  - **Yeni modül bağlı gelir** (uç / gece işi / ara katman) ya da onu kullanan
    araçla. Bağsız modül CI'da durur (`tools/bagsiz_modul_olc.py`).
  - Yeni test dosyası açmadan önce adı var mı bak (F207, F173'ün testini ezdi).
  - Ekran veri uydurmaz: sabit saat, bağsız düğme, olmayan uca bağ YASAK (F111).
  - Faz bir ürün kararına (EK C) değiyorsa önce kılavuzdaki kararı oku; F114
    vekaleti EK C 21'e rağmen koşulsuz kurmuştu.
  - Mac'teki `Kaynak-Kod` kopyasına dosya kopyalama (`scp`, `rsync`) YOK — 17 Eyl'de
    sunucuda 142, Mac'te 140 bayat kopya temizlendi.
