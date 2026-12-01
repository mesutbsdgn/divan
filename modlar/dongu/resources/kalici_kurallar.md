## 6. Kalıcı Kurallar (Gerçek Hatalardan ve Kota Patlamalarından Kazanıldı)

### A. Token Ekonomisi ve IPC Kuralları
- **Dosya üzerinden el sıkışma zorunludur:** Raporlar ve promptlar sohbete yapıştırılmaz; `reports/` ve `prompts/` dizinleri üzerinden taşınır.
- **Her turda taze sohbet (Fresh Session):** Canlı hafıza `CURRENT_STATE.md` dosyasında tutulduğu için inceleyici oturumu saatlerce açık bırakılmaz; her turda taze sohbet açılır.
- **Prompt Caching ihlal edilemez (Prefix Freeze):** Sabit kuralların sırasını veya başlığını turlar arasında milimetrik bile değiştirme. Dinamik içerik (SHA, işler) daima en altta kalır.
- **Push değil Pull mimarisi:** Prompt içine kod blokları veya ham grep kesitleri yapıştırma. Ajana dosya yolunu, sembolü ve beklenen arayüzü ver; gövdeyi kendisinin okumasını (`read_file` / tool) şart koş.
- **State (Durum) ve Log (Kayıt) birbirine karışamaz:** 512 KB'lık rapor birikmesi tasarım hatasıdır. Canlı durum `CURRENT_STATE.md` (max 20 KB), tarihçe `ARCHIVE_LOG.md`'de tutulur.
- **Log Sanitization (Ham log taşkını yasağı):** CI veya test hatası incelenirken ajana binlerce satırlık log boca edilmez. `scripts/sanitize_log.py` ile yalnızca ilgili `FAILURES:` / `AssertionError` bloğu (en fazla 50-100 satır) filtrelenerek verilir.
> 🔬 **Prefix'i kıran tek karakter (ölçülmüş vaka, 7 Eyl 2026 · Tur58–62).** Beş turun Blok A'sı da
> tam 2689 bayttı ama beş md5 de farklıydı; tek fark rapor yolundaki `Tur58`→`Tur62` idi. Beş turun
> tamamı cache'siz faturalandı. Aynı promptların Blok B'sinde ise "Sert Kabul Kriterleri" =
> "Kapsam Kilitleri" kopyası (492 B), "Bozma Özeti" = atomik işlerin özeti (183 B), "Hedef Dosyalar" =
> topoloji tekrarı (228 B), ondalıklı hipotezler (~1 KB) ve gömülü Python (~0,7 KB) vardı.
> Tur62 promptu düzeltilmiş şablonla yeniden yazıldığında Blok B **8.375 → 4.495 B (%46)** düştü ve
> hiçbir olgu kaybolmadı. Aşağıdaki dört kural bu ölçümden çıktı.

- **Tekrar yasağı (Zero-Duplication):** Blok B'de hiçbir olgu iki bölümde geçmez — dosya listesi,
  sayaçlar, bozma adımları, kabul kriterleri tek bölümde durur. Prompt üretmeden önce kendine sor:
  *bu cümle yukarıda başka bir başlık altında zaten var mı?*
- **Hipotezi formülle ver, sonuçla değil (Anti-Anchoring):** `~67.838,45 TL` yerine
  `Tur56 tabanı 65.544 + 1.810/gün × geçen gün`. Metin kısalır **ve** ajan kendi ölçümünü senin
  sayına demirlemez. Ölçüm saparsa sapma raporlanır, hipotez düzeltilmez. Ayrıca **değişmemesi
  beklenen** büyüklükleri ayrıca listele — değişirlerse turun manşeti odur.
- **Ölçüm betiği prompta gömülmez, depoda yaşar:** Prompt içine çok satırlı Python/SQL yapıştırmak
  Pull ilkesinin ihlalidir ve her tur yeniden faturalanır. Betik `tools/` altında kalıcı bir araç
  olur, prompt onu tek satırla çağırır (`tools/tur_olcum.py --kuyruk gm,sla`). Araç henüz yoksa,
  onu yazmak turun **birinci işidir** — ikinci turdan itibaren bedava gelir.
- **Aynı sayı dört belgeye elle yazılmaz:** Bir ölçüm kılavuz + CLAUDE.md + tur raporu + hafıza +
  dış raporlara kopyalanıyorsa, kopya sayısı kadar çıktı token ödenir. Sayı TEK makine-okunur
  kaynakta tutulur (`.olcum/*.json`); belgeler ya oradan üretilir ya da atıf verir. Nesir metin
  ölçümün **anlamını** taşır (*"doğrusal model üçüncü kez tuttu"*), rakamı değil.
