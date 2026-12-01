## 3. Proje Profili & Bağlam Bütçesi

İskelet evrenseldir; projeye özgü tüm kurallar **PROFİLDEN** gelir. Sırayla ara:
Proje kökündeki hafıza dosyaları (`CLAUDE.md` / `MEMORY.md` / `CURRENT_STATE.md` / proje notları) → konuşma geçmişi → yoksa kullanıcıya BİR KEZ sor ve profil oluşturmayı öner.

Profilde olması gerekenler:
- **Çalışma dizini ve dal:** (Repo yolu, branch, worktree izinleri)
- **Token & Bağlam Tavanı:** Türkçe metinde ~2,5 karakter = 1 token. Tavan **Blok B için ≤ 6 KB
  (~2.400 token)**; Blok A bunun dışındadır çünkü dondurulduğunda faturalanmaz. Toplam prompt
  (A+B) **9 KB'ı aşamaz**. Eski "3.500 token / ~15 KB" ifadesi kendi içinde tutarsızdı (15 KB
  Türkçe ≈ 6.000 token) ve gevşekliğe yol açıyordu; ölçülen gerçek 11 KB'lık promptlardı.
- **State vs. Log Ayrımı:** Yaşayan sistem durumu (`CURRENT_STATE.md`) ile geçmiş turların detayları (`ARCHIVE_LOG.md`) profilde ayrı tanımlanır.
- **Mutlak Yasaklar:** (Deploy yok, doğrudan main'e push yok, şu dosyalara dokunma, mimari sabitleri koru vb.)
- **Gizlilik & Sır Kuralları:** Parolalar, tokenlar argv veya loglarda geçemez; gerçek müşteri verisi redakte edilir.
- **Mimari Sınırlar:** Hangi katman neyi bilmez ve bunlar `git diff` ile nasıl taranır?
- **Test ve CI Kuralları:** Tam test komutu, CI nöbetçi kuralları, bilinen kırılgan testler.
- **Kaynak Sınırları:** Hız sınırları, eşzamanlılık kapasitesi, paylaşılan veritabanı.
- **Paylaşılan Durum Sahipliği:** Paralel koşan testlerin çakışmaması için veri anahtarı sahiplikleri.
- **Commit Formatı:** Projeye özgü commit kuralı.

---

