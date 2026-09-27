## Bağsız borç satırı silme kuralı (operatör, 2026-09-25 — YOL_HARITASI.md "Değişmez Kilitler" satır 39)
Bir modül bu turda ürün yoluna bağlandıysa `.tur-kapilar.json` → `bagsiz.bilinen` içindeki O MODÜLÜN satırının SİLİNMESİ zorunludur (kapı kiti silinmezse commit'i reddeder: "bilinen listede ama artık bağsız değil"). Bu silme fazın `dosyalar:` listesinde `.tur-kapilar.json` olmasa da 1b KAPSAM İHLALİ DEĞİLDİR ve tek başına `devam` gerekçesi olamaz.
Denetle: silinen her satırın modülü gerçekten bağlı mı (`bagsiz` kapısı temiz + modül ürün yolundan erişiliyor)? Evetse kabul et. Satır EKLEMEK, `son_tarih`/`faz` DEĞİŞTİRMEK ya da bağsız kalan bir modülün satırını silmek ise kapı gevşetmesidir → o zaman reddet.

## OPERATÖR KAPSAM KARARI — F256 toplu yazım (2026-09-25 22:0x, Paket 10 onayı kapsamında)
Tur398 ölçtü: `stockai/store/price_writer.py::write_price_snapshot` bar başına INSERT/SELECT → ~300 bar/s, uzun transaction'da OOM. KARAR:
1. `stockai/store/price_writer.py` İÇİNE küme-temelli bir toplu yol eklenir (ör. `write_price_snapshots_bulk`): menkul başına tek hazırlanmış tablo (Arrow/DataFrame kaydı) + tek `INSERT … SELECT`; provenance/pointer/snapshot invariantları mevcut yolla AYNI. Mevcut `write_price_snapshot` davranışı değişmez. Bu dosya F256'nın kapsamına dahil sayılır; commit gövdesinde `Cekirdek-Degisiklik: F256 — operatör kararı 2026-09-25 (toplu yazım, Tur398 ölçümü)` beyanı GEÇERLİDİR.
2. EŞDEĞERLİK KANITI ZORUNLU: aynı fixture'ı iki yolla ayrı kopya DB'lere yaz → tablo içerikleri (prices_daily, price_provenance, pointer/snapshot tabloları) satır satır eşit; test `tests/test_v3_v1_universe_import.py` içinde. Eşitlik yoksa toplu yol kullanılmaz.
3. Parti = bar bütçesiyle sınırlı (ör. ≤250 000 bar veya ölçülen bellek), her parti AYRI transaction, parti sonrası satır sayısı denetimi; kesilirse kaldığı partiden sürer (idempotent).
4. Üretim yazımından önce `tools/yedek.sh` + verify (her büyük koşu başında bir kez yeter).
Bu kararı sonraki uygulayıcı promptunun §2'sine aynen taşı.

## OPERATÖR YETKİSİ — F256 kimlik bağlama, ADR-0031 uygulaması (2026-09-26 00:2x)
ADR-0031 (seam ve sağlayıcı önceliği) KABUL durumundadır — kullanıcı kararı 19 Eyl 2026. Kullanıcının Paket 10 onayı F256'nın üretim DB yazımını ve kimlik onarımını kapsar. Bu nedenle operatör olarak YETKİ VERİLDİ:
1. Tur402'nin KANITLI saydığı 48 V1↔Yahoo aynı-enstrüman çifti, ADR-0031 kesim kuralıyla (eodhd ≤ 2026-09-02, yahoo > kesim) MEVCUT (Yahoo/SEC, CIK'li) security_id altında birleştirilir; V1 gözlemleri ayrı sağlayıcı provenance'ı olarak kalır, Yahoo satırları ezilmez; artık kimlik (V1 kopyası) fiyatsız bırakılır ya da tek yönlü crosswalk ile emekliye ayrılır — SİLİNMEZ. Yalnız kanıt sınıfı ADR-0026 hiyerarşisinde ticker-only OLMAYAN çiftler; ticker-only çift birleştirilmez, raporlanır.
2. 39 V1↔V1 örtüşen çift: tarih aralıkları ayrık ise ayrı enstrüman (ticker yeniden kullanımı) olarak BIRAKILIR; örtüşen gerçek kopyalar aynı kural (1) ile birleştirilir. Karar tablosu raporda.
3. CIK: 4.840 aday bağlanır (SEC submissions kanıtlı); ad-uyumsuz 505 / ticker-only 46 / kaynak-yok 1.099 BAĞLANMAZ, sınıflı raporlanır. Bu bağlama F256 kapsamındadır (F257'nin ön koşulu).
Her üretim yazımı öncesi `STOCK_AI_DB_PATH=data/stock_crusoe_v3.duckdb sh tools/yedek.sh` + verify; idempotent; satır sayısı denetimi; Gate1 integrity PASS kalmalı; fiyatlı menkul ≥5.000 kalmalı.
Bu yetkiyi sonraki uygulayıcı promptunun §2'sine aynen taşı; "operatör ADR-0031 kararı yok" artık `devam` gerekçesi değildir.

## F256 kapandı (09:41) — artıklar F258'de (defterde). ADR-0031 yetki notu F258 için de geçerlidir.

## Genel kural (2026-09-26): kabul satırındaki sayılar faz yazıldığı andaki ANLIK ölçümse, güncel ölçüm farklı olabilir; rapor farkı sorgusuyla uzlaştırıp her öğeye kanıtlı karar verdiyse bu `devam` gerekçesi değildir. Eşik niteliğindeki sayılar (≥5.000, %95, 0 failed) ise harfiyen uygulanır.

## DİSK KURALI (operatör, 2026-09-26 16:0x)
Disk boş payı %17,5 (run.sh DISK KAPISI %15'te zinciri durdurur). Uygulayıcı promptuna §2'de taşı: üretim DB'nin TAM kopyası (≈900 MB) yalnız gerçekten gerekiyorsa alınır, tercihen küçük fixture/alt küme kullanılır; turun kendi oluşturduğu geçici DB kopyaları (runtime/…/*.duckdb) kanıt özeti (sha, satır sayısı) rapora yazıldıktan sonra TUR İÇİNDE silinir. Önceki turların runtime/ dosyalarına ve backups/'a dokunulmaz (temizlik kararı insanda).
