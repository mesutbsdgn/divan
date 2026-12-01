# Divan · dongu modu (loop) — çok ajanlı geliştirme döngüsü

> Bu belge Divan'ın bir MOD belgesidir (bağımsız skill değildir). Ajanlar önce kökteki `SKILL.md`'yi okur.

Hızlı bakış: [README.md](README.md) · Sürüm: **5.43.2**.
İnceleyici kod yazmaz; bağımsız doğrular, durumu sıkıştırır, prompt yazar.
İnceleyici çıktısı `reports/INCELEME_TurNN.md`; `reports/*_raporu.md` ve
`reports/ACTIVE_REPORT.md` uygulayıcıya ayrılır. Görev izinleri ve sürücü mutasyon mührü:
[Çağrı ve kurulum](resources/cagri_ve_kurulum.md), ayrıca README.md.
Kaynak içi yollar skill köküne göredir.

## Hangi biçimde hangi dosyayı oku

| Biçim / iş | Gereken kaynak |
|---|---|
| **Biçim 1 — elle:** rapor / sonraki prompt | [Rapor incelemesi](resources/rapor_incelemesi.md), [kalıcı kurallar](resources/kalici_kurallar.md); yeni promptta [şablon](resources/prompt_template.md) |
| **Biçim 2 — otomatik:** kur / çalıştır / teşhis | [Otomatik döngü](resources/otomatik_dongu.md); rol seçiminde [adaptörler](resources/roller_ve_adaptorler.md), koşmadan [sağlık denetimi](resources/saglik_denetimi.md) |
| İlk köprü / durum sıkıştırma | [Dosya köprüsü](resources/dosya_koprusu.md); durum kurulurken [durum şablonu](resources/state_manifest_template.md) |

## Nasıl çağrılır

**Biçim 1:** Ajana bu dosyayı göster: “Son raporu doğrula, `CURRENT_STATE.md` ve
`ACIK_SORUNLAR.md`'yi güncelle, sıradaki promptu hazırla.” Dosya erişimi yoksa çekirdeği
ve gerekli kaynakları aktar. Prompt hem semantik adıyla hem `prompts/ACTIVE_TURN.md`'ye yazılır.
**Biçim 2:** Komutu ajanın kabuğunda çalıştır; sohbete niyet yazmak döngüyü başlatmaz.
Önce `divan dongu liste`, sonra `divan dongu baslat ORNEK_PROJE 1` ile tek tur dene; `divan dongu dur PROJE` ile durdur.
Tam çağrılar, görev modu, izin ve kurulum: [Çağrı ve kurulum](resources/cagri_ve_kurulum.md).

### Hızlı komut tablosu — tek giriş `tur`

| Komut | Ne yapar |
|---|---|
| `divan dongu liste` | Tanımlı projeler ve hazırlık durumu |
| `divan dongu kur PROJE` | Worktree ve köprü kurar |
| `divan dongu baslat PROJE [tur]` | Tavanlı döngü başlatır |
| `divan dongu gorev PROJE\|--dizin DİZİN "görev" [--kabul "KOMUT"] [--kuru]` | Tek fazlı görev ve bağımsız HEAD kabul mührü; ayrıntı README.md |
| `divan dongu faz PROJE 4` | Defterden dört fazı hedefler (§1b) |
| `divan dongu devral PROJE` | Elle işi devralır, işaretçiyi hizalar; `baslat/faz` gerekirse kendisi çağırır |
| `divan dongu dur PROJE` | Temiz durdurur |
| `divan dongu yol PROJE` | Defter durumu |
| `divan dongu harita PROJE isaretle F03 --kanit "…"` | Fazı kanıtla işaretler |
| `divan dongu nobetci PROJE --tur 15` | Durma sebebine bakarak sürdürür (§1e) |
| `divan dongu paket PROJE` | Nöbetçiyle arka plan paketi ve ajansız kapanış kontrolü; `--goster/--durum/--kontrol` |
| `divan dongu dogrula PROJE [--ornek N]` | Kapanmış faz kapılarını yeniden ölçer |
| `divan dongu sinav` | Sahte projede kritik yolları sınar |
| `divan dongu doktor --ozet` / `divan dongu tani [PROJE…]` | Sağlık denetimi (§1c) |
| `divan dongu ikili [PROJE [UYG INC] [--uygula]]` | Model/motor uygunluğunu denetler, seçer; `--envanter` |
| `divan dongu github PROJE kur\|durum\|komut\|bekci [--arka\|--durdur]` | Faz dalı, PR, ölçüm, Issue yönetimi (§1h) |

