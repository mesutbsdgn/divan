# tur — Künye

**Sürüm 5.43.2** · 18 Ekim 2026

> Bu dosya **künyedir, talimat değildir.** `SKILL.md` ondan söz etmez; hiçbir ajan bunu
> otomatik okumaz ve bağlama girmez. Amacı tek bir soruya cevap vermek: *bu skill kim
> tarafından, ne için yazıldı ve elimdeki kopya hangi sürüm?*
> Skill'in nasıl kullanılacağı `SKILL.md`'de, prompt biçimi `resources/prompt_template.md`'de,
> gözetimsiz döngü `resources/otomatik_dongu.md`'de.

---

## Sahibi

| | |
|---|---|
| **Ad** | the maintainer |
| **E-posta** | maintainer@example.com |
| **Dil** | Türkçe — skill, promptlar, raporlar ve ajan iletişimi Türkçe yürür |

## Kullanıldığı projeler

| Proje | Ne | Profil |
|---|---|---|
| **PROJEG** | Perakende/stok karar sistemi · `example.com` | `profiller/PROJEG.env` |
| **PROJEF** | Fabrika/holding karar OS'u · `app.example.com` | `profiller/PROJEF.env` |
| **PROJED** | Güvenlik terminali · deterministik savunma paketleri | `profiller/PROJED.env` |
| **PROJEC** | Hisse araştırma/veri hattı · `projec.v3` | `profiller/PROJEC.env` |
| **PROJEA** | Ateş destek karar sistemi · belge ve test hijyeni | `profiller/PROJEA.env` |

9-10 Eyl 2026 gecesi dört proje (PROJEC · PROJEF · PROJEA · PROJED) 30'ar fazlık
yol haritasıyla gözetimsiz koştu; 48 faz kapandı.

Diğer profiller: PROJEI · PROJEJ · PROJEK · PROJEN · PROJEB · PROJEL · PROJEM · PROJEO
(`profiller/ORNEK.env.sablon` yenisini kurmak için).

## Çalışma tarzı

Skill bu alışkanlıklara göre biçimlendi; yeni kural eklerken bunlarla çelişmemesine bakılır.

- **İki model, iki rol.** Prompt'u **Gemini 3.8** yazar (inceleyici/yönlendirici), turu **Claude Opus**
  uygular (uygulayıcı). Aynı model iki rolü birden üstlenmez — kendi işini denetleyen ajan
  kendi körlüğünü de devralır.
- **Dosya üzerinden el sıkışma.** Rapor ve prompt sohbete yapıştırılmaz; `reports/` ve `prompts/`
  dizinleri üzerinden taşınır. Her tur taze oturumla başlar.
- **Ölçüm ≠ çıkarım.** "Doğrulandı" denen her satırın ham verisi olmalıdır; ölçülemeyen
  "ölçülmedi" diye raporlanır. Ajanın "0 eşleşme" demesi ölçüm sayılmaz.
- **Kasten bozma zorunlu.** Kırmızıya dönmeyen koruma testi hiçbir şey kanıtlamaz; her yeni kapı
  bilerek kırılıp ham logla belgelenir, sonra `cp` + md5 ile birebir geri alınır.
- **Git tek kaynak, sunucuda.** Kod sunucuda düzenlenir, kapılardan geçer, oradan yayınlanır;
  Mac salt-okunur aynadır. Deploy yalnız CI'nın yapısal çıktısı (JSON alanı / çıkış kodu)
  teyit edildikten sonra tetiklenir — serbest string grep'i yasaktır.
- **Zaman bütçesi her turda.** Genellikle 30 dakika; aşılırsa dur ve bildir.
- **Sapma gizlenmez.** İyi sapma (plansız ama gerekçeli ölçüm, hatayı dürüstçe bildirme) övülür;
  kötü sapma (kapsam kayması, sessiz değişiklik) sonraki prompta kural olarak eklenir.

---

## Sürüm geçmişi

### 5.43.2 — 18 Eki 2026 · SKILL çekirdeği ve ayrıntı kaynakları

Çağrı/kurulum, rol/adaptör, köprü, defter, araştırma, sağlık, kart, model, yükleme,
profil, inceleme ve kalıcı kural ayrıntıları `resources/` altına özgün baytlarıyla taşındı.
Çekirdekte yönlendirme, hızlı komutlar, kural başlıkları ve sekiz kritik kural var.
§5, Blok A ve `resources/prompt_template.md` aynen korundu. Harita:
`resources/skill_bolme_haritasi.md`; tekrar doğrulama:
`python3 -I scripts/skill-bolme-dogrula.py`. Çalışma zamanı denetimleri değiştirilmedi.

### 5.43.1 — 18 Eki 2026 · Sürücü mührü gerçek depoda ölçülür

Dördüncü gerçek koşuda sürücü mührü hiç ölçülmedi: `urun_kirli`, sürücünün kök dizinde
izlenmeyen bıraktığı kendi `.tur-*` çalışma dosyalarını (`.tur-inceleyici.md`, `.tur-kullanim*`,
`.tur-ozet.md`, `.tur-faz-sonuc*`) ürün kirliliği sayıyordu; hermetik fikstürlerin
`.gitignore`'u bu dosyaları gizlediği için testler yakalayamamıştı. Kök dizindeki izlenmeyen
`.tur-*` dosyaları artık köprü kaydıdır; izlenen dosya değişiklikleri hâlâ kirlidir.
Regresyon testi S8 (`.gitignore` bu dosyaları gizlemeyen depo) eski kodda düşer, yeni kodda geçer.
Beşinci gerçek koşu: karmaşık görev 2 turda, sürücü mutasyon ölçümüyle mühürlendi (29/29).

### 5.43.0 — 18 Eki 2026 · Sınırlı Claude izni ve sürücü mutasyon ölçümü

`divan dongu gorev` varsayılanı `sinirli` (`dontAsk` + sabit `--allowedTools`) oldu.
Genel Bash/python/pytest/cp öneki verilmez; uygulayıcı sabit kabul çağrısını kullanır,
mutasyon manifestini dosya araçlarıyla yazar. Eski izin kipleri açık seçenek olarak
kalır; bypass bütün komutları açar. Bu bir OS sandbox'ı değildir.
Sürücü inceleyiciden önce temiz HEAD kabulünü ve en az iki mutantı ayrı worktree'lerde
ölçer; komut/rc/hash/diff/ham logları kalıcı yazar. İnceleyici aynı turda kanıtı görür.
Nihai mühür HEAD, ürün temizliği, sözleşme ve kanıt hash'lerini denetler; canlı mutant,
eksik/geçersiz manifest ve ölçüm sonrası uyuşmazlık `devam` olur. Uygulayıcı raporu
commit durumu beyan etmez; kayıt sürücünündür. Blok A, ayraç, gerçek profil değerleri
ve katı profil dilbilgisi korunur. Doğrulama sahte CLI/hermetik testlerdir;
gerçek model/CLI ile denenmedi. Ayrıntı: `.rapor-gecici/10-sol-izin-ve-mutasyon.md`.

### 5.42.0 — 18 Eki 2026 · İnceleyici rapor ayrımı ve görev promptu

İnceleme raporları `INCELEME_TurNN.md` ad alanına ayrıldı. Sürücü, devral, doktor
ve ikiz onarımı, inceleme başlığı veya inceleyici sırasında kaydedilmiş içerik
imzasıyla uygulayıcı raporunu ayırır. Yanlış adlandırılmış dosya taşınmaz/silinmez;
tur sayımından çıkarılır ve sürücü günlüğüne yazılır. Gerçek bayat pointer kapısı kalır.
Görev Blok B'si mutasyon kanıtını açık atomik iş olarak ister. Proje ve değişmez
yer tutucuları yalnız görev kipinde, donmuş dosya yazılmadan önce doldurulur.
Çekirdek şablon ve Blok B ayracı değişmez. README'ye görev profili temizleme komutu
eklendi. Doğrulama: sahte CLI; bu sürüm gerçek model ile denenmedi.

### 5.41.0 — 18 Eki 2026 · Tek cümle görev ve eksiksiz kapanış

`divan dongu gorev`, kullanıcı görevini ayrı profil kökü, `.tur-gorev/YOL_HARITASI.md`,
donmuş Blok A ve mevcut başlatıcı üzerinden çalıştırır. Ana defteri ve gerçek
profilleri değiştirmez; kuru koşu dosya/model yan etkisi üretmez. Kabul komutu
verilir veya yerel test tanımından tespit edilir; belirsizlikte başlamaz.

Görev mührü, kabulü HEAD'in başlangıçta temiz ayrı worktree'sinde yeniden ölçer;
başarısız `bitti` kararı `devam` olur. Ham çıktı ve ölçülen commit kayda girer.
`DONGU_BITTI` çıkışında da Blok A geri yerleştirilir. Son günlük satırları dahil
kapanış kayıtları yerel commit'e alınır. İlk model girdisi de donmuş metne
hizalanır; sağlık uyarısı ölçülmemiş önbellek kaybını kesin sonuç diye yazmaz.
README ve sahte CLI görev/kapanış sınavı eklendi. Gerçek model ile denenmedi.

### 5.32.0 — 17 Eyl 2026 gece · Karar dosyası artık tek slot değil