- **Adım ufku granülaritesi (eski adı: "flash model granülaritesi"):** Sınır modelin adından değil,
  turdaki **ardışık adım sayısından** gelir. Uzun bağlamlı ajan çalışmalarında başarı oranı ~5. adımdan
  itibaren tekdüze düşüyor; kısa ufukta %40-50 olan oran uzun etkileşim geçmişine gömüldüğünde %10'un
  altına inebiliyor. Bu eğri her modelde var, ucuz modellerde daha dik. Bu yüzden atomik iş sayısı
  **§5'teki 2-3 sınırıyla zaten kapalıdır**; ayrıca bir "flash modeller için" istisnası tanımlanmaz.
  Ölçülen karşı örnek (8 Eyl 2026): `bailian-cli/qwen3.8-flash` üç işli bir turda (dosya yaz · komut
  çalıştır · rapor üret) üçünü de doğru yaptı, `wc -c`=34 ve çıktı=5 iddialarının ikisi de bağımsız
  doğrulandı, maliyet $0,0040. Model etiketine bakıp iş sayısı kısmak ölçümle desteklenmiyor.
- **Dosya Çekişmesi ve İcra Topolojisi (File Contention Anti-Pattern):** Bir turdaki atomik işler AYNI dosyalara (özellikle monolitik frontend veya çekirdek dosyalara) dokunuyorsa, uygulayıcı ajan bu işleri paralel alt-ajanlara salamaz (merge conflict, kod ezmesi ve churn üretir). Böyle durumlarda icra SERİ (sequential / single-thread) yürütülür; paralel alt-ajanlar yalnızca tamamlanan diff'i bağımsız boyutlardan sınamak için (Adversarial Verification) devreye sokulur. Promptta 'İcra Topolojisi' açıkça beyan edilmelidir.
- **Tek Dosyada Durum Yığılması (Single-File Blast Radius):** Tek bir monolitik dosyada (örn. `app.js`) birden fazla derin durum (state) yönetimi gerektiren özellik tek bir tura yığılamaz. Ya işler ayrık dosya sınırlarına göre dilimlenmeli (Backend vs Frontend vs YAML) ya da aynı dosyada çalışılıyorsa iş sayısı 1-2 ile sınırlandırılmalı ve sırayla yürütüleceği şart koşulmalıdır.

### B. Doğrulama ve Kanıt Kuralları
- **Ölçülmeden "doğrulandı" denmez.** Çıkarım ≠ ölçüm. Ölçülemeyen "ölçülmedi" diye raporlanır.
- **Tek koşu ölçüm değildir.** Paylaşılan duruma veya zamanlamaya dokunan paketler **3 ARDIŞIK KOŞUYLA** ölçülür.
- **Kararsızlığı kör avlama; veriyi yakala.** ~1/20 düşen testi aramak yerine tam çıktıyı dosyaya kaydetme (`> log 2>&1`) kuralı koy.
- **Yeni testin düşebildiği kanıtlanır (Kasten Bozma).** Kırmızıya dönmeyen koruma testi hiçbir şey kanıtlamaz. Yeni koruma eklendiğinde kasten bir ihlal üretilip testin yakaladığı ham logla rapora girer.
- **Kanıt kanalı çift yönlü olmalı.** Negatif kontrol daima ölçülür.
- **Davranış değişmeyen refactor'da ALTIN ÇIKTI (golden) kullan.** Değişiklikten önce çıktı sabit girdiyle yakalanır, dosyaya yazılır, commit'lenir; sonra bayt bayt karşılaştırılır.
- **Devralınan ihlaller mandal (ratchet) listesinde tutulur.** Düzeltilmeyen ihlaller kalıcı bir testte adlandırılmış katı listede toplanır (liste uzayamaz).
- **Paylaşılan durumda sahiplik yazılır.** Paralel koşan testler hangi kayda dokunacağını kod içinde ilan eder.
- **Kaynak sınırları test tasarımından ÖNCE ölçülür.** Hız sınırı, oturum kapasitesi baştan prompta yazılır.
- **Sayım değiştiren değişiklikte tüm iddialar taranır.** Öğe eklendiğinde sayaçlar (`toHaveLength` vb.) aynı adımda güncellenir.
- **Ölçüm ortamının kendisi ölçülür.** Test toplayıcının dosya sayısı ve servislerin ayakta oluşu doğrulanır.
- **Çürütülen teşhis silinmez** — "ilk teşhis şuydu, ölçüm şunu gösterdi" biçiminde kayıtta kalır.
- **Metin taramaları büyük/küçük harf duyarsız (-i) + bağımsız ikinci araçla.**
- **Zaman bütçesi her promptta; tam test paketi turda en fazla bir kez.**
- **Commit mesajı dosyadan (`git commit -F`); mesaj düzeltmek için ASLA `git stash`.**
- **Devralınan sayılara güvenme.** Test sayıları her turun başında yeniden ölçülür.
- **Ham çıktı rapora girer** (redakte edilerek ve filtrelenerek).
- **Sırlar asla argv/ortam değişkenine girmez.**
- **Mimari sınırlar her turda taranır.**
- **Kullanıcı kararı ajana devredilmez.** Ajan seçenek üretir, kullanıcı seçer, karar prompta bağlayıcı girer.
- **Geri alınabilirlik:** Sistem durumunu değiştiren her ölçüm aynı turda geri alınır ve doğrulanır.
- **Sapma gizlenmez.** Ajanın kendi hatasını bildirmesi ödüllendirilir; gizlenen hata turu reddettirir.

