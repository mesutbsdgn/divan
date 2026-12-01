# Divan karar defteri

Modeller ya da kaynaklar birbiriyle çeliştiğinde verilen KALICI kararlar. Bir konuyu yeniden açmadan önce `divan karar ara KONU` çalıştır; yeni kanıt yoksa kararı değiştirme. Ekleme: `divan karar ekle`. Bu dosya `kararlar.jsonl`'dan üretilir; elle düzenleme.

## K1 · Kişisel proje profillerinin konumu  (2026-12-01, kesin)

**Karar:** Depodan çıkarıldı: DIVAN_YAPILANDIRMA/profiller (varsayılan ~/.config/divan/profiller); depoda yalnız ORNEK*.sablon şablonları kalır. Başlatıcı TUR_PROFILLER'ı buna ayarlar.

**Gerekçe:** Profiller kişisel proje yollarını ve model tercihlerini içerir; başka Mac'e/Windows'a taşınan Divan'a gitmemeli (taşınabilirlik, kişisel veri). TUR_PROFILLER zaten destekliydi, maliyet düşük.

**Çelişen taraflar:** Opus 5.5: depoda kalsın (sade) · Gemini Neon: depodan çıkar

**Kanıt/doğrulama:** divan dongu liste profilleri yeni konumdan okur; doktor çıktısı taşıma öncesi/sonrası aynı (12 satır)

## K2 · tur-inceleyici-sec komutu  (2026-12-01, kesin)

**Karar:** Tutulur; profil klasörü olarak TUR_PROFILLER'a uyar (divan dongu inceleyici-sec).

**Gerekçe:** Sol B11 kanıtladı: eski sürüm seçili profil dizinini yok sayıyordu. Silmek işlevi kaybettirir, düzeltmek yeterli.

**Çelişen taraflar:** Gemini Neon: sil, 'divan dongu ikili' yeter · Opus/Sol: düzelt

**Kanıt/doğrulama:** modlar/dongu/scripts/tur-inceleyici-sec.sh KOKD/TUR_PROFILLER

## K3 · Gemini 4 Argon kullanılamıyor  (2026-12-01, gecici)

**Karar:** Antigravity model listesinde Argon yok; incelemede vekil Gemini 4 Neon kullanılır ve rapora yazılır. dagit zinciri Neon'a düşer.

**Gerekçe:** agy --model gemini-4-argon-high: 'not recognized'; kullanılabilir: Neon, Carbon, Hydrogen, Orchestrator(Neon/Carbon/Argon), Claude.

**Kanıt/doğrulama:** agy model listesi çıktısı (1 Ara 2026)

## K4 · Askeri/mevzuat içerik sağlayıcı kuralı  (2026-12-01, kesin)

**Karar:** Yalnız Claude, GPT ya da Gemini; DeepSeek/Qwen/GLM/Kimi hedef, model ve yedek adımları kapalı (rc=67).

**Gerekçe:** Kullanıcı kararı (15 Kas 2026, 1 Ara 2026'da Divan'a işlendi); Sol B4: yedek zinciri kuralı deliyordu.

**Kanıt/doğrulama:** modlar/dagit/tests/test_guvenlik_divan.py

## K5 · Sır taraması ve izin işareti  (2026-12-01, kesin)

**Karar:** Fail-closed (tarayıcı çalışamazsa rc=66); sevkten önce tam girdi (istem+harita) taranır; metindeki sir-tara:izin işareti modele giden istemde yok sayılır; DAGIT_ISTEM_KONTROL=0 yalnız uyarıları kapatır.

**Gerekçe:** Sol B1, B2, B3 kanıtlandı.

**Kanıt/doğrulama:** test_guvenlik_divan.py: rc65/rc66/harita testleri

## K6 · Eski adlar  (2026-12-01, kesin)

**Karar:** dagit/tur/tur-baslat/skill-koru/yonlendir komutları kaldırıldı; kullanıcıya görünen metinler divan komutlarına çevrildi. İSTİSNA: GitHub '/tur' yorum protokolü (dış sözleşme) ve projelere kopyalanan kapı kiti (kapilar/tur_kapilari.py; hash/sürüm kayması denetlenir) değişmez.

**Gerekçe:** Kullanıcı kararı (1 Ara 2026). Opus: tüm metinleri güncelle; risk: GitHub sözleşmesi ve kit sürüm kayması.

**Çelişen taraflar:** Opus 5.5 öneri 7 · Sol B16

## K7 · Doktorun duyarlılığı  (2026-12-01, kesin)

**Karar:** divan doktor tek giriş; HATA yalnız kullanılan bir işlevi bozan durumdur; eksik isteğe bağlı CLI bilgi, eksik bağlantı uyarıdır; her HATA/UYARI neden+çözümle gelir; proje kaynaklı durum --derin ile 'proje durumu' olarak raporlanır.

**Gerekçe:** Kullanıcı: hassaslıktan çok doğru sonuç. Üç model de doktorun yüzeysel olduğunda birleşti.

**Çelişen taraflar:** Opus/Neon/Sol: aynı yönde

## K8 · Çalışma durumu konumu  (2026-12-01, kesin)

**Karar:** Kod klasörüne yazılmaz: DIVAN_DURUM (varsayılan ~/.local/state/divan; Windows %LOCALAPPDATA%\divan). Eski konumlar (yonlendir, ~/.tur-paket, ~/Library/Logs/dagit-kayit, modlar/dagit/*.tsv) taşındı.

**Gerekçe:** git clean / yeniden klonlama durumu siler; Sol'un saatlik tavanı kayit.tsv'den hesaplanır (Opus öneri 6, Sol B17).

## K9 · Modeller arası çelişki çözümü  (2026-12-01, kesin)

**Karar:** Oy çokluğu kanıt değildir: önce divan karar ara, sonra deterministik doğrulama (grep/test), çözülemeyen kullanıcıya; sonuç deftere yazılır.

**Gerekçe:** Bu inceleme turunda Opus/Neon/Sol üç noktada ayrıştı; kararlar bu defterde duruyor.

## K10 · Dongu modu güvenlik kapısı  (2026-12-01, kesin)

**Karar:** icerik-kapi.py döngü başında ve her runner çağrısından önce askeri içerik runner/model kısıtını (rc=67) ve istem sır taramasını (rc=65/66, fail-closed) uygular; profil alanı TUR_ICERIK_SINIFI=askeri; PROJEA ve PROJEN profilleri işaretlendi.

**Gerekçe:** Kapı yalnız divan dagit'teydi; dongu runner'ları (openclaw/opencode, qwen modelleri) kuraldışı yoldu. PROJEN profilinin inceleyicisi qwen3.8-max idi ve kapı bunu yakaladı.