**Ölçülmüş kayıp.** `yol-haritasi.py uygula` karar dosyasının YALNIZ ilk satırını
okuyup dosyayı siliyordu (`ham.splitlines()[0]`). Bir turda iki faz kapandığında
ikinci kararın kanıtı iz bırakmadan uçuyordu. Vakası: 15 Eyl 2026, PROJEF —
Tur170 F73+F75'i kapattı, F73 ve F76 deftere işlendi, **F75 hiç tiklenmedi** ve
41 tur boyunca `ACIK_SORUNLAR.md`'de "muhtemelen kayıp" diye durdu. Kaybın sebebi
o gün tahmin edilmişti; bu sürümde kod okunarak doğrulandı.

**Ne değişti.** Dosyadaki TÜM karar satırları sırayla işlenir. Her satır tek-kararlı
yolun aynısından geçer (geçici dosya + `k_uygula` özyinelemesi), böylece bağımlılık
kapısı, `.islenemedi` taşıması ve idempotenslik tek yerde kalır — kural kopyalanmaz.
Dosya YALNIZ hepsi geçerse silinir; biri düşerse geçen tiklenir, düşen satırlar
sebebiyle `.tur-faz-sonuc.islenemedi`'ye taşınır ve fazın kendi `- not:` satırına
"ÖLÇÜLDÜ ama tik atılmadı" kaydı yazılır. Yorum satırları (`#`) atlanır.

**Sınav.** `tur-sinav.sh` 53 → **62 denetim**. Yeni fikstür fazları F14/F15 ile:
iki kararın ikisi de tiklenir · dosya tüketilir · kısmi düşmede geçen tiklenir,
düşen tiklenmez, `.islenemedi` yalnız düşeni taşır. Kasten bozma doğrulandı:
çok-kararlı yol kapatılınca 6 denetim kırmızı yanıyor.

### 5.31.0 — 17 Eyl 2026 gece · Araştırmanın kaynak niteliği

Kullanıcı: "araştırma becerisinde araştırmaya yönelik eksiklikler var; web'i akademik ve blog
olarak daha nitelikli kullanalım." Ölçülen eksikler: kapı yalnız kaynak satırının VARLIĞINA
bakıyordu, yayın tarihi ve sürüm istemiyordu, arama stratejisi yazılı değildi, gerçek arıza
kayıtları (olay raporu · CVE) hiç taranmıyordu.
- **Katman hükmü:** K1 birincil (standart · resmi belge · kaynak kod · DOI/arXiv · danışma),
  K2 nitelikli ikincil (satıcı blogu · olay raporu · kitap+bölüm · bakımcı yanıtı), K3 zayıf
  (tarihsiz blog · öğretici çiftliği · SEO listesi · tek soru-cevap). K3 tek dayanak olamaz;
  katmanı alan adı belirler, ajanın beyanı değil. Bağlantısız kaynak red, tarihsiz uyarı.
  Kapatma: `TUR_KAYNAK_NITELIGI=0`.
- **Arama sırası** eksen promptunda yazılı: standarttan başla → resmi belge/sürüm notu →
  projenin sürümünü doğrula → ikincil kaynağın kaynağına in → tarihe bak → İngilizce ara →
  çelişkiyi sakla → projeye indir. En az 6 kaynak, en az 3'ü K1.
- **Atıf biçimi:** `kaynak: K1|K2 · URL/DOI/ISBN · yayın <tarih> · erişim <tarih> · hangi iddia`.
- **Akademik eksen:** DOI/arXiv kimliği, hakemli mi ön baskı mı, veri kümesi ve yazarın kendi
  yazdığı sınırlılık zorunlu.
- **Yeni eksen `sahadan`:** olay raporları, CVE/OSV/GHSA, bakımcı tartışmaları, sürüm
  notlarındaki kırılan davranışlar; her aday gerçek bir arıza sınıfını kapıya çevirir.
- **Kanıt dosyası** sürüm listesi taşıyor (requirements · pyproject · package.json · go.mod · Cargo).
Sınav: araştırma 46/46 (+5); zayıf alan denetimi bozulunca 3 kırmızı.

### 5.30.0 — 17 Eyl 2026 gece · Kapılar yumuşadı (kullanılabilirlik)

Kullanıcı kararı: "gerekirse sistemi yumuşat ama uyumlu olsun, bu kadar kasmayalım." Üç
sürtünme noktası kaldırıldı, hükümler durmadı:
1. `divan dongu baslat` kitsiz projede REDDETMİYOR — kiti asgari kipte kendisi kuruyor ve beyanlı
   kurulum commit'ini atıyor (bağsız ölçümü kapalı, sebebi yazılı; `divan dongu kapi olc` açar).
2. Süresi geçen bağsız borç gündelik commit'i durdurmuyor: `⏰` uyarısı. Kırmızıyı `divan dongu tani`,
   CI ve `--kati-borc` yakıyor (kit 1.1.0).
3. `.tur-KAPI-DUR` durdurması elle silinmiyor: `divan dongu kapi devam PROJE` bulguları gösterip onay
   isteyerek kaldırıyor.
Sınavlar: döngü 53/53, kapı kiti 46/46, araştırma 46/46, bekleme 7/7.

### 5.29.0 — 17 Eyl 2026 akşamı · Evrensel kapı kiti, beyan istismarı kapandı

Gemini haftasının dersleri (SKILL.md §6.E) tek projeye değil hepsine uygulandı. Yeni
`kapilar/tur_kapilari.py` (tek dosya, standart kütüphane) projeye kopyalanır: ezilme, bağsız
modül, süreli borç, kilitli dosya, çekirdek beyanı ve kapı ayarı hükümleri; `pre-commit`,
`commit-msg`, `pre-push` kancaları. Kullanıcının gösterdiği açık kapandı: `Bilincli-Silme:`
artık muafiyet değil kırmızı bayrak — dosyayı adlandırmayan ya da dayanaksız beyan geçmez,
gözetimsiz koşuda (`TUR_GOZETIMSIZ=1`, `Tur<N>:` konusu) hiçbiri geçmez, çok fazlı konu
muafiyet almaz. Sürücü her turdan sonra `tur-sonu` kapısını koşturur; kırmızıysa inceleyici
koşmaz ve `.tur-KAPI-DUR` döngüyü kalıcı durdurur; kancada reddedilen sürücü commit'i artık
sessiz kalmaz. `divan dongu baslat` kitsiz projede döngü başlatmaz (`TUR_KAPI_ZORUNLU=0` bilinçli
muafiyet). `divan dongu kapi` alt komutu; `divan dongu tani` kit sürümü, kanca, borç, `⚑` beyan ve açık
yazılmamış `TUR_ETKIN` denetler. Araştırma: bağlantı kapısı varsayılan açık; silme ve kapı
ayarı fazları insan kararı dayanağı ister; kanıta borç ve beyan defteri girer. İnceleyici
talimatına mührü engelleyen altı bulgu (§1b); `~/.gemini/GEMINI.md` 1.9b ve `divan dongu gemini`
MUTLAK KURALLAR 8–10 artık "beyan yazma, kapıyı gevşetme" diyor (önceki metin ajana beyan
yazmayı öğretiyordu). Sınavlar: kapı kiti 44/44 (14 kasten bozmanın 13'ünü tekil yakalıyor,
biri katmanlı), döngü 51/51 (sürücüdeki `break` kaldırılınca kırmızı), araştırma 41/41 (iki
yeni kural bozulunca 6 ve 4 kırmızı). Kit 1.0.2 (aynı akşam, kurulum sırasında ölçüldü): bağlı worktree'de git kancaya GIT_DIR geçirdiği için kit kökü `<wt>/tools` sanıyordu — döngü köprüleri çoğunlukla bağlı worktree olduğundan geçerli commit'ler dururdu; kök artık bu değişkenler süzülerek bulunur (sınav 44/44, düzeltme geri alınınca kırmızı). `with_name("x.py")` kardeş yüklemesi kenar sayılır. Kendi eşdeğer kapısı olan proje kit yerine `TUR_KAPI_DURUM` + `TUR_KAPI_TUR_SONU` verir (ikisi birlikte zorunlu).

### 5.28.0 — 17 Eyl 2026 · Araştırma hattı bağsız faz yazamıyor

PROJEF'te döngünün yazdığı 76 modülün hiçbiri ürüne bağlı değildi (59'u silindi).
Birleştirme kapısına profil ile açılan sekizinci denetim eklendi (`TUR_BAGLANTI_ZORUNLU`,
`TUR_BAGLANTI_KAPISI`, `TUR_ONAYSIZ_YUZEY_DESENI`); kanıta projenin nöbetçi çıktısı girer
(`TUR_KANIT_EK_KOMUTU`); eksen, plancı ve inceleyici talimatlarına proje notu eklenir
(`profiller/<PROJE>.arastirma-not.md`, `.inceleyici-not.md`). Genel promptlara "bağsız aday
yasak" ve "kabul bağlantıyı ölçer" kuralları girdi. Sınav: `arastir-sinav` 35/35 (+8 yeni),
kasten bozmada 6 kırmızı; `tur-sinav` 39/39. Ayrıntı: ARASTIRMA.md "Sekizinci denetim".

### 5.14.0 — 11 Eyl 2026 · dört projenin hazırlık denetimi ve çıkan beş arıza

Dört proje "yeni faz koşusuna hazır mı" diye tek tek ölçüldü. Beş ayrı kusur çıktı;
dördü skill tarafında kalıcı olarak kapatıldı.