Yollar `TUR_BECERI_KOK` ile çözülür; `TUR_SKILL` eski girişlerin uyumluluğudur.
Profiller güvenilir yerel kabuk kodudur; izin uyarısı yalıtım sağlamaz. Kombinasyonu
elle profil yazarak değil `divan dongu ikili` ile seç. Tüm bayraklar ve kök/profil sözleşmesi:
[Çağrı ve kurulum](resources/cagri_ve_kurulum.md).

## 0. Mimari Roller & Araçtan Bağımsızlık (Tool-Agnostic Topology)

Uygulayıcı işi yapar, raporlar; inceleyici ölçer ve sonraki promptu yazar.
Dosya protokolü araçtan bağımsızdır. Tam sözleşme ve mimari:
[Roller ve adaptörler](resources/roller_ve_adaptorler.md).

## 0b. Ortak Skill — Hangi Uygulama Hangi Rolü Üstlenebilir

Biçim 1 Markdown okuyabilen her araçta çalışır. Biçim 2'de inceleyici dosya yazmalıdır;
yalnız metin döndüren arayüz insan köprüsü ister. Adaptör/çıkış kodları, OpenClaw ortamı
ve model/efor seçimi: [Ortak skill](resources/roller_ve_adaptorler.md).

## 1. Dosya Tabanlı Köprü (File-Based IPC) & Çakışmasız Adlandırma Standardı

Prompt: `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md`; rapor: `reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md`.
İkisini de aktif pointer'ına yaz; tek kopya bayat işaretçi bırakır. Her tur taze oturum aç.
`CURRENT_STATE.md` en fazla 20 KB; tarihçe `ARCHIVE_LOG.md`'dedir.
Adlandırma ve el sıkışma: [Dosya köprüsü](resources/dosya_koprusu.md).

## 1b. Yol Haritası — Sürecin Tek Gerçek Kaynağı (Süreklilik Defteri)

`YOL_HARITASI.md` bütün işi taşır; yoksa döngü eski biçimde çalışır. Defteri `grep -A` /
`sed -n` ile tarama; `yol-haritasi.py goster/sonraki` kullan. İnceleyici deftere elle yazmaz;
`FAZ_ID` ve `.tur-faz-sonuc` kararını sürücü işler. Biçim, bağımlılık, arşiv ve mühür:
[Yol haritası](resources/yol_haritasi.md).

## 1b+. Yol Haritasını Araştırmayla Genişletme — `divan dongu arastir`

Yeni faz eklemeden önce `ARASTIRMA.md` ve [araştırma akışını](resources/arastirma_akisi.md) oku.
Araştırmacı/plancı deftere yazmaz; aday dosyası `arastirma-birlestir.py` kapısından geçer.
`amac`, ölçülebilir `kabul`, gerçek `kaynak` gerekir; canlı/arşiv başlıklarını tekrarlama.
Kilit ve koşan döngü kapıları aşılmadan araştırma başlamaz.

## 1c. Sağlık Denetimi — Koşmadan Önce Bak

`divan dongu doktor --ozet` / `divan dongu tani` salt-okunurdur; `baslat` da sağlık denetimini çağırır.
Koşmadan işaretçi, dal, rol, yol ve çakışma bulgularını incele. Koşum içi eşikler ve onarım:
[Sağlık denetimi](resources/saglik_denetimi.md).

## 1d. Proje Kartı — Projenin İçinde Duran Kullanım Kılavuzu

`divan dongu kart PROJE --uygula` kullanım kartını ve ajan işaretçilerini üretir; kart elle düzenlenmez.
Profil/defter taşınırsa yeniden üret; `divan dongu brief PROJE` oturum görevini verir.
Üretim ve bayatlık kuralları: [Proje kartı](resources/proje_karti.md).

## 1e. Nöbetçi — Gözetimsiz Koşuda Döngüyü Ayakta Tutar

Gözetimsiz koşuda yeniden başlatma sebepleri, onarım tavanı ve oturum bütçeleri bu bölümün kurallarıdır.
Bu komutu kullanmadan veya teşhis etmeden önce [Nöbetçi kurallarını](resources/nobetci.md) oku.

## 1f. Model Kombinasyonu — Hangi Rol Hangi Modelde

