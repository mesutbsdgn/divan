# Örnek: Sıkıştırılmış Durum Bildirgesi (`CURRENT_STATE.md`)

```markdown
# CURRENT STATE: Örnek Karar Motoru (ORNEK_PROJE)

- **Son Güncelleme Turu:** ORNEK_Faz1_Tur42
- **Aktif Tur Promptu:** `prompts/ORNEK_Faz1_Tur43_negatif_marj_korumasi.md` (Pointer: `prompts/ACTIVE_TURN.md`)
- **Aktif Commit SHA:** `e4a91c7`
- **Tarih:** 2026-09-01
- **Çekirdek Sabitleri Hash (MD5):** `e4d909c290d0fb1ca068ffaddf22cbd0` (DEĞİŞMEZ)
- **CI Test Durumu:** 420 passed, 0 failed, 2 skipped

---

## 1. Aktif Mimari & Veritabanı Şeması (Özet)
| Tablo / Model | Sorumluluk | Kritik Değişmez / Kısıt |
| :--- | :--- | :--- |
| `core_pilot_configs` | Sistem parametreleri | Yalnızca okunabilir, turda değiştirilemez |
| `inventory_snapshots` | Stok hareketleri ve tahmin | Negatif stok kontrolü (Check constraint) |
| `decision_rules` | Karar motoru kuralları | Kural çakışma dedektörü devrede |
| `pricing_audit_logs` | Fiyat kararları izleme | İptal edilemez, salt-eklenir (append-only) |

---

## 2. İddia Durum Matrisi
*(Açıklama paragrafları yerine kompakt tablo kullanılır. Detaylı kanıtlar ilgili turun arşivindedir.)*

| ID | İddia Başlığı | Kategori | Durum | Doğrulama Şekli | Son Tur |
| :--- | :--- | :--- | :--- | :--- | :--- |
| C-01 | Çekirdek sabitleri koruması | Güvenlik | **PASS** | MD5 Hash + Sentinel Test | Tur-42 |
| C-02 | İskonto tavanı kontrolü | Karar Motoru | **PASS** | 3 ardışık koşu (E2E) | Tur-41 |
| C-03 | Negatif marj koruması | Karar Motoru | **PASS** | Kasten bozma (400 Bad Request) | Tur-42 |
| C-04 | CI nöbetçisi uyumu | CI/CD | **PASS** | CI Actions Pipeline | Tur-42 |
| ... | *(Kalan iddialar aynı kompaktlıkta listelenir)* | ... | ... | ... | ... |
| C-50 | Rapor bütünlüğü ve kapanış | Raporlama | **PASS** | İnceleyici bağımsız kontrolü | Tur-42 |

---

## 3. CI Nöbetçileri (Sentinels) Özeti
- **Nöbetçi Seti:** v2.4 (Aktif ve Yeşil)
- **Kritik Kural:** Herhangi bir nöbetçiyi devre dışı bırakan PR doğrudan reddedilir.
- **Son Kasten Bozma Doğrulaması:** Tur-42'de C-03 için kasten bozma yapıldı ve CI kırmızı verdi.

---

## 4. Son Turun Özeti ve Devralınan Durum (En Fazla Son 2 Tur)
- **Tur-42 (Tamamlandı):** Dinamik marj eşiği doğrulaması eklendi. 6/6 kasten bozma başarılı. Çekirdek sabitleri el değmeden korundu.
- **Tur-41 (Tamamlandı):** Veritabanı indeks optimizasyonu tamamlandı. 3 ardışık test koşusunda dalgalanma görülmedi.
- *(Tur-40 ve öncesi `ARCHIVE_LOG.md` dosyasına aktarılmıştır.)*

---

## 5. Açık Riskler & Tuzaklar
- `inventory_snapshots` tablosunda batch ekleme sırasında hız sınırı (rate limit) 500 req/s.
- `core_constants.py` dosyasına dokunan testler sandbox içinde izole mock kullanmak zorundadır.
```