**1. `divan dongu dogrula` arşivi görmüyordu.** İnceleyici defter büyüyünce kapanmış fazları
`YOL_HARITASI_ARSIV.md` / `ARCHIVE_LOG.md`'ye taşıyor; araç yalnız canlı defteri
okuduğu için örnek kümesi boşalıyordu. PROJEA 37 fazını, PROJED kapanmışlarının
tamamını arşive taşımıştı; ikisinde de araç **sıfır faz** örnekleyip "0 düştü"
yazıyordu — yani "hiçbiri ölçülmedi" sonucu yeşil rapor gibi görünüyordu. Artık
arşiv dosyaları da kaynak olarak okunuyor ve hangi dosyalardan okunduğu yazılıyor.
İlk koşumda PROJEA'de 5 kapı gerçekten ölçülüp geçti.

**2. Döngü projenin kendi sanal ortamını kullanmıyordu.** Çıplak `python3` eksik
paketle koşuyor, aynı kapı geliştiricide yeşil döngüde kırmızı çıkıyordu. Ölçüldü
PROJEC: `python3 -m pytest` 39 toplama hatası verdi (`No module named 'duckdb'`),
`.venv/bin/python -m pytest` 1595 test geçirdi. `divan dongu dogrula` artık `.venv/bin` ya
da `venv/bin` varsa onu PATH'in başına koyuyor; inceleyici adaptörü de sanal ortam
yorumlayıcısına araç izni alıyor ve rol metninde bunu kullanması söyleniyor.
Kapı metni değiştirilmiyor, yalnız doğru yorumlayıcı bulunur kılınıyor.

**3. Bayat açık sorun maddesi uyarı olarak kalıyordu.** 5.13.0'ın kapısı sayıyordu
ama uyarıyı kimse okumuyordu: PROJEA 17, PROJEF 76, PROJEC 3 madde, en eskisi
45 turdur duruyordu. Artık sürücü her turda bu maddeleri inceleyicinin talimatına
ekliyor ve üç seçenekten birini zorunlu kılıyor: ölç ve sil · `⚠ SÜREGELEN` damgala ·
`⚠ SÜREGELEN (ölçülemedi: sebep)` yaz.

**4. Blok ayracı kapısı tarihi promptları gösteriyordu.** Tüketilmiş bir turu geriye
dönük düzeltmek önbelleği geri getirmez. Kapı artık yalnız **ayraçlı en yeni
prompttan daha yeni** olan ayraçsızları sayıyor. Ölçüldü PROJED: aktif prompt
kanonik biçime geçirildikten sonra kapı beş tarihi promptu göstermeye devam
ediyordu; gerçek bir yeni bozulma o gürültünün içinde görünmez olurdu.

**5. Proje tarafı (skill değil).** PROJEF'in yol haritası başka depoya taşınmış,
profil eski yeri gösteriyordu — döngü haritasız koşacaktı; kök yeni depoya alındı ve
köprü de peşinden taşındı, eski yerel nüshalar ve sunucudaki 89 prompt / 120 rapor
öksüz adıyla karantinaya alındı. PROJEC'te iki günlük iş (47 test, 38 araç, 10 modül)
hiç commit edilmemişti ve defterin kendisi git dışıydı; tam paket yeşilken dala
işlendi. ADR-0026 Ek C'de döngünün yeniden yazdığı cümle bir kilitli testi kırmıştı,
kullanıcı kararının özgün yazımı geri getirildi. `ripgrep` kurulu değildi, kuruldu.

### 5.13.1 — 11 Eyl 2026 · `divan dongu dogrula` "kapı metni hatalı"yı ayrı sayıyor

İlk gerçek koşuda (`divan dongu dogrula PROJEA --ornek 8`) sekiz fazın yedisi "KAPI DÜŞTÜ" çıktı.
Yanıltıcıydı: yedisinde de iş sağlamdı, testler eşiği aşarak geçiyordu. Bozuk olan
**kabul satırının kendisiydi** — `pytest X` yazıyor, ama bu projede çıplak `pytest` kök
dizini `sys.path`'e almadığı için toplama hatası veriyor; `python3 -m pytest X` geçiyor.

PROJEA'te kapanmış 22 fazın kapısı bu biçimde yazılmış. Tek istisna F24: testi üstte yalnız
standart kütüphane içe aktardığı için çıplak `pytest` ile de çalışıyor.

- Üçüncü sınıf eklendi: **kapı metni hatalı (iş sağlam)**. Artık "düştü" sayılmıyor,
  ayrı listeleniyor ve hem yazılı hem çalışan komut yan yana basılıyor.
- Sonuç satırı dört kategori: geçti · kapı metni hatalı · DÜŞTÜ · ölçülemez.
- Ayrım önemli: "düştü" işin bozulduğunu söyler ve faz açılmalıdır; "kapı metni hatalı"
  yalnız kabul satırının düzeltilmesini gerektirir, faz kapalı kalır.

### 5.13.0 — 11 Eyl 2026 · Mühür kendi commit'ini alıyor, bayat açık sorun görünüyor

PROJEA denetiminin iki sistemik bulgusu. Denetim otuz dört kapının otuz dördünü de yeşil
buldu, iddia edilen commit'lerin hepsi doğrulandı — ama defterin **tarihle ilişkisi** bozuktu.

**1. Mühür, onayladığı commit'in içinde değildi.** Sürücü kod commit'ini uygulayıcıdan
hemen sonra atıyor, faz mührünü ise inceleyiciden SONRA basıyordu. Yani mühür hiçbir zaman
kendi commit'ine giremiyor, çalışma ağacında bekliyor ve ancak biri elle toplu commit
atınca tarihe geçiyordu.

Ölçüm: PROJEA, 11 Eyl · bağımsız denetim dal ucuna (`b633973`) inip F33–F40'ı **"GEÇTİ ama
MÜHÜRSÜZ"** gördü. Kapılar yeşildi, commit'ler yerindeydi, defter o commit'te hâlâ `[ ]`
diyordu. Tarih kendi içinde tutarsızdı ve döngü durduğu anda mühürler kaybolabilirdi.
→ Mühür artık kendi commit'ini alıyor: `docs(TurNN): defter mührü ve köprü kaydı`.
Kod commit'i bir önceki, bu onun defter karşılığı. Köprü kipinde ve `TUR_COMMIT=0` iken
davranış değişmedi.

**2. Açık sorun maddeleri bayatlıyordu.** Talimat "üç turdur duran soruna ⚠ SÜREGELEN koy,
çözülenleri sil" diyor ama hiçbir kapı denetlemiyordu. Ölçüm: PROJEA defterinde "7 altın test
kırmızı, kör yeniden üretim YAPILMADI" maddesi duruyordu; **aynı dalda bir commit sonra
yapılmıştı.** Defter kendi dalıyla çelişiyordu.
→ Doktor artık `- [TurNN]` etiketli maddeleri son tur numarasıyla karşılaştırıyor; beş
turdan eski ve SÜREGELEN damgası olmayan madde varsa uyarıyor. İlk koşuda üç projede
17, 76 ve 3 bayat madde çıktı.

### 5.12.0 — 11 Eyl 2026 · Kapanmış faz kapıları yeniden ölçülebiliyor

PROJEF denetiminin dört sistemik bulgusu kapatıldı. Hiçbiri proje kusuru değil,
dördü de skill'in kusuruydu.

**1. Kapanmış fazın kapısı sonradan bozulabiliyordu.** F28, politika anahtarı sayısını
71'den 73'e çıkarırken çapayı yalnız bir dosyada tazeledi ve ÖNCEDEN kapanmış F21 ile
F27'nin nöbetçisini bozdu (74/76, çıkış 1). Kapıyı bozan, kapıyı kuran fazdan SONRAKİ
bir fazdı; defter "bitti" diyordu, gerçek "bozuk"tu.
→ Yeni komut **`divan dongu dogrula PROJE`**: kapanmış fazların kabul kapılarını yeniden koşturur.
`--ornek N` ucuz yoklama, `--faz F21,F27` tek tek. Hiçbir şey yazmaz, kararı insan verir.
Komut backtick içinde de düz metinde de tanınır. Çalıştırılamayan kapı "geçti" sayılmaz:
kapıda komut yoksa **kapı kusuru**, komut kurulu değilse **ortam eksiği** diye ayrılır.
Teşhis ipucu da basar — ölçüldü: PROJEA F15/F40 kapıları `pytest X` yazıyordu, o biçim
toplama hatası veriyor; `python3 -m pytest X` ile 15 ve 17 test geçiyor. Kapı metni
hatalıydı, düzeltmedik, **söyledik**.

**2. Döngü kullanıcı kararlarını faza çeviriyordu.** 11 Eyl'de "Kullanıcı Kararı
Bekleyenler" başlığındaki **on maddenin onunu da** kendi karara bağlayıp F49–F57 yaptı:
GPU alımı, hesap kilidi, OCR, yedek anahtarı saklama düzeni. Hiçbiri ajanın kararı değil.
→ İnceleyici talimatına ve yol haritası üretim promptuna açık yasak: o başlıktaki madde
faza ÇEVRİLMEZ, karara bağlanmaz; yeni karar gerekiyorsa oraya madde EKLENİR.

**3. "CI'da görünür" kapıları CI hiç koşmadan geçmiş sayılıyordu.** Dal uzak dalın 18
commit önündeydi, 13 kapanmış faz ne yayınlandı ne CI gördü; adım dosyada duruyordu ama
bir kez bile çalışmamıştı.
→ Doktor artık dalı **uzak dalla** karşılaştırıp önde kaldıysa uyarıyor ve bu kapı türünün
kanıtlanmış sayılamayacağını yazıyor. Push insan kararıdır, döngü yapmaz.