İki rolü ayrı seç; inceleyici dosya yazmalı, kabulü bağımsız ölçmelidir.
Geçmiş model/erişim ölçümleri ve uyarılar:
[Model kombinasyonu](resources/model_kombinasyonu.md).

## 1f+. Güvenlik Kapısı — askeri içerik ve sır (Divan 0.2.1)
`scripts/icerik-kapi.py`, döngü başlarken ve **her model çağrısından önce** (uygulayıcı, inceleyici, araştırma) çalışır; `divan dagit` ile aynı kural:
- **Askeri/mevzuat içerik yalnız Claude, GPT ya da Gemini ile işlenir.** Sınıf: profilde `TUR_ICERIK_SINIFI="askeri"`, proje kökünde/üstünde `.divan-icerik` (ilk satır `askeri`), `DAGIT_ICERIK=askeri` ya da istemdeki askeri terimler (herhangi biri yeter; "normal" beyanı ezemez). Askeri sınıfta OpenCode/OpenClaw runner'ları, tanınmayan runner'lar ve `TUR_*MODEL*` değişkenlerindeki DeepSeek/Qwen/GLM/Kimi/MiniMax adları **rc=67** ile döngüyü başlamadan durdurur.
- **İstemde sır varsa model çağrılmaz:** API anahtarı/parola/belirteç rc=65 (hiçbir ayarla aşılamaz); tarayıcı/sınıflandırıcı çalışamazsa rc=66 (fail-closed). Değerler yazdırılmaz.

## 1g. Kapı Kiti — Ezilme · Bağsız Modül · Beyan · Kilit (5.29.0)

Ezilme, bağsız modül, beyan, kapsam ve kilit hükümleri bütün projelere aynı kapılarla uygulanır.
Kapı kurarken veya bulgu değerlendirirken [Kapı Kiti bölümünü](resources/kapi_kiti.md) oku.

## 1h. GitHub Kipi — Döngü Mac'te Koşar, İşini GitHub Düzeninde Yapar (5.36.0)

GitHub kipi faz dalı, PR, ölçüm ve Issue üzerinden yönetim sağlar; varsayılan kapalıdır.
Bu kipi kullanmadan önce [GitHub Kipi bölümünü](resources/github_kipi.md) oku.

## 2. Kademeli Yükleme (Progressive Disclosure) Mimarisi

Çekirdek ortak sözleşmedir; kaynakları yalnız ilgili işte, ayrı ayrı aç.
Yeni promptta şablon, durum sıkıştırırken durum şablonu, otomatik koşuda döngü kaynağı gerekir.
Katmanların tam görev ve yükleme kuralları: [Kademeli yükleme](resources/kademeli_yukleme.md).

## 3. Proje Profili & Bağlam Bütçesi

Proje kuralları profilden gelir: önce proje hafızası, sonra konuşma; eksikse bir kez sor.
Blok B **≤ 6 KB**, toplam A+B **≤ 9 KB**; durum ve tarihçe ayrıdır, sırlar redakte edilir.
Profil alanları, sınırlar ve bütçe sözleşmesi: [Proje profili](resources/proje_profili.md).

## 4. Rapor İncelemesi & Durum Sıkıştırma (Compaction)

Kritik iddiaları kendin ölç; çıkarımı PASS sayma, erişilemeyeni ve nedenini açıkça yaz.
Gömülü bulguyu çıkar, sapmayı değerlendir, kullanıcı kararını ayır; ölçümlü karar ver.
Durum `CURRENT_STATE.md`'ye, ham tarihçe `ARCHIVE_LOG.md`'ye gider. Sıralı yedi adım:
[Rapor incelemesi](resources/rapor_incelemesi.md).

## 5. Prompt Anatomisi (Prompt Caching & Prefix Freeze Sırası)

> [!CRITICAL]
> **PROMPT CACHING (PREFIX FREEZE) İLKESİ:**
> LLM API'lerinde (Alibaba, Anthropic, DeepSeek) KV-Cache girdi metninin **başından (prefix)** eşleştiği sürece %80-90 kota indirimi sağlar.
> Bu nedenle **Sabit Kısıtlar ve Anayasa en başta (Blok A)**, **Dinamik Değişen Görevler en sonda (Blok B)** yer almak ZORUNDADIR.

Prompt TEK bir kod bloğu olarak üretilir ve doğrudan semantik adıyla `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md` (ve otomasyon kolaylığı için `prompts/ACTIVE_TURN.md`) dosyasına yazılır:

