## 1. Dosya Tabanlı Köprü (File-Based IPC) & Çakışmasız Adlandırma Standardı

Sohbet pencerelerine koca raporları ve promptları kopyalayıp yapıştırmak **YASAKTIR**. Bağlam şişmesini ve kota patlamasını önleyen, projeden projeye çakışmasız çalışan protokol şöyledir:

### A. Çakışmasız Semantik Adlandırma Sözleşmesi (Deterministic Namespace)
Her turun promptu ve raporu benzersiz, projenin kimliğini, fazını ve konusunu taşıyan bir adla diske yazılır; böylece turlar birbirinin üzerine yazmaz ve denetim izi (audit trail) korunur:
- **Tur Prompt Dosyası:** `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md`
  *(Örnek: `prompts/ORNEK_Faz2_Tur02_akilli_akislar.md`)*
- **Tur Rapor Dosyası:** `reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md`
  *(Örnek: `reports/ORNEK_Faz2_Tur02_raporu.md`)*
- **Aktif Köprü Pointer'ı (Opsiyonel Kolaylık):** Otomasyon betikleri ve CLI araçlarının sabit bir yoldan beslenebilmesi için en güncel prompt `prompts/ACTIVE_TURN.md`'ye, son rapor `reports/ACTIVE_REPORT.md`'ye de sembolik linklenir veya kopyalanır.
> [!WARNING]
> Prompt üretirken **hem** semantik adlı dosyaya **hem** `prompts/ACTIVE_TURN.md`'ye yaz.
> Yalnız birine yazarsan pointer geride kalır; Özellik 2 bunu bayat pointer kapısıyla yakalar
> ama Özellik 1'de sessizce yanlış turu koşarsın. Aynısı `reports/ACTIVE_REPORT.md` için geçerli.

- **`CURRENT_STATE.md`:** Sistemin yaşayan özet hafızası (maks 20 KB).
- **`ARCHIVE_LOG.md`:** Eski turların tarihçesi (disktedir, prompta girmez).

### B. Taze Oturum (Fresh Session / Zero Context Accumulation) Kuralı
1. Uygulayıcı ajan işi bitirir ve raporunu ilgili `reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md` dosyasına kaydeder.
2. İnceleyici araçta (Antigravity vb.) **HER TURDA YENİ BİR SOHBET (Fresh Session)** açılır. Eski sohbet geçmişi taşınmaz!
3. Kullanıcı inceleyiciye yalnızca şunu der:
   > *"Son rapor `reports/ORNEK_Faz2_Tur02_raporu.md` dosyasına yazıldı. `CURRENT_STATE.md`'yi güncelle ve sıradaki promptu hazırla."*
4. İnceleyici dosyaları arka planda okur (`view_file`), kasten bozmayı denetler, `CURRENT_STATE.md`'yi günceller ve yeni promptu semantik adıyla `prompts/{PROJE}_{FAZ}_Tur{NN+1}_{KONU}.md` dosyasına yazar.
5. Sohbet penceresine dev metinler dökülmez; sadece 1-2 paragraflık karar özeti yazılır.

### C. Satıcıdan Bağımsız (Vendor-Neutral) Ajan Çalıştırma Protokolü
Prompt ve rapor talimatlarında hiçbir YZ şirketi veya model adı (`claude`, `chatgpt`, `ollama` vb.) sabitlenmez (hardcoded yazılmaz). Tamamen araçtan bağımsız evrensel çalıştırma modelleri kullanılır:

* **1. Ortam Değişkeni / CLI Yürütücü Modeli (CLI Executor):**
  ```bash
  $AGENT_RUNNER -p "$(< prompts/ORNEK_Faz2_Tur02_akilli_akislar.md)"
  # veya genel wrapper:
  # run-agent prompts/ORNEK_Faz2_Tur02_akilli_akislar.md
  ```
* **2. Açık Oturum / İnteraktif Yönlendirme (Interactive Session - Önerilen):**
  Kullanıcı hangi ajanı (yerel CLI, IDE ajanı, bağımsız model, bulut orkestratörü) kullanıyorsa oturumuna yalnızca şu evrensel komutu iletir:
  > `"prompts/ORNEK_Faz2_Tur02_akilli_akislar.md dosyasını oku ve turu yürüt."`

---