**4. Defter git takibinde değildi.** "Sürecin tek gerçek kaynağı" denen belge deponun
"git tek kaynak" kuralının dışında, izlenmeyen bir dosya olarak yaşıyordu.
→ Doktor kapısı eklendi. İlk koşuda ikinci vakayı da yakaladı: PROJEC'ün defteri de
git dışındaydı.

### 5.11.0 — 11 Eyl 2026 · İnceleyici kapıyı ÖLÇEMİYORDU

Sistemin en ciddi kusuru. İnceleyicinin izinli araç listesi şuydu: `Read Grep Glob Write
Edit` ve **yalnızca git komutları**. `pytest`, `ruff`, `npm test` çalıştırma yetkisi yoktu.
Yani *"pytest → ≥N passed"* diyen her kabul kapısı inceleyici için **ölçülemezdi**.

İnceleyici bunu dürüstçe yazıyordu — "canlı pytest bu incelemede de reddedildi (26. ardışık
kez)" — ve kaynak okumaya, test fonksiyonlarını grep ile saymaya düşüyordu. Faz yine
`[x]` mühürleniyordu. **Hiçbir kapı bu itirafı yakalamıyordu.**

Ölçüm: PROJED, 11 Eyl · bağımsız bir denetim aynı kapıları elle koşturdu, üçü de
geçti (F23 85 passed, F57 ve F44 dahil, arşivden 4 örneklem 77 passed). Yani sonuç
doğruydu — ama bu ŞANSTI. Döngü ölçmeden mühürlüyordu ve fark edilmesi 26 tur sürdü.
Dört projenin dördü de bu adaptörü kullanıyordu.

- İnceleyici artık ölçüm komutlarını çalıştırabiliyor: `pytest · python3 · python · ruff ·
  rg · node · npm · tools/test_kos.sh · scripts/test`. Projeye özgü komut için
  `TUR_INCELEYICI_OLCUM`. Commit ve push hâlâ YOK.
- Rol metni sertleşti: *"ÖLÇ, OKUMAKLA YETİNME. Test sayısını grep ile saymak ölçüm
  DEĞİLDİR. Komut çalışmıyorsa fazı 'bitti' YAPMA — 'devam' de."*
- Koşum-anı sağlık denetimine **ölçemedim sayacı**: inceleyicinin özetinde izin reddi
  geçerse ardışık sayaç artar, 3'te günlüğe sert uyarı basar, ölçüm geçen turda sıfırlanır.
- Canlı doğrulandı: sınama projesinde inceleyici `python3 -m pytest` koşturup gerçek
  çıktıyı yazdı ("3 passed in 0.15s"). Öncesinde bu komut reddediliyordu.
- `opencode-inceleyici.sh`'te kısıt yoktu (`bash: allow`); arıza yalnız Claude adaptöründeydi.

### 5.10.0 — 11 Eyl 2026 · `divan dongu sinav` ve geçici adaptör hatasında yeniden deneme

24 saatte 13 arıza çıktı ve hepsi düzeltildi (5.5.1 → 5.9.1). Ama **iki tanesi bu
skill'in kendi değişiklikleri yüzündendi** — yani düzeltme yeni arıza doğurdu. Bu
sürüm o döngüyü kırmak için.

**`divan dongu sinav`** — skill'in kritik yollarını sahte bir projede koşturur: ağ yok, model
yok, ücret yok, saniyeler sürer. Sahte uygulayıcı/inceleyici adaptörleriyle `tani · yol ·
harita · kart · brief · baslat · devral · faz · nobetci` yollarının hepsi gerçekten
ÇALIŞTIRILIR.

> Niçin gerekti: `bash -n` komut ikamesinin İÇİNİ görmez. 11 Eyl'de `tur-baslat`a eklenen
> satır içi `case` ifadesi sözdizimi denetiminden temiz geçti ama `devral` her çağrıda
> `unbound variable` verip **rc=0 ile** düştü; nöbetçi "iş bitti" sanıp çekildi ve
> PROJED bir gece boyunca hiç tur koşmadı. Sınav yazıldıktan sonra aynı arıza kasten
> geri kondu: `bash -n` yine temiz dedi, **sınav iki kalemle yakaladı.**

**Nöbetçi geçici adaptör hatasında bir kez daha deniyor.** Ölçüm: PROJEA, 11 Eyl 11:35 ·
uygulayıcı rc=3 verdi, 0 token, 4 dakika; aynı model hemen sonra yoklandığında sorunsuz
yanıt verdi. Sağlayıcı arızası geçiciydi ama nöbetçi kurtarılamaz sayıp çekildi ve proje
5 turluk hedefinin 4'ünde kaldı. Artık bir kez daha denenir; **üst üste ikinci kez**
gelirse kalıcı sayılır. Kota, DUR, kırık pointer ve boş rapor hâlâ tek seferde durdurur.

### 5.9.1 — 11 Eyl 2026 · 5.9.0'ın `devral` yolunu kırdığı düzeltildi

5.8.3'teki yol etiketi düzeltmesi `tur-dongu.sh`'ta ayrı bir fonksiyonla, `tur-baslat`'ta
ise **satır içi** yazılmıştı. Satır içi `case` kalıbındaki `)` komut ikamesini böldü;
`bash -n` bunu yakalamıyor çünkü hata ikamenin İÇİNDE. `devral` her çağrıda
`unbound variable` verip **rc=0 ile** düştü, nöbetçi de "iş bitti" sanıp çekildi.

Ölçüm: PROJED, 11 Eyl 07:14 · nöbetçi başladı, işaretçi hizasız gördü, devralmayı
çağırdı ve **20 saniyede** çekildi. Diğer üç proje aynı koşuda 5/5 turu tamamladı.

- `tur-baslat` da artık aynı `yolh_etiket` fonksiyonunu kullanıyor.
- Ders: `bash -n` komut ikamesinin içini görmez. Bu yol artık **koşturularak** sınandı,
  yalnız sözdizimi denetimiyle değil.

### 5.9.0 — 11 Eyl 2026 · Geride kalan koşu dalı artık görünür

PROJED arızasının kökü tek bir dosya adı değildi: **koşu dalı taban dalın 5 commit
gerisindeydi.** Yol haritası `main`'de 45 faza çıkmıştı, worktree hâlâ 16 fazlık sürümü
taşıyordu. Döngü bayat dosyalarla koştu ve "sıra faz kalmadı" deyip durdu.

- Doktor artık koşu dalını taban dalla (`main`/`master`, ya da `TUR_TABAN_DAL`) karşılaştırıp
  geride kaldıysa uyarıyor ve tazeleme komutunu yazıyor.
- **Uyarıdır, kapı değildir.** Birleştirme insan kararıdır ve döngünün dışındadır; skill
  bunu kendi başına yapmaz.
- İlk koşuda ikinci bir vaka yakaladı: PROJEA dalı `main`'in 7 commit gerisinde.

> Niçin otomatik birleştirme YOK: koşu dalını `main`'e birleştirmek yayına yakın bir
> eylemdir — geri alması zor, gözden geçirilmemiş kodu ortak dala taşır. Ters yön
> (`main` → koşu dalı) güvenlidir ama çakışma üretebilir ve döngünün ortasında çözülmesi
> gereken bir çakışma, gözetimsiz koşuyu sessizce bozar. Sistem bu yüzden **ölçer ve
> söyler**, karar insanda kalır.

### 5.8.4 — 11 Eyl 2026 · Durmuş Blok A kayması artık kapı değil

5.5.2'de ölçüt "imza sayısı"ndan "geçiş sayısı"na çevrilmişti; tek geçiş uyarı, iki ve üstü
hata. Ama iki **meşru** düzeltme üst üste gelirse kapı, doğru davranan projeyi kapatıyordu.

Ölçüm: PROJEF, 11 Eyl · Blok A iki kez değişti — (1) Tur112'de ölçülen bir arızadan
doğan yeni kilit maddesi eklendi, (2) Blok A'dan tur numarası atıfları çıkarıldı, ki bu
SKILL §5'in zaten şart koştuğu şey. Tur115-116-117 aynı imzayı taşıyordu, yani kayma
bitmişti. Doktor yine de HATA veriyordu; nöbetçi bunu "el gerekiyor" sayıp çekildi ve
proje 15. turuna bir tur kala durdu.

- Ölçülen şey artık geçmiş değil **şu anki durağanlık**: son 3 tur aynı imzayı taşıyorsa
  kayma durmuş sayılır, hata yerine uyarı verilir.
- Üç senaryoda sınandı: sürmekte olan kayma → hata · durmuş kayma → uyarı · hiç kayma
  yok → temiz.

### 5.8.3 — 11 Eyl 2026 · İnceleyici yanlış yol haritasını okuyordu

İnceleyici talimatına yol haritası **yalnız dosya adıyla** (`basename`) geçiyordu. İnceleyici
koşu dizininde çalışır ve o adı oradan çözer; yol haritası koşu dizininin DIŞINDAYSA ve aynı
adı taşıyan eski bir kopya içeride duruyorsa **yanlış dosyayı** okur.

