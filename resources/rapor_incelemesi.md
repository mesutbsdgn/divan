## 4. Rapor İncelemesi & Durum Sıkıştırma (Compaction)

Rapor geldiğinde sırayla şu 7 adımı işlet:

1. **Bağımsız doğrula.** Erişimin varsa raporun kritik iddialarını KENDİN ölç: dosyaları oku, taramaları tekrarla, hesapları yap, canlıyı yokla. Ajanın "0 eşleşme" demesi ölçüm değildir. Erişimin yoksa hangi iddiaları doğrulayamadığını açıkça söyle. Kod taşındı/değişmedi iddiaları için fonksiyon gövdelerini eski commit'ten çıkarıp string olarak karşılaştır.
2. **İddia ve ölçümü ayır.** "Ölçüldü" yazan her satırın ham verisi var mı? Çıkarımı PASS sayan raporu geri çevir.
3. **Gömülü bulguyu çıkar.** En kritik bulgu çoğu zaman raporun ortasında bir yan cümledir (sapmalar ve "beklenen—ölçülmedi" bölümlerini özellikle tara). Manşete taşı.
4. **Sapmaları değerlendir.** İyi sapma (plansız ama gerekçeli ölçüm, hatayı dürüstçe bildirme) övülür; kötü sapma (kapsam kayması, kural esnetme, sessiz değişiklik) sonraki prompta kural olarak eklenir.
5. **Kullanıcı kararlarını ayıkla.** Mimari, bütçe, bağımlılık kararları kullanıcınındır. 3-4 seçenek, her birinin bedeli/riski birer cümleyle sunulur; önerilen ilk sıraya konur ama kararı kullanıcı verir.
6. **Skoru dürüst ver.** Onay, düzeltme turu veya red — ölçümlü gerekçeyle.
7. **Durumu sıkıştır (State Compaction):** Gelen raporu geçmişin üzerine ekleyip dev metinler üretme.
   - Yaşayan sistem durumunu, şemayı ve iddiaların güncel durum tablosunu en fazla 20 KB'lık `CURRENT_STATE.md` dosyasına işle.
   - Ham CI loglarını ve eski tur detaylarını `ARCHIVE_LOG.md`'ye devret (diskte kalır, prompta girmez).

---