- **Prompt teslim bütünlüğü (tur-promptu'ndan devralındı).** Uzun prompt taşınırken kesilebilir. Promptu kısa tut; ilk satırda bölüm sayısını yaz, son satıra kapanış işareti koy ve ajana "bir bölüm eksikse İŞE BAŞLAMADAN bildir" de. Ajan eksik metin bildirirse bu SAPMA değil, teslim hatasıdır: kayda geç ve sonraki promptu kısalt. (Dosya köprüsünde bu risk azalır; elle yapıştırma biçiminde (Biçim 1) geçerlidir.)
- **Kendi ölçüm ortamını profille (tur-promptu'ndan devralındı).** İnceleyici, doğrulama araçlarının neyi çalıştırıp neyi çalıştıramadığını turun BAŞINDA belirler (bağımlılık mimarisi, ağ, ayakta olmayan servis). Ölçemediği iddiayı ve nedenini her raporda açıkça yazar; sessizce atlamaz.

### B2. Kabul Kapısı Ölçüm Hijyeni (özet — ayrıntı: `resources/kabul_kapisi_olcum_hijyeni.md`)
- **Yükü ölç, kirli koşumdan hüküm çıkarma.** Tam süitten önce `uptime; sysctl -n hw.ncpu`; yük/çekirdek yakınsa koşum "kirli" etiketlenir (~6x yavaşlama, Chrome'lu e2e geçici düşer). Düşeni tek başına koş: geçiyorsa "yük-duyarlı e2e"dir, kod regresyonu değil. Kirli ölçümle `bitti` mührü yazılmaz.
- **Yeşil ≠ ölçüldü.** Test ADI/SAYISI iddiayı karşılamıyorsa gövdeyi oku: yalnız sınıf/prop assert'i layout ölçmez. Mutation logunun test sayısını diskteki final sayıyla çapraz denetle; ADLARI diskle `diff` et.
- **Çıkış kodunu boru hattından okuma** (`araç | tail; echo $?` son halkayı verir). Gizlilik maddesinde yasaklı-anahtar listesine değil kanarya kaydına güven.
- **Köprü modunda doğrulama ssh hedefindedir**, local `git cat-file` bulgusu eksik iş sayılmaz; mutasyon yalnız geri-alınabilirse (temiz git dosyası) tekrarlanır.
- **Mühür:** `.tur-faz-sonuc` yokluğu "yazılmadı" kanıtı değildir (betik tüketir); roadmap `## [x]` + `- bitti:` satırına bak. `- kabul:` satırı tek bağlayıcı kapıdır. Rapor FAZ_ID'si prompttaki ile farklıysa sapmayı mühre ve ACIK_SORUNLAR'a yaz.

### C. Proje İzolasyonu & Çapraz Sızıntı Önleme (Anti-Leakage)
- **Mutlak Proje Sınırı (Zero Cross-Project Leakage):** İnceleyici ve uygulayıcı ajanlar, üzerinde çalışılan AKTİF proje dışındaki hiçbir projenin adını, dizinini, veritabanını veya mimari terimlerini aktif projenin bağlamına dahil edemez.
- **`profiller/` Dizin İzolasyonu:** `profiller/` dizininde kayıtlı diğer projelere ait `.env` dosyaları genel taramalarla veya toplu listelemeyle belleğe ALINMAZ. Her turda yalnızca çalıştırılan projenin kendi profili okunur.
- **Kılavuz ve Şablon Temizliği:** Kılavuzlarda, örnek dosyalarda ve şablonlarda ASLA gerçek kullanıcı projelerinin adları kullanılamaz; daima evrensel yer tutucular (`ORNEK_PROJE`, `PROJE_A`, `PROJE_B`, `{PROJE}`) kullanılır.
- **Çapraz Sızıntı Taraması (Leakage Guard Check):** İnceleyici ajan her tur promptu (`prompts/`) veya durum raporu (`CURRENT_STATE.md`) oluşturduktan sonra metni kontrol eder. Eğer metinde aktif proje harici yabancı bir proje ismi veya dosya yolu tespit edilirse, dosya diske yazılmadan önce derhal temizlenir.

### D. Gözetimsiz Koşum Kuralları (9 Eyl 2026 gecesi · 3 proje · 30 tur · ölçüldü)

Bu tarihli bölümün D1–D15 kuralları aynen geçerlidir; gözetimsiz koşumda ve incelemede uygulanır.
Tam kurallar ve ölçüm dayanakları: [Gözetimsiz Koşum Kuralları](resources/gozetimsiz_dersler.md).

### E. 17 Eyl 2026 — Gözetimsiz Uygulayıcı Dersleri (dört proje · bir hafta · ölçüldü)

Bu tarihli bölümün E1–E11 dersleri ve sürüm daraltmaları aynen geçerlidir.
Uygulayıcı işi ve kapı incelemesinde [Gözetimsiz Uygulayıcı Derslerini](resources/uygulayici_dersleri.md) oku.