Ölçüm: PROJED, 11 Eyl 00:24 · profil depo kökündeki **45 fazlık** haritayı gösteriyordu,
inceleyici worktree'deki **16 fazlık** eski kopyayı okudu, "F16 son fazdı, sıradaki faz
tanımlı değil" deyip `DONGU_BITTI` yazdı ve yeni prompt üretmedi. Gece boyu tek tur koşulmadı.
Diğer üç proje aynı gece 15/15, 15/15 ve 4/4 hedefini tutturdu — fark yalnız bu yoldu.

- Yol haritası artık koşu dizinine göre **göreli**, dışarıdaysa **mutlak** yolla geçiliyor.
  Üç durumda sınandı: kök içi · alt dizin · kök dışı.
- Doktora kapı eklendi: yol haritası dışarıdaysa ve koşu dizininde aynı adlı ikinci bir kopya
  varsa HATA verir ve iki dosyanın faz sayısını yazar. Diğer üç projede yanlış alarm yok.

### 5.8.2 — 10 Eyl 2026 · Anahtar denetimi adaptöre değil sağlayıcıya bakıyor

Doktor "OpenCode adaptörü seçili" görünce `opencode.json`'daki **bütün** `{env:VAR}`
alanlarını arıyordu. Profil `ollama/*` modeli seçse bile Bailian anahtarı isteniyor,
olmayınca uyarı basılıyordu. Ölçüm: PROJEC GLM 5.3'e çevrildikten sonra `DASHSCOPE_API_KEY`
uyarısı sürdü — anahtar o koşuda hiç kullanılmayacaktı.

- Artık yalnız profilin seçtiği sağlayıcının anahtarı aranıyor. Model bilinmiyorsa eski
  davranış (hepsini ara) korunuyor.
- İki yönlü sınandı: `ollama/glm-5.3` → temiz · `bailian-cli/qwen3.8-flash` → uyarı sürüyor.

### 5.8.1 — 10 Eyl 2026 · Ollama modellerinde tur maliyeti sıfır yazılıyordu

Adaptörün fiyat tablosu model adını `endswith` ile eşleştiriyordu. Ollama modelleri
`saglayici/ad:etiket` biçiminde geliyor (`ollama/glm-5.3:cloud`), etiket yüzünden hiçbir
satır tutmuyor ve tur maliyeti **sessizce $0,00** basılıyordu. Gece boyu koşan bir döngüde
maliyet kaydı olduğu gibi yanlıştı.

- Model adı artık sağlayıcı önekinden ve etiketten arındırılıp eşleştiriliyor.
  Ölçüm: aynı çağrı önce `$0.0000`, düzeltmeden sonra `$0.0101`.
- Fiyat tablosuna beş Ollama bulut modeli eklendi (10 Eyl kütüphane fiyatları).
- Uygulayıcı seçimi ölçüldü: `glm-5.3` seçildi — Kimi K3 ile aynı işi yarı sayaçla ve
  **4,3 kat ucuza** yapıyor. `glm-5.3-flash` adına rağmen daha pahalı çıktı (dört kat
  fazla token). `deepseek-v4-flash` ve `gpt-oss:120b` sunucu hatası verdi.
- SKILL.md §1f ve `ORNEK_UCUZ.env.sablon` bu ölçümle güncellendi.

### 5.8.0 — 10 Eyl 2026 · Ucuz uygulayıcı + Opus inceleyici, canlı ölçüldü

Rol dağılımı tersine çevrildi ve uçtan uca sınandı: kod yazmak ucuz modelde, **yargı**
pahalı modelde. İnceleyici raporu doğrular, durumu sıkıştırır ve sonraki promptu yazar;
orada tasarruf döngünün gözünü kör eder.

Ölçüm (10 Eyl 2026, gerçek adaptör çağrıları):

| Rol | Adaptör + model | Sonuç |
|---|---|---|
| Uygulayıcı | `opencode` + `ollama/glm-5.3-flash:cloud` | ✅ dosya yazdı · 24.168 sayaç · **$0,00** |
| İnceleyici | `claude-inceleyici` + `opus` | ✅ promptu yazdı · 43.378 sayaç · **$0,48** |
| Uygulayıcı | `opencode` + `bailian-cli/qwen3.8-flash` | ❌ `AccessDenied.Unpurchased` |
| Uygulayıcı | `opencode` + `bailian-cli/qwen3.8-max` | ❌ aynı hata |

- Qwen 3.8 ailesi hesabın Token Plan'ında satın alınmamış görünüyor. Anahtar geçerli,
  hata faturaya ait. `bl auth login --console` → `bl usage token-plan` ile bakılır.
- Yerine `ollama` bulut modelleri kullanılabilir: `glm-5.3-flash` · `deepseek-v4-flash` ·
  `kimi-k2.7-code`. Ücretsiz kotadan geliyorlar.
- SKILL.md'ye §1f eklendi: ölçülmüş kombinasyon tablosu ve hangi arayüzün inceleyici
  OLAMAYACAĞI (metin döndürenler prompt yazamaz — §0b).
- `profiller/ORNEK_UCUZ.env.sablon` eklendi: kopyala-doldur hazır profil.

### 5.7.0 — 10 Eyl 2026 · `baslat` işaretçiyi kendi hizalıyor

Aynı sorunun iki farklı davranışı vardı: nöbetçi işaretçi hizasız görünce `devral`ı
kendiliğinden koşturuyor, `divan dongu baslat` ise reddedip kullanıcıya **doktorun zaten yazdığı**
komutu elle yazdırıyordu. Karar diye bir şey yoktu, yalnız fazladan bir tur klavye.

- `divan dongu baslat` / `divan dongu faz`, uçuş öncesi denetimdeki **tek hata türü** işaretçi hizasızlığıysa
  `devral`ı kendi koşturur, sonucu duyurur ve döngüye devam eder.
- Başka bir hata varsa (Blok A kayması, kırık pointer, kilitli profil) yine reddeder —
  hata listesinin **tamamı** işaretçi olmak zorunda. Beş birleşimde sınandı.
- `--devralma-yok` kapatır. `--kontrol` salt-okunur kaldı: kuru denetim devralma koşturmaz.
- Doktorun önerisi de güncellendi; artık "bunu baslat kendi koşturur" diyor.
- Yan düzeltme: `TUR_IZINLI_YOLLAR` tanımsız bir profilde betik `set -u` altında düşüyordu.

### 5.6.3 — 10 Eyl 2026 · Faz hedefi artık sessizce boşa dönmüyor

Faz sayacı promptun içindeki `FAZ_ID: F0N` satırından besleniyor. İnceleyici o satırı
yazmazsa faz kimliği `—` olur, sayaç hiç ilerlemez ve koşu tur tavanına kadar **başka iş
yaparak** sürer. Talimat satırı zorunlu kılıyordu ama hiçbir kapı denetlemiyordu.

Ölçüm: PROJEC, 10 Eyl 01:16–04:08 · üç ayrı `divan dongu faz PROJEC 1` denemesi, dokuz tur,
hepsinde `faz kimliği: —`. Hedef F02 bir kez bile koşulmadı; ~21 dolarlık kota başka
fazlara gitti.

- Koşum-anı sağlık denetimine iki kural eklendi:
  `faz-kimliği-yok(hedef-ilerlemiyor)` — faz hedefli koşuda prompt `FAZ_ID` taşımıyor;
  `yol-haritası-büyüdü(N→M)` — defter koşu sırasında faz kazandı.
- İkincisi de ölçülmüş bir arızadır: aynı gece PROJEC'ün yol haritası 30 fazdan 34'e
  çıktı, F31–F34 koşu sırasında eklendi. Defteri model düzenlemez; imleri betik yazar.
- Kapılar durdurmaz, günlüğe ⚠ basar ve bildirim atar; dört senaryoda sınandı.

### 5.6.2 — 10 Eyl 2026 · Reddedilen faz kararı artık kanıtı götürmüyor

`uygula` karar dosyasını okur okumaz **siliyordu**, sonra `isaretle`'ye devrediyordu.
Bağımlılık kapısı tiki reddedince ölçüm yalnızca `DONGU_GUNLUGU.md`'deki tek satırda
kalıyor, defterde hiçbir iz bırakmıyordu. Faz açık kaldığı için döngü aynı işi tekrar
kovalıyordu.

Ölçüm: PROJEC, 10 Eyl 00:12 ve 00:55 · F27 (bağımlı F11) ve F30 (bağımlı F10) gerçekten
bitmişti, ikisinin de tiki reddedildi, ikisinin de kanıt dosyası silindi. Defter "0 bitti"
gösteriyordu.

- Karar işlenemezse dosya `.tur-faz-sonuc.islenemedi` olarak sebebiyle birlikte saklanıyor;
  sonraki tur onu karar sanmasın diye adı değişiyor.
- Bağımlısı kapanmamış bir `bitti` kararında tik **yine atılmıyor** — sıra iddiası yalan
  olmasın diye. Ama kanıt fazın `- not:` satırına işleniyor: ölçüm defterde kalıyor,
  faz açık kalıyor, kararı insan veriyor.
- Diğer karar türleri (`engelli`, `devam`) ve normal `bitti` yolu değişmedi; ikisi de sınandı.

### 5.6.1 — 9 Eyl 2026 · Koşu planı engelli zinciri artık atlıyor

`--faz` koşusunun plan listesini `sirali()` üretiyordu ve bağımlılığa hiç bakmıyordu.
Gerekçe makuldü: zincirli haritada F02 henüz başlatılamaz ama aynı koşuda F01'den sonra
kapanacağı için plana yazılmalı. Bağımlılık **engelli** bir faza dayandığında bu çöküyor —
engel dışarıdan (anahtar, onay, erişim) kalkmadıkça zincir hiç açılmaz.