### BLOK A: DONDURULMUŞ PREFIX (Statik — Turlar Arasında Harfi Harfine Aynı)

> [!IMPORTANT]
> **5.34.0 — Blok A'yı model değil sürücü yerleştirir.** Profil dizininde `<PROJE>.blok-a.md`
> varsa (ya da `TUR_BLOKA_DOSYASI` verilmişse) döngü ve `divan dongu devral`, inceleyici promptu yazdıktan
> hemen sonra `scripts/blok-a-sabitle.py` ile Blok A'yı o dosyadan geri koyar: `ACTIVE_TURN.md` ve
> ona bayt bayt eşit adlı prompt birlikte düzeltilir, Blok B'ye dokunulmaz, kayma günlüğe
> `⚠ Blok A: inceleyici kaydırdı → sürücü geri yükledi` diye düşer. Niçin: 19 Eyl 2026 PROJEF'te
> bir günde üç kayma, üç biçim (fazla boş satır · yazım bozulması · eski sürüme dönüş); "bayt bayt
> kopyala" kuralı yazılıydı ve durdurmadı. Bilinçli yükseltme artık **insanın** işidir: donmuş
> dosyayı güncelle (ve anayasadaki md5'i). Geçmiş bir promptu düzeltmek için:
> `blok-a-sabitle.py --donmus profiller/<PROJE>.blok-a.md prompts/<dosya>.md`
1. **Sistem Anayasası & Mutlak Kısıtlar:** Profildeki değişmezler, proje sabitleri koruması, CI nöbetçileri, kasten bozma ilkesi.
2. **Standart Rapor Formatı:** Gerçek test sayıları, commit SHA'ları, kasten bozma kanıtı, sapmalar, ölçülmeyenler, süre. Raporun **`reports/ACTIVE_REPORT.md`** dosyasına ve **Blok B §1'de adı verilen** kalıcı rapor dosyasına yazılacağı şartı.
   > 🔴 Blok A'da tur numarası GEÇMEZ — `{NN}` içeren bir yol buraya yazılırsa prefix cache o satırdan itibaren çöker (ölçülmüş vaka: §6A "Prefix'i kıran tek karakter").
3. **Dur-ve-Bildir Protokolü:** Yol ayrımı, kural ihlali zorunluluğu, bütçe aşımı veya güvenlik sürprizinde anında durma kuralı.

> **Blok A'da bulunamayacaklar (prefix'i kıran her şey):** tur numarası · commit SHA · tarih · sayaç
> değerleri · tura özgü dosya adı. Bunların tamamı Blok B'ye aittir.
>
> ⚠️ **SAYI ≠ SAYI — sözleşme sayısını ölçüm sayısından ayır.** Blok A'da bazı sayılar MEŞRUDUR,
> bazıları prefix'i kırar. Ayıran şey büyüklük değil, **kimin değiştirdiğidir**:
> - ✅ **Sözleşme sayısı** — değişmesi için insanın karar vermesi gerekir; değiştiği gün zaten
>   yeni bir Blok A sürümüdür: `max_concurrent=4` · `timeout=900s` · `UID 1000` · `#39ff14` · eşik değerleri.
> - 🔴 **Ölçüm sayısı** — iş ilerledikçe kendiliğinden değişir: test sayısı · **nöbetçi sayısı** ·
>   API ucu sayısı · ekran sayısı · kapı N/N oranları. Bunlar Blok B §5'e (sayaçların tek yeri) aittir.
>
> **Tek soruluk test:** *"Bu sayı, kimse bilerek karar vermeden, normal geliştirme sırasında
> değişebilir mi?"* Cevap evet ise Blok A'ya giremez.
>
> 🔬 **Gerçek vaka (PROJED Tur68).** Prompt her ölçüde kusursuzdu — 6.667 B toplam, 4.186 B Blok B,
> tur numarası yok, altı bölüm, pointer taze. Ama Blok A madde 4 şöyleydi:
> *"CI pipeline'ındaki **6 JS nöbetçisi** (`web_panel`, `guard_ui`, `infographic`, `topo`, `pipeline`,
> `i18n_parity_check`) ... temiz olmak zorundadır."* Hem sayı hem altı adlık liste ölçümdür: 7. nöbetçi
> eklendiği gün Blok A değişir ve prefix o satırdan itibaren kırılır — tam olarak tur numarasının
> yaptığı şey. Doğrusu: *"CI pipeline'ındaki JS nöbetçilerinin tamamı ve Python testleri temiz olmak
> zorundadır"*; sayı ve liste Blok B §5'te yaşar. Blok A'yı değiştirmen gerekiyorsa
> bu bilinçli bir "Blok A sürüm yükseltmesi"dir: gerekçesi rapora yazılır, sonraki tüm turlar yeni
> metni bayt bayt aynen kullanır. Kendini denetle: yeni promptun Blok A'sının md5'i bir öncekiyle
> aynı olmalıdır:
>
> ```
> awk '/^=== BLOK B/{exit} {print}' prompts/ACTIVE_TURN.md | md5
> ```
>
> İki tuzak: (1) `^` ankorunu düşürme — `=== BLOK B` dizesi Blok A'nın bütünlük maddesinde de
> tırnak içinde geçer, ankorsuz arama yanlış yerden böler. (2) Yöntemi turlar arasında sabit tut —
> `$(...)` komut ikamesi son satırsonunu kırptığı için farklı md5 üretir; hep aynı boruyu kullan.

