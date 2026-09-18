# Sıkıştırılmış Durum Bildirgesi (`CURRENT_STATE.md`) Şablonu

> **STATE COMPACTION PRENSİBİ:**
> Bu dosya hiçbir zaman 20-25 KB'ı aşmamalıdır. Geçmiş turların ham logları, kapanmış tartışmalar ve eski kronoloji `ARCHIVE_LOG.md` dosyasına devredilir (log rotation). Burada yalnızca **yaşayan sistemin şu anki fotoğrafı** tutulur.

---

# CURRENT STATE: [PROJE ADI]

- **Son Güncelleme Turu:** [PROJE]_[FAZ]_Tur[NN]
- **Aktif Tur Promptu:** `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md` (Pointer: `prompts/ACTIVE_TURN.md`)
- **Aktif Commit SHA:** `[commit-sha]`
- **Tarih:** YYYY-MM-DD
- **Kritik Sabitler / Değişmezler Hash (MD5):** `[hash_değeri]` (DEĞİŞMEZ)
- **CI Test Durumu:** [X passed, Y failed, Z skipped]

---

## 1. Aktif Mimari & Veritabanı Şeması (Özet)
| Tablo / Model / Servis | Sorumluluk | Kritik Değişmez / Kısıt |
| :--- | :--- | :--- |
| `[Bileşen 1]` | [Sorumluluğu] | [Kritik kısıt] |
| `[Bileşen 2]` | [Sorumluluğu] | [Kritik kısıt] |

---

## 2. İddia ve Kabul Kriterleri Durum Matrisi
*(Açıklama paragrafları yerine kompakt tablo kullanılır. Detaylı kanıtlar ilgili turun arşivindedir.)*

| ID | İddia Başlığı | Kategori | Durum | Doğrulama Şekli | Son Tur |
| :--- | :--- | :--- | :--- | :--- | :--- |
| C-01 | [Temel Değişmez Koruması] | Güvenlik | **PASS** | Hash / Sentinel Testi | Tur-XX |
| C-02 | [İş Mantığı Sınırı] | Karar Motoru | **PASS** | 3 ardışık koşu (E2E) | Tur-XX |
| C-03 | [Hata / İstisna Koruması] | Hata Yönetimi | **PASS** | Kasten bozma testi | Tur-XX |
| ... | *(Kalan iddialar aynı kompaktlıkta listelenir)* | ... | ... | ... | ... |

---

## 3. CI Nöbetçileri (Sentinels) Özeti
- **Nöbetçi Seti:** [Aktif sürüm ve toplam sayı]
- **Kritik Kural:** Herhangi bir nöbetçiyi devre dışı bırakan PR doğrudan reddedilir.
- **Son Kasten Bozma Doğrulaması:** [Son doğrulanan kural ve sonucu]

---

## 4. Son Turun Özeti ve Devralınan Durum (En Fazla Son 2 Tur)
- **[Son Tur] (Tamamlandı):** [Yapılan atomik işin özeti ve test durumu].
- **[Önceki Tur] (Tamamlandı):** [Önceki turun özeti].
- *(Daha önceki turlar `ARCHIVE_LOG.md` dosyasına aktarılmıştır.)*

---

## 5. Açık Riskler & Tuzaklar
- [Sistemdeki hız sınırı, oturum kapasitesi veya mock gerektiren tuzaklar]