Ölçüm: PROJEC, 9 Eyl 23:20 · beş tur koştu, **sıfır faz** kapattı. Plan F01/F03/F05/F06/F07
diyordu; F03 → F02`[!]`, F05 → F04`[!]`, F06 → F05, F07 → F06. Döngü dört turdur
kapatamayacağı fazları kovalıyordu.

- Yeni `Harita.erisilmez()` zinciri geriye doğru izleyip `[!]` engelli ya da `[-]` iptal bir
  faza dayanan her fazı işaretliyor; `sirali()` onları plana yazmıyor.
- PROJEC'te 30 fazın 25'i bu yüzden erişilmez çıktı — üç engelli faz (F02, F04, F08) uzun
  zincirlerin kökünde duruyor. Gerçekten koşulabilir olanlar: F01, F24, F25, F26, F28.
- Diğer üç projede erişilmez faz yok, plan listeleri değişmedi.

### 5.6.0 — 9 Eyl 2026 · `divan dongu nobetci` — döngüyü hedefe kadar ayakta tutar

Döngü tavanına, süre sınırına ya da geçici bir aksaklığa çarpınca temiz duruyor. İnsan
başında değilse iş orada kalıyordu. Nöbetçi durmayı görür, **sebebine bakar** ve yalnız
kurtarılabilir sebeplerde yeniden başlatır.

    divan dongu nobetci PROJEF --tur 5
    divan dongu nobetci PROJEC --faz 5 --taban 0

- Asla yeniden başlatmaz: DUR dosyası · kota · adaptör hatası · kırık pointer · boş rapor.
  Bunlar insan kararıdır; nöbetçi not düşüp çekilir.
- Bir şeyi kendi onarır: işaretçi hizasızsa `devral` koşturup devam eder. Kısır döngünün
  en sık sebebi buydu.
- Aynı dizinde başka bir döngü ya da `devral` koşuyorsa ikincisini başlatmaz, bekler.
  İki sürücü aynı köprüye yazarsa turlar birbirini ezer.
- `--tur N` tur sayar, `--faz N` kapanmış faz sayar. `--taban N` hedef hâlihazırda koşan
  bir işe aitse tabanı sabitler; yoksa nöbetçi aynı hedefi ikinci kez koşturur.
- `--deneme K` (öntanımlı 3) yeniden başlatma tavanı; kaçak koşuyu engeller.

### 5.5.2 — 9 Eyl 2026 · Blok A: kayma ile bilinçli sürüm yükseltmesi ayrıldı

Doktor son 6 turdaki Blok A imzalarını sayıyor, birden fazlaysa HATA veriyordu. Ama SKILL §5
bilinçli bir "Blok A sürüm yükseltmesi"ne izin verir. PROJEF'te tam olarak bu oldu: Tur80'in
Blok A'sına profildeki `TUR_IZINLI_YOLLAR` ile eşitlemek için tek kelime (`docs`) eklendi.
Meşru bir değişiklik döngüyü altı tur boyunca kapattı — `--zorla` dışında çıkış yoktu.

- Ölçülen şey artık imza **sayısı** değil **geçiş sayısı**. Sıfır geçiş donmuş demektir; bir
  geçiş sürüm yükseltmesidir (uyarı, hangi turda olduğu yazılır); iki ve üstü kaymadır (hata).
- Denetlendi: PROJEF hatadan uyarıya düştü ve döngü açıldı; üç geçişli yapay bir proje
  hâlâ hata veriyor.
- `profiller/PROJEF.env` içine eksik olan `TUR_IZIN="bypassPermissions"` eklendi;
  gözetimsiz koşuda onay bekleyen araç döngüyü askıya alıyordu.

### 5.5.1 — 9 Eyl 2026 · Konulu rapor adları artık sayılıyor

Doktor rapor adlarını `{PROJE}_*_Tur*_raporu.md` kalıbıyla sayıyordu, sürücü ve `devral`
ise yalnız kanonik `{PROJE}_{FAZ}_Tur{NN}_raporu.md` adını. Prompt ajana konulu bir ad
verdiğinde (`PROJEA_FazB_Tur30_sayfa_sayisi_ve_sayisal_iddia_raporu.md`) o tur sürücü için
görünmez oluyordu. Ölçüm: PROJEA'de gerçek son tur 30, sürücü 28 diyordu — `devral` iki tur
geriye gidip Tur29'u ikinci kez üretmeye kalktı.

- `scripts/tur-dongu.sh` `son_no()` ve `bin/tur-baslat` içindeki tur sayacı deseni artık
  isteğe bağlı konu ekini kabul ediyor; kanonik ad da aynı desenle eşleşiyor.
- `devral` ikiz rapor gördüğünde (kanonik + konulu) **büyük** dosyayı inceleyiciye veriyor;
  bilgiyi taşıyan odur.
- Denetlendi: PROJEA 28→30 düzeldi; PROJED 85, PROJEF 79, PROJEC 39 değişmedi.

### 5.5.0 — 9 Eyl 2026 · `divan dongu brief` projenin kusurlarını da taşıyor

5.4.0'daki brief yalnız "kaç faz üret" diyordu; projenin o anki kusurları (ölçülemeyen
kabul kapıları, Blok A kayması, eksik ayraç) brief'e girmiyordu. Ajan defteri
büyütüyor ama bozuk kapıları bozuk bırakıyordu.

- Brief artık doktoru çağırıp bulguları içeri alıyor ve **ikiye ayırıyor**: ajanın
  dosyayla kapatabileceği kusurlar (ölçülemeyen kapılar, ayraç, prefix) ve yalnız
  insanın kapatabilecekleri (işaretçi hizalama, anahtar, kilitli profil, dal konumu).
  Ajana yapamayacağı iş verilmiyor.
- Ölçülemeyen kapı taraması yalnız **açık** fazlara bakıyor; engelli faz koşuya
  girmediği için listede yer almıyor.
- Brief oturumun sonrasını da söylüyor: denetim, tek faz deneme koşusu, sonra gerçek
  koşu. Ayrıca birleştirme/push/deploy'un döngü dışında ve insan kararı olduğunu
  ajana açıkça bildiriyor.

### 5.4.0 — 9 Eyl 2026 · `divan dongu brief` — sıfırdan sohbet açılış metni

Kart (`TUR_KARTI.md`) projede durur ve **referanstır**: "bu proje nasıl sürdürülür".
Eksik olan şuydu: yeni bir sohbet açan kişinin **o oturumda ne yapılacağını** söyleyen,
projenin o anki durumuna göre değişen bir görev bildirimi.

- **`divan dongu brief PROJE`** — yapıştırmaya hazır açılış metni basar. Yol haritası yoksa
  kurdurur, eksikse (hedef 30 faz) kalanı tamamlattırır, tamsa sıradaki turu yürüttürür.
  Metin, faz üretiminin altı kuralını da taşır: ölçülebilir kabul kapısı, tek oturumluk
  faz, kanıtsız faz yasağı, ÖN KOŞUL ayrımı, imlere elle dokunma yasağı, mimariye aykırı
  işin "Kullanıcı Kararı Bekleyenler" başlığına yazılması.

### 5.3.1 — 9 Eyl 2026 · `--kontrol` salt-okunur

`divan dongu faz PROJE N --kontrol` "hiçbir şey başlatma" demesine rağmen projenin
`ACIK_SORUNLAR.md` dosyasına koşu talimatını yazıyordu. Denetim komutu projeye
dokunmamalı. Artık yalnız hangi fazların sabitleneceğini gösteriyor.

### 5.3.0 — 9 Eyl 2026 · Proje kartı (§1d)

Denetimde bulunan boşluk: sistemin tamamı skill'in içinde yaşıyordu, **projenin
içinde** ondan söz eden hiçbir şey yoktu. Altı kurulu projenin hiçbirinde "bu proje
nasıl sürdürülür, yol haritası nerede, defter nasıl güncellenir" yazmıyordu. İki
projenin `CLAUDE.md`'sinde geçen tek satır da tur sisteminden değil, başka şeydendi.

- **`scripts/tur-kart.py` · `divan dongu kart [PROJE] [--uygula]`** — proje köküne
  `TUR_KARTI.md` yazar: köprü dosyaları, yol haritasının tam yolu ve o anki durumu,
  güncelleme usulü (kim/ne zaman/hangi komut), yeni sohbette kelimesi kelimesine ne
  yazılacağı, yasaklar, arıza durumunda ne yapılacağı. Varsa `CLAUDE.md`, `AGENTS.md`
  ve `GEMINI.md` tepesine damgalı işaret bloğu koyar. **Altı projeye yazıldı.**
- **Doktor: kart denetimi** — kart yok ya da yol haritası varken kart "yok" diyorsa uyarır.
- **İkiz rapor ölçütü onarım betiğiyle eşitlendi.** Doktor onarılmış ikizi de uyarı
  sayıyordu. Ayrıca onarım damgası koruması eklendi: onarımdan sonra her iki dosya da
  kullanım tablosu taşıyabildiği için "hangisi sürücünün" ölçütü tersine dönüyor ve
  betik dosyaları ileri geri onarabiliyordu.

### 5.2.0 — 9 Eyl 2026 · Ucuz inceleyici, geçmiş onarımı, koşum-anı sağlık kapısı