### BLOK B: DİNAMİK SUFFIX (Tura Özgü — Değişen Kısım)
Blok B **altı bölümdür**; her bilgi yalnız BİR bölümde durur.

4. **§1 Kimlik + Amaç:** Tur ID, **bu turun rapor dosya adı**, prompt dosyası, turun NE yapıp ne yapmayacağı (tek cümle), topoloji (SERİ / PARALEL-GÜVENLİ) ve başlangıç durumu (dizin · dal · HEAD SHA · geçen/düşen/atlanan) — hepsi tek blokta.
5. **§2 Hedef Dosyalar + Devralınan Durum (Pull):** Kod blokları yapıştırılmaz; dosya yolu + o turdaki rolü (okunur/değiştirilir/çalıştırılır) tablosu, ardından `CURRENT_STATE.md`'den devralınan 1-2 cümlelik bağlam. *Dosya listesi başka hiçbir bölümde tekrarlanmaz.*
6. **§3 Kesin Sınırlar:** Ne YAPILMAYACAK + gizlilik kuralının bu tura özgü karşılığı + beklenen değerlerin **formülü** (sonucu değil).
7. **§4 Atomik İşler (en fazla 2-3):** Her birinin KANITI ve kırmızı-önce (kasten bozma) adımı. *Bozma adımlarının ayrı bir "özet" bölümü YOKTUR.*
8. **§5 Sert Kabul Kriterleri ve Sayaçlar:** Sayaçların ve nöbetçi hedeflerinin **tek kaynağı**. *§3'te tekrarlanmaz.*
9. **§6 Zaman Bütçesi ve Kapanış:** Süre, tam test paketi (en fazla 1 kez, sonda), commit formatı, kapanış mührü (`=== TUR PROMPTU SONU ===`).

---

§5 özeti: sabit Blok A başta, altı bölümlü dinamik Blok B sonda; sayaçlar yalnız B §5'tedir.
Yeni promptta [tam şablonu](resources/prompt_template.md) oku; yukarıdaki Blok A hükümleri aynen korunur.

## 6. Kalıcı Kurallar (Gerçek Hatalardan ve Kota Patlamalarından Kazanıldı)

Aşağıdaki sekiz kritik kural her tur uygulanır. Diğer kurallar da bağlayıcıdır;
inceleme ve prompt üretiminde [tam kalıcı kuralları](resources/kalici_kurallar.md) oku.

### A. Token Ekonomisi ve IPC Kuralları

- **Dosya üzerinden el sıkışma zorunludur:** Raporlar ve promptlar sohbete yapıştırılmaz; `reports/` ve `prompts/` dizinleri üzerinden taşınır.
- **Her turda taze sohbet (Fresh Session):** Canlı hafıza `CURRENT_STATE.md` dosyasında tutulduğu için inceleyici oturumu saatlerce açık bırakılmaz; her turda taze sohbet açılır.
- **Prompt Caching ihlal edilemez (Prefix Freeze):** Sabit kuralların sırasını veya başlığını turlar arasında milimetrik bile değiştirme. Dinamik içerik (SHA, işler) daima en altta kalır.
- **Push değil Pull mimarisi:** Prompt içine kod blokları veya ham grep kesitleri yapıştırma. Ajana dosya yolunu, sembolü ve beklenen arayüzü ver; gövdeyi kendisinin okumasını (`read_file` / tool) şart koş.