- **`runners/opencode-inceleyici.sh`** — inceleyici rolünün OpenCode karşılığı.
  Kendi ölçümümüz uygulayıcı ucuzladıktan sonra pahalı tarafın inceleyici olduğunu
  söylüyordu (tur başına $0,08'e karşı $1,2-2,0). Canlı denendi: küçük bir inceleme
  turu `qwen3.8-flash` ile **$0,0062**. Dosya yazma yetkisi açık (`edit: allow`),
  çünkü inceleyicinin işi metin üretmek değil sonraki promptu YAZMAKTIR.
  Adaptör, prompt yazılmadıysa ayrıca uyarır.
- **`scripts/ikiz-rapor-onar.py` · `divan dongu onar PROJE`** — geçmiş turların ikiz
  raporlarını onarır. İkizin iki şekli var, ikisi de aynı hatanın ürünü: kanonik ad
  yanında konulu ad, ya da aynı turun iki farklı faz etiketiyle yazılması. Sürücünün
  yazdığı dosya "Tur kullanımı (otomatik)" tablosunu taşır, ajanınki taşımaz; ayraç bu.
  Gövde asıl rapordan alınır, maliyet tablosu korunur, eski hâli
  `reports/.ikiz-yedek/` altına yedeklenir. **20 dosya onarıldı** (PROJEA 6,
  PROJED 3, PROJED Faz75 8, PROJEC 3).
- **Koşum-anı tur sağlık kontrolü (sürücü).** Her turun sonunda beş ölçüm:
  rapor boyutu, kod değişikliği, Blok A imzası, Blok B ayracı, faz kararı. Biri
  tutmazsa günlüğe `⚠` düşer ve bildirim çıkar; döngü durmaz. `TUR_SAGLIK=0` kapatır.
- **Doktor: anahtar denetimi.** OpenCode adaptörleri sağlayıcı anahtarını ortamdan
  alır. Anahtar `.zshrc` üzerinden geliyorsa etkileşimsiz kabukta (nohup, cron)
  tanımsız kalır ve her tur `rc=5` ile düşer. Artık başlamadan önce yakalanıyor.

### 5.1.0 — 9 Eyl 2026 · Tam denetim: tek sürücü, donmuş prefix kapısı, ortak skill

Baştan sona denetim yapıldı; çalışmayan üç mekanizma bulundu ve kapatıldı.

**Onarılanlar**

- **Tek sürücü.** İki ayrı sürücü vardı; 12 profilin kullandığı varsayılan sürücüde
  yol haritası, faz sayacı ve `TUR_COMMIT` desteği YOKTU. `divan dongu faz PROJE 4` o
  profillerde talimatı sabitliyor ama sayacı hiç işletmiyordu — sessiz arıza.
  Yetenekli sürücü tek sürücü oldu (`scripts/tur-dongu.sh`), eski adı symlink.
  Yedi projede tur numaralandırmasının değişmediği tek tek ölçüldü.
- **`--faz` sürücü kapısı.** Sürücü faz sayacını tanımıyorsa `divan dongu faz` artık hata verir.
- **`--devral` deseni** tek sürücüye göre sabitlendi.
- **`bekle.sh` sözleşme ihlali.** Süre dolunca `5` (oturum yok) dönüyordu; sözleşmede
  `6` zaman aşımıdır. Sürücü bunu yanlış nedenle loglar hâle gelmişti.
- Terk edilmiş dosyalar arşive alındı: `ssh-kapisi.sh`, `tur-dongu.DUZELTILMIS.sh`.

**Eklenenler**

- **`runners/bekle-inceleyici.sh`** — CLI'si olmayan uygulamalar (ChatGPT, Antigravity,
  Ollama) için inceleyici köprüsü. İnceleyicinin işi metin üretmek değil dosya yazmaktır;
  bu adaptör beklemeye geçer, sen promptu `ACTIVE_TURN.md`'ye kaydedince döngü devam eder.
- **SKILL.md §0b — Ortak Skill.** Hangi uygulamanın hangi rolü üstlenebileceği ve niçin;
  yalnız metin döndüren arayüzlerin inceleyici olamamasının teknik sebebi.
- **Doktora üç yeni denetim:**
  - *Prefix freeze:* son turların Blok A imzası karşılaştırılır. İlk taramada PROJED'da
    6 turda 6 farklı imza, PROJEF'te 2 imza bulundu — her değişimde önbellek kırılmış.
  - *Prompt boyutu:* Blok B ≤ 6 KB, toplam ≤ 9 KB.
  - *`TUR_IZIN` tanımsız:* gözetimsiz koşuda onay bekleyen araç riski.
  - Ayrıca `=== BLOK B` ayracı olmayan promptlar yakalanıyor (PROJEA'de 2 tane bulundu).

### 5.0.0 — 9 Eyl 2026 · Tek skill, tek komut: `tur`

Sistem iki parçaya bölünmüştü: skill bir yerde, `tur-baslat` betiği `~/.local/bin` altında
ayrı bir kopya olarak duruyordu. Artık tek gövde:

- Skill'in adı **`tur-promptu` → `tur`**. Altı ajan dizinindeki symlink'ler yeni ada bağlandı.
  Eski kanonik yol (`skills/tur-promptu`) geriye uyum symlink'i olarak duruyor; profillerde ve
  canlı proje köprülerinde sabit yazılmış yollar kırılmadı.
- **`bin/tur` — tek giriş noktası.** `divan dongu liste` · `divan dongu kur` · `divan dongu baslat` · `divan dongu faz` ·
  `divan dongu devral` · `divan dongu dur` · `divan dongu yol` · `divan dongu harita` · `divan dongu tani` · `divan dongu surum`.
  Ek bayraklar (`--arkaplan`, `--dk`, `--kontrol`, `--zorla`) olduğu gibi geçer.
  `tur PROJEA 5` kısayolu da çalışır.
- `tur-baslat` skill'in içine taşındı (`bin/tur-baslat`); `~/.local/bin` altındaki üç komut
  da artık symlink. Ayrı güncellenen ikinci bir kopya yok.
- Yeni: `divan dongu dur PROJE` — DUR dosyasının yolunu ezberlemeye gerek kalmadı, koşan döngü olup
  olmadığını da söyler. `divan dongu harita PROJE isaretle F03 --kanit "…"` yol haritası defterine
  profil üzerinden yazar.
- SKILL.md frontmatter adı `tur`; bütün örnekler yeni komutla yazıldı.

Eski adlar (`tur-baslat`, `tur-doktor`) çalışmaya devam eder.

### 4.3.0 — 9 Eyl 2026 · Sağlık denetimi ve ikiz rapor onarımı (§1c)

Bütün projelerde sorunsuz koşmak için iki iş yapıldı: bilinen bir sessiz veri kaybı
kapatıldı ve koşum öncesi bir kapı kondu.

- **İkiz rapor hatası kapatıldı.** `claude.sh` ve `claude-ssh.sh`, sohbet metnini kanonik
  rapor dosyasına yazıp ajanın konulu adla yazdığı asıl raporu görmezden geliyordu;
  inceleyici kısa özeti doğruluyordu. Ölçüm: PROJEA Tur23'te 1574 B'a karşı 13910 B,
  PROJED Tur76'da 1320 B'a karşı 9823 B. Artık her iki adaptör de `opencode.sh`'taki
  yamayı taşıyor: turun başından beri değişmiş `reports/*_raporu.md` dosyaları taranır,
  en dolgun olan kanonik dosyaya yazılır. Rapor dosyası yoksa sohbet metni kullanılır.
- **`scripts/tur-doktor.sh` (yeni, `tur-doktor` komutu).** Bütün profilleri tarar; dal,
  köprü, işaretçi hizası, artık DUR dosyası, adaptör varlığı, izinli yollar, yol haritası
  biçimi ve ikiz rapor denetlenir. Ayrıca projeler arası çakışmalar aranır: aynı `TUR_KOK`,
  iç içe `TUR_KOK`, aynı dal, aynı `TUR_PROJE`. Salt-okunurdur; her bulgunun düzeltme
  komutunu yazar. Kurulmamış profiller ayrı listelenir, hata sayılmaz.
- **`tur-baslat` uçuş öncesi denetim yapıyor.** Hata varsa döngü başlamaz; `--zorla` ile
  geçilir, `TUR_TANI=0` ile kapatılır. Yeni bayraklar: `--tani`, `--zorla`.
- İşaretçi tespiti sürücüyle aynı yöntemi kullanıyor: önce işaretçi dosyası, sonra bayt
  bayt eşitlik, en son regex. Blok A ile başlayan promptlarda tur numarası ilk 400 baytta
  geçmediği için eski yöntem yanlış sonuç veriyordu.

### 4.2.0 — 9 Eyl 2026 · Yol haritası protokolü (§1b)

Süreklilik defteri: proje kökündeki `YOL_HARITASI.md` artık fazların tek gerçek kaynağı.
Elle çalışırken de, gözetimsiz döngü koşarken de aynı dosyaya yazılır; iki biçim arasında
geçerken hiçbir şey kaybolmaz. Eklenenler:

- `scripts/yol-haritasi.py` — defteri okuyan/yazan betik: `durum`, `sonraki`, `isaretle`,
  `engelle`, `devam`, `ac`, `not`, `talimat`, `uygula`, `dogrula`, `kur`.
- `resources/yol_haritasi_sablon.md` — biçim v1 kuralları ve şablon; ölçülebilir `kabul`
  kapısı zorunluluğu, faz kimliğinin değişmezliği, sık yapılan üç hata.
- `resources/yol_haritasi_uretim_promptu.md` — bir projeye sıfırdan yol haritası kurdurmak
  için plancı ajana verilecek hazır prompt: önce kanıt topla, sonra faz yaz, sayıyı
  doldurmak için iş uydurma, bitince `dogrula` çalıştır.
- `divan dongu baslat PROJE --faz 4` — yol haritasından 4 faz kapanınca duran koşu. Tur tavanını
  `N + TUR_FAZ_YEDEK` yapar (düzeltme turları da tur harcar), sıradaki fazları
  `ACIK_SORUNLAR.md` tepesine sabitler (§6.D D1) ve faz sayacını açar.
- `divan dongu baslat PROJE --yol` — defter durumunu göster, hiçbir şey başlatma.
- Faz mührü: inceleyici `.tur-faz-sonuc` dosyasına tek satır karar yazar
  (`F03 bitti · kanıt`), tiki **betik** atar. Karar dosyası yoksa tik atılmaz —
  eksik kayıt düzeltilebilir, uydurma kayıt sürecin tamamını yalanlar.
- Sürücüde faz sayacı, faz kimliği türetimi (`FAZ_ID:` satırı) ve kapanışta defter özeti.
- `resources/inceleyici_talimat.md` §3b eklendi; §5'teki eski "3.500 token / 15 KB" tavanı
  4.0.0'da düzeltilen gerçek sınırla değiştirildi (Blok B ≤ 6 KB, toplam ≤ 9 KB).

Yol haritası **isteğe bağlıdır**: dosya yoksa döngü 4.1.0'daki gibi davranır.

Sürüm numarası dosya damgalarından türetildi; öncesi için kayıt yok.

### 4.1.0 — 9 Eyl 2026 · Gözetimsiz koşum kuralları (§6.D)

Bir gecede üç plan gözetimsiz koştu: PROJED Faz75-84 (10/10), PROJEC P01-P10 (10/10),
PROJEF yol haritası 68-77 (4 madde + 4'ü mimari çelişki nedeniyle kullanıcıya devredildi).
30 tur, ~$109. Bu koşumda fiilen kırılan her şeyden §6.D'ye 15 kural çıkarıldı:

- **D1** talimat inceleyicinin okuduğu yere (`ACIK_SORUNLAR.md` başı) sabitlenir — atıf verilen dosya bağlayıcı sayılmıyor
- **D2** Blok A md5'i talimata yazılır; yazılmazsa her tur değişir (ölçüldü: 4 turda 4 md5)
- **D3** gözetimsiz koşumda hiçbir izin "sor"da bırakılamaz (1,5 saat askı)
- **D4** çalışan betik `mv` ile değiştirilir · **D5** DUR inceleyici koşarken konur
- **D6** bilinmeyen `--seçenek` hata verir (yutulan bayrak 12 turluk döngü başlattı)
- **D7** tavan doldu ≠ arıza; yükseltme açık ve gerekçeli olur
- **D8** deploy yasaksa kapılar kod düzeyinde ölçülür, canlıda değil
- **D9** uygulayıcı döngü günlüğüne yazmaz · **D10** günlük satırlarına tarih yazılır
- **D11** plan kalitesi (bağımlılık · düzeltme slotu · BLOCKED_INPUT≠FAIL) modelden belirleyici
- **D12** aracın yetersizliği modele yıkılmaz ("Qwen uygulayıcı olamaz" tespiti YANLIŞTI — sorun dosya aracı taşımayan sohbet geçidiydi)
- **D13** kendi doğrulama aracının çalıştığı doğrulanır (grep, bozuk kodlamada sessizce boş döndü)
- **D14** uygulayıcı ucuzlayınca pahalı taraf inceleyici olur ($0,08 vs $1,2-2,0/tur)
- **D15** dürüstlük modelden değil Blok A'dan gelir (ucuz model 4 uydurma fırsatını reddetti)

Ayrıca §6.A'daki "flash modellere 2-3 iş" kuralı ölçümle çürütüldü ve **adım ufku granülaritesi**
ile değiştirildi: sınır model etiketinden değil ardışık adım sayısından gelir.
Sürücüye `TUR_COMMIT=0` anahtarı eklendi (planı "stage/commit/push yetkilendirilmez" diyen
projeler sürücüyü hiç başlatamıyordu). Yeni adaptörler: `runners/opencode.sh`, `runners/opencode-ssh.sh`.

### 4.0.0 — 7 Eyl 2026 · Prefix freeze onarımı ve token ekonomisi
- 🔴 **Ölçülmüş hata düzeltildi:** `SKILL.md` Blok A'ya `…Tur{NN}_raporu.md` yazdırıyordu; `{NN}`
  her tur değiştiği için prefix cache **hiç çalışmıyordu**. PROJEF Tur58–62'de doğrulandı:
  Blok A beşinde de tam 2689 bayt, beş md5 de farklı, tek fark tur numarası. Rapor adı Blok B §1'e
  taşındı, bütünlük kontrolünden bölüm sayısı çıkarıldı.
- Blok B **8 bölüm → 6**: dosya listesi, sayaçlar ve bozma adımları tek bölümde toplandı.
  Aynı turun promptu yeni şablonla yeniden yazıldığında Blok B **8.375 → 4.495 B (%46)** düştü,
  hiçbir olgu kaybolmadan.
- Yeni kurallar: tekrar yasağı · hipotezi formülle ver (anti-anchoring) · ölçüm betiği prompta
  gömülmez, `tools/` altında yaşar · aynı sayı dört belgeye elle yazılmaz.
- **Sözleşme sayısı ≠ ölçüm sayısı** ayrımı eklendi (PROJED Tur68 vakası: Blok A'daki
  "6 JS nöbetçisi" bir ölçümdür, 7. nöbetçi eklendiği gün prefix'i kırar).
- Otomatik döngü bölümü Katman 3'e taşındı (`resources/otomatik_dongu.md`) — elle çalışmada
  10 KB boşuna okunuyordu. `SKILL.md` 32,1 → 28,4 KB.
- Bağlam tavanı netleşti: Blok B ≤ 6 KB, toplam prompt ≤ 9 KB (eski "3.500 token / ~15 KB"
  ifadesi kendi içinde tutarsızdı).

### 3.0.0 — 7 Eyl 2026 (05:38) · Gözetimsiz döngü tamamlandı
`scripts/tur-dongu.sh`, `resources/inceleyici_talimat.md`, örnek dosyalar genelleştirildi
(`ornek_*` → `ornek_*`).

### 2.0.0 — 5–6 Eyl 2026 · Çok projeli otomasyon
`runners/` (claude · claude-ssh · claude-inceleyici · openclaw · bekle) ve 13 proje profili eklendi.

### 1.0.0 — 1–2 Eyl 2026 · İlk sürüm
`SKILL.md` (15,2 KB), prompt ve durum bildirgesi şablonları, `sanitize_log.py`.
Yedeği: `Skill-Pront/tur-promptu_1eyl-surumu-yedek.tar.gz`.

---

## Dağıtım

Diskte **tek gerçek kopya** vardır; geri kalan her yol ona symlink'tir:

```
~/.gemini/config/skills/divan/modlar/dongu/                   ← kanonik (tek gerçek kopya)
├── ~/.gemini/skills/divan/modlar/dongu                       ├── ~/.openclaw/skills/divan/modlar/dongu
├── ~/.claude/skills/divan/modlar/dongu                       ├── ~/.config/opencode/skills/divan/modlar/dongu
├── ~/.agents/skills/divan/modlar/dongu                       └── ~/.codex/skills/divan/modlar/dongu
└── ~/.gemini/config/skills/tur-promptu        ← eski ad, geriye uyum symlink'i

~/.local/bin/tur          → skills/divan/modlar/dongu/bin/tur              (tek giriş noktası)
~/.local/bin/tur-baslat   → skills/divan/modlar/dongu/bin/tur-baslat       (eski ad)
~/.local/bin/tur-doktor   → skills/divan/modlar/dongu/scripts/tur-doktor.sh (eski ad)
```

Komutlar artık skill'in **içinden** gelir; `~/.local/bin` altındakiler symlink'tir.
Skill güncellenince komut da güncellenir; ayrı kurulum adımı yoktur.

Böylece Claude Code, Gemini, Antigravity, OpenClaw, OpenCode ve Codex aynı anda güncel sürümü
görür. Doğrulama — dokuz satırın md5'i de aynı olmalı:

```bash
for p in ~/.gemini/config/skills ~/.gemini/skills ~/.claude/skills ~/.agents/skills \
         ~/.openclaw/skills ~/.config/opencode/skills ~/.codex/skills \
         ~/Documents/projects/Skill-Pront ~/Documents/projects/Skill-Pront/.agents/skills; do
  printf "%-46s %s\n" "$p" "$(md5 -q "$p/tur-promptu/SKILL.md" 2>/dev/null || echo YOK)"
done
```

⚠️ **Kapsam dışı:** claude.ai hesabındaki `anthropic-skills:tur-promptu` bulut kopyası diskte
değildir, bu zincire dâhil değildir ve elle güncellenmesi gerekir.

## Lisans ve köken

Özel kullanım için yazıldı; dış kaynak veya üçüncü taraf lisansı taşımaz.
Kurallarının tamamı gerçek üretim hatalarından türetilmiştir — her biri `SKILL.md` §6'da
hangi vakadan geldiğiyle birlikte kayıtlıdır.