### B. Doğrulama ve Kanıt Kuralları

- **Ölçülmeden "doğrulandı" denmez.** Çıkarım ≠ ölçüm. Ölçülemeyen "ölçülmedi" diye raporlanır.
- **Yeni testin düşebildiği kanıtlanır (Kasten Bozma).** Kırmızıya dönmeyen koruma testi hiçbir şey kanıtlamaz. Yeni koruma eklendiğinde kasten bir ihlal üretilip testin yakaladığı ham logla rapora girer.
- **Zaman bütçesi her promptta; tam test paketi turda en fazla bir kez.**
- **Sırlar asla argv/ortam değişkenine girmez.**

Negatif kontrol, geri alma, kaynak sınırları ve diğer kanıt hükümleri:
[Doğrulama ve kanıt](resources/kalici_kurallar.md).

### B2. Kabul Kapısı Ölçüm Hijyeni (özet — ayrıntı: `resources/kabul_kapisi_olcum_hijyeni.md`)

Yükü ve testin gerçekten neyi ölçtüğünü denetle; son boru komutunu araç çıkışı sanma.
Kabul ölçmeden [ölçüm hijyenini](resources/kabul_kapisi_olcum_hijyeni.md) ve
[özgün B2 maddelerini](resources/kalici_kurallar.md) oku.

### C. Proje İzolasyonu & Çapraz Sızıntı Önleme (Anti-Leakage)

Yalnız aktif proje bağlamını/profilini kullan; diğer `.env` dosyalarını topluca okuma.
Yabancı proje adı/yolu bırakma, örneklerde yer tutucu kullan. Tam izolasyon ve sızıntı taraması:
[Kalıcı kurallar C](resources/kalici_kurallar.md).

### D. Gözetimsiz Koşum Kuralları (9 Eyl 2026 gecesi · 3 proje · 30 tur · ölçüldü)

D1–D15 aynen geçerlidir; gözetimsiz koşumda ve incelemede
[Gözetimsiz Koşum Kurallarını](resources/gozetimsiz_dersler.md) oku.

### E. 17 Eyl 2026 — Gözetimsiz Uygulayıcı Dersleri (dört proje · bir hafta · ölçüldü)

E1–E11 dersleri ve sürüm daraltmaları aynen geçerlidir; uygulayıcı işi/kapı incelemesinde
[Gözetimsiz Uygulayıcı Derslerini](resources/uygulayici_dersleri.md) oku.

## 7. Ton ve Biçim

- Prompt, uygulayıcı ajanın dilinde ve emir kipinde yazılır; belirsiz istek yok.
- İnceleme çıktısı doğrudan semantik adıyla `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md` ve aktif pointer `prompts/ACTIVE_TURN.md` dosyasına yazılır.
- Kullanıcıya verilen mesajda çalıştırma yönlendirmesi daima şu formatta verilir:
  > `"prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md dosyasını oku ve turu yürüt."`
- **Prompt Token Boyutunu Bildir:** Ürettiğin her promptun yaklaşık token boyutunu belirt (Örn: `Prompt boyutu: ~1.850 token — Prefix Cache uyumlu`).
- `CURRENT_STATE.md` dosyasını her turda güncel tut.

---

# ÖZELLİK 2 — Gözetimsiz Otomatik Döngü (Unattended Loop)

> **Bu bölüm Katman 3'e taşındı:** `resources/otomatik_dongu.md` (~10 KB).
> Roller ve adaptörler · proje profilleri ile çalıştırma · durdurma kapıları (bayat pointer,
> JSON kullanım ölçümü) · açık sorun defteri · adım sayısının karesi maliyet modeli ·
> mutlak güvenlik kuralları · süreci yönetme — hepsi orada.
>
> **Ne zaman aç:** kullanıcı otomatik/gözetimsiz döngü kurmak, `tur-dongu.sh` koşturmak,
> bir profil (`profiller/*.env`) ayarlamak veya koşan bir döngüyü durdurmak/teşhis etmek istiyorsa.
> **Ne zaman AÇMA:** kullanıcı bir tur raporu yapıştırıp sonraki promptu istiyorsa (elle biçim) —
> o akışın ihtiyacı olan her şey yukarıdaki §0–§7'dedir. Bu ayrım skill'in kendi Kademeli Yükleme
> ilkesinin (§2) kendisine uygulanmasıdır: elle biçimde 10 KB boşuna okunuyordu.
