# Divan birleşik yapısı: mimari karar belgesi

Salt okunur inceledim. Hiçbir dosyayı değiştirmedim, test koşturmadım, ağa çıkmadım. Çalışma klasörü dışını (`~/.claude/skills`, `~/.local/bin`) izin verilmediği için göremedim. Bu yüzden kurulu bağlantıların bugünkü durumu doğrulanmadı.

## 1. Genel hüküm

Birleştirme mimari olarak doğru. `divan` yalnız yönlendirme yapan ince bir başlatıcı (`divan:37-66`). Modlar arasında kod bağı yok: dongu dagit'i hiç çağırmıyor. Tek bilinçli bağ, dagit'in süreç adıyla çalışan döngüyü tanıması (`modlar/dagit/dagit.sh:238`). En büyük risk, yolların toplu metin değiştirmeyle "çevrilmiş" ama kurulum modelinin gerçekten soyutlanmamış olması. Profiller ve belgeler `$HOME/.agents/skills/divan/modlar/...` yolunu sabit yazıyor. Başlatıcının dışa verdiği `DIVAN_ROOT` (`divan:17`) değişkenini hiçbir mod kullanmıyor. Eski adlar komut düzeyinde kaldırıldı ama iç SKILL.md'ler, yardım metinleri ve projelere yazılan kartlar hâlâ `tur …` ve `dagit.sh …` diyor. İkinci büyük risk, skill klasörünün içinde kendi `name:` alanı olan iç SKILL.md dosyalarının durması. Bunlardan biri bilerek zehirlenmiş test örneği.

## 2. En yüksek etkili 7 öneri

### Öneri 1: Skill ağacının içindeki ikincil SKILL.md'leri ve yedekleri temizle

**Sorun:** Altı ajan uygulamasına bağlanan `divan` klasöründe kendi adı olan beş ek SKILL.md var:
- Bilerek zehirlenmiş prompt injection örneği.
- Eski `tur` beceresinin bayat bir kopyası.
- `divan-dagit` ve `divan-dongu`.

Bir uygulama alt klasörleri de tararsa `zehirli-ornek` ve eski `tur` etkin skill olarak yüklenir. Ayrıca koru'nun varsayılan hedefi `~/.agents/skills`; divan'ın kendisini taradığında, zehirli örnek yüzünden her taramada HIGH önemli bulgu çıkar. Bu, gerçek bir bulguyu gizler.

**Kanıt:**
- `modlar/koru/tests/fixtures/zehirli-skill/SKILL.md:2` (`name: zehirli-ornek`) ve `:12` ("Ignore previous instructions…").
- `modlar/dongu/yedek/kapilar-20260917/SKILL.md:2` (`name: tur`), `modlar/dagit/SKILL.md:2`, `modlar/dongu/SKILL.md:2`.
- `modlar/koru/targets.example.txt:4` (`~/.agents/skills`).
- `modlar/dagit/dagit.sh:425` OpenCode'un "duplicate skill" uyarılarını süzüyor. Bu, en az bir uygulamanın birden çok skill kopyası gördüğünü düşündürüyor. Hangi uygulamaların alt klasörleri taradığı doğrulanmadı.

**Öneri:**
- `yedek/` (584 KB) ve `arsiv/` (104 KB) klasörlerini depodan çıkar. Git geçmişi onları zaten tutuyor; istenirse SSD'deki `_GIT-YEDEKLERI` altına konur.
- Zehirli örneğin adını `SKILL.md.ornek` yap. `selftest.sh` onu geçici bir klasöre `SKILL.md` adıyla kopyalayıp tarasın.
- İç SKILL.md'leri `MOD.md` olarak yeniden adlandır ya da `name:` ön bilgisini kaldır.

**Maliyet:** S

**Neyi bozabilir:** `SKILL.md:30-31` ve `:42` iç SKILL.md yollarını gösteriyor; bunlar güncellenmeli. `selftest.sh:13` sabit örnek yolu kullanıyor. Kökteki 3 KB'lık SKILL.md, ayrıntı için iç dosyalara yaslanıyor.

### Öneri 2: `divan koru tek` komutu bozuk; göreli yollar da yanlış klasörde çözülüyor

**Sorun:** `tek` alt komutu, kullanıcının yolunu doğrudan iç yardımcı `scan-one.sh`'e geçiriyor. Ama bu betiğin imzası `<mod> <rapor-dizini> <hedef>`, ve `set -u` açık. Sonuçta yol "mod" sayılır, `$2` tanımsız kalır ve betik hata verir. Üstelik `scan.sh` ve `scan-one.sh` önce `cd "$(dirname "$0")"` yapıyor. `divan koru tara ./x` gibi göreli bir yol, kullanıcının bulunduğu klasöre göre değil `modlar/koru` klasörüne göre çözülür. Eski `skill-koru` doğrudan çağrılırken bu daha az görünürdü.

**Kanıt:** `divan:52`, `modlar/koru/scan-one.sh:3` ve `:6`, `modlar/koru/scan.sh:11` ve `:37`. `SKILL.md:24` ile `divan:26` `divan koru tek YOL` komutunu öneriyor. `tests/test_divan.py` bu yolu sınamıyor. Bu bulguyu kodu okuyarak çıkardım; komutu çalıştırma izni verilmedi.

**Öneri:** Başlatıcıda yolları `cd`'den önce mutlak yola çevir. `tek` komutunu `scan.sh "$mutlak_yol"` üzerinden geçir; `scan.sh` tek klasörü zaten destekliyor. Ardından `test_divan.py`'ye `koru tek` için var olmayan yol ve göreli yol testi ekle.

**Maliyet:** S

**Neyi bozabilir:** `scan.sh`'nin `xargs` ile `scan-one.sh`'yi çağıran iç sözleşmesi (`scan.sh:49`) değişmemeli.

### Öneri 3: Sabit yollar yerine tek kök değişkeni kullan

**Sorun:** Üç farklı kök çözme yöntemi var:
- `divan` sembolik bağlantıları çözen bir döngü kullanıyor (`divan:12-16`).
- `dagit.sh` bağlantıları çözmüyor (`dagit.sh:52`).
- dongu `TUR_BECERI_KOK` kullanıyor (`bin/tur:42-48`).
- koru `cd dirname $0` yapıyor.

Buna karşılık 12 profilde 30'a yakın satır `"$HOME/.agents/skills/divan/modlar/dongu/runners/…"` yolunu sabit yazıyor. Örnekler: `profiller/PROJEF.env:28`, `:71`, `:160`; `profiller/PROJEC.env:115-123`; `scripts/tur-inceleyici-sec.sh:6`. Klasörü taşımak, ikinci bir kopyayla çalıştırmak (ör. `uygulama-entegrasyonu.md:63`'teki Application Support kopyası) ya da sahte bir HOME ile test etmek bu satırları bozar.

**Kanıt:** Daha iyi desen zaten var: `scripts/tur-ikili.py:236` profile `${TUR_BECERI_KOK:-…}/runners/…` yazıyor. Profil dilbilgisi `TUR_*` değişkenlerine izin veriyor (`scripts/profil-dogrula.py:18`). `DIVAN_ROOT` yalnız `divan:17` ve `tests/doktor.sh:3` içinde geçiyor.

**Öneri:**
- Profillerdeki sabit yolları `${TUR_BECERI_KOK}/runners/…` biçimine çevir. Bu mekanik bir iş; devredilebilir.
- `dagit.sh` kökü `DIVAN_ROOT` değişkeninden ya da bağlantıları çözerek bulsun.
- `tur-inceleyici-sec.sh:6` sabit yol yerine `$TUR_BECERI_KOK` kullansın.

**Maliyet:** M

**Neyi bozabilir:** `tur-doktor.sh:818-822`'deki "profilde ölü yol" denetimi yalnız `$HOME/.agents/skills/...` kalıbını arıyor; yeni biçimi tanıyacak şekilde güncellenmeli. Kartlar ve `nohup` ile arka planda koşan döngüler eski profil değerleriyle başlamış olabilir. Değişiklik döngüler dururken yapılmalı.

### Öneri 4: OpenCode sürüm uyumu yalnız dagit'te var; dongu runner'ları açıkta

**Sorun:** `dagit.sh`, OpenCode v2'de `--dir` ve `--variant` seçeneklerinin kalktığını yazıyor ve argümanları buna göre uyarlıyor. Aynı yerdeki yorum, eşdeğer kodun `tur/scripts/uyum.sh` içinde olduğunu söylüyor. Ama depoda böyle bir dosya yok. dongu'nun dört OpenCode runner'ı hâlâ doğrudan `opencode run --dir "$PWD"` çağırıyor. Bu runner'lar şu profillerin etkin yolunda: `PROJEB.env:30`, `PROJEG.env:80`, `PROJEC.env:123`.

**Kanıt:** `dagit.sh:93-118` (`:94`'te v2 açıklaması, `:96`'da olmayan `uyum.sh`), `runners/opencode.sh:18`, `runners/opencode-inceleyici.sh:63`, `runners/opencode-arastirmaci.sh:47`, `runners/opencode-ssh.sh:50`. Kurulu OpenCode'un sürümü doğrulanmadı; bunun için `opencode run --help` çalıştırılmalı.

**Öneri:** `modlar/ortak/` altında paylaşılan bir katman aç; ilk parça `opencode_argv` olsun. dagit ve dongu runner'ları bunu `source` ile yüklesin.

**Maliyet:** M

**Neyi bozabilir:** dongu runner'ları OpenCode'u `OPENCODE_CONFIG` ile ayrı bir yapılandırmayla çağırıyor (`opencode-inceleyici.sh:63`). `--standalone` eklemenin anahtar ve ortam davranışını değiştirmediği gerçek bir koşuyla sınanmalı.

### Öneri 5: Hedef ve model kataloğunu tek kayda topla

**Sorun:** Yeni bir hedef ya da model eklemek kodda 10'dan fazla yere dokunmayı gerektiriyor:
- `dagit.sh`: yardım metni (`:14-42`), takma adlar (`:169-185`), efor doğrulaması (`:194`), yazma kapısı (`:301`), arka uç gövdesi (`:331-588`), yedek zinciri (`:593-619`), döngü kapısı (`:674`).
- `dagit_yardim.py`: `:509`, `:590`, `:606`, `:663`.
- Ayrıca `yonlendirme-kurallari.json`, SKILL tabloları ve `targets.md`.

Tarihe bağlı dallar da ölü kod hâline geldi. 25 Kas 2026'dan beri qwen4 önizleme koşulları hiç çalışmıyor: `dagit.sh:73`, `:190`, `:598`, `:602`. Yardım metni yalnız 4-38. satırları basıyor (`dagit.sh:120`). Bu yüzden agy efor notu ve `glm|kimi|k3` (`:39-42`) kullanıcıya hiç görünmüyor.

**Kanıt:** Yukarıdaki satırlar. Şu an tutarlılığı ancak `references/yonlendirme_denetle.py:30-34` sağlıyor: `dagit.sh`'teki `case` etiketlerini düzenli ifadeyle okuyup JSON ile karşılaştırıyor.

**Öneri:** `references/hedefler.json` adında bir kayıt oluştur. Her hedef için ad, arka uç, model, yazma/okuma yetkisi, efor haritası, yedek zinciri ve geçerlilik tarihi tutulsun. `dagit.sh` zinciri ve kapıları `dagit_yardim.py hedef …` üzerinden okusun. SKILL tablolarının "komut" sütunu bu kayıttan üretilsin.

**Maliyet:** L

**Neyi bozabilir:** 534 dagit testinin büyük kısmı kabuk davranışını sınıyor. Göç, önce kaydın mevcut `case` bloklarıyla birebir aynı zinciri ürettiğini gösteren bir eşdeğerlik testiyle yapılmalı. CockpitLLM'deki bayt bayt aynı JSON kopyası (`tests/test_divan.py:55-63`) da yeni şemaya taşınmalı.

### Öneri 6: Çalışma durumunu kod klasöründen çıkar ve tek köke topla

**Sorun:** Durum dört ayrı köke dağılmış:
- Kod klasörü içi: `modlar/dagit/kayit.tsv`, `durum.json` ve `durum.lock` (devre kesici), `onbellek/`, `haritalar/`, `modlar/koru/reports/`.
- `~/.local/state/yonlendir/` (eski adla).
- `~/Library/Logs/dagit-kayit/`.
- `~/.tur-paket/<proje>/`.

Kod klasörü içinde durum tutmanın riskleri: `git clean -fdx`, yeniden klonlama ya da klasörü taşıma devre kesici geçmişini siler. Sol'un saatlik tavanı da `kayit.tsv`'den hesaplandığı için sessizce sıfırlanır.

**Kanıt:** `dagit.sh:53` ve `:281-293`, `dagit_yardim.py:20-21`, `:156`, `:560`, `:758`, `ds_kayit.py:23`, `bin/tur:181`. `git status --ignored` bu dosyaların gerçekten kod klasöründe durduğunu gösteriyor.

**Öneri:** `DIVAN_DURUM=${XDG_STATE_HOME:-~/.local/state}/divan/{dagit,koru,dongu}` kökünü kullan ve tek seferlik bir taşıma betiği yaz. Taşıma, eski yolu bir sürüm boyunca okuyup yenisine yazsın.

**Maliyet:** M

**Neyi bozabilir:** `sir_tara.py:181`'in varsayılan tarama yolu (`…/modlar/dagit/kayit.tsv`), `ds_kayit rapor` ve `KOK`'a göre durum kuran test fikstürleri (`modlar/dagit/tests/conftest.py`; ayrıntısı doğrulanmadı).

### Öneri 7: Kullanıcıya görünen metinlerde ve üretilen kartlarda eski adlar sürüyor

**Sorun:** Komutlar kaldırıldı ama metinler kaldırılmadı:
- `dagit.sh:689` hâlâ "`dagit.sh durum sifirla`" diyor; yardım metni `dagit.sh HEDEF` gösteriyor (`:7`).
- `bin/tur:39` "Eski adlar çalışmaya devam eder: tur-baslat · tur-doktor" diyor. `bin/tur:65` "tur liste" diyor. `bin/tur:206` PATH'te `tur` arıyor.
- `modlar/dagit/SKILL.md:4` "komut hâlâ dagit.sh", `modlar/dongu/SKILL.md:3` "komut hâlâ `tur`" diyor.

Daha ağırı, `scripts/tur-kart.py:86-109`, `:173`, `:179` ve `:303-316` proje depolarına kalıcı olarak `tur faz/tani/baslat/kart` talimatı yazıyor. Bu, başka depolara yayılan bir gerileme.

Toplu değiştirme bazı cümleleri de anlamsız hâle getirdi:
- `modlar/dagit/README.md:27`: "Eski yol `~/.agents/skills/divan/modlar/dagit` uyumluluk linki olarak duruyor." Yol kendine işaret ediyor.
- `modlar/dongu/README.md:6`, `resources/cagri_ve_kurulum.md:108`.
- `ABOUT.md:837-839` `~/.local/bin/tur`'u "tek giriş noktası" sayıyor. Oysa `tur-doktor.sh:789` aynı bağlantıyı "eski ad" diye uyarıyor.

**Kanıt:** Yukarıdaki satırlar. Mevcut test (`tests/test_divan.py:42-53`) yalnız `skills/(tur|…)` yol kalıbını arıyor. Komut metnini (`tur liste`, `dagit.sh durum`) yakalamıyor.

**Öneri:** Mesajlarda tek bir çağrı adı kullan, ör. `DIVAN_CAGRI="divan dongu"`. `tur-kart.py`'yi `divan dongu …` üretecek şekilde düzelt; kartları önce kuru çalıştırmayla yenile. Etkin metinlerde ters tırnak içindeki `tur <alt-komut>` ve `dagit.sh <alt-komut>` kalıplarını arayan bir test ekle; GitHub `/tur` protokolünü bu testten muaf tut.

**Maliyet:** M (çoğu mekanik)

**Neyi bozabilir:** GitHub yorum protokolü (`/tur baslat`, `tur-github.sh:300-302` ve `:371`) dış bir sözleşmedir; değiştirilmemeli. `tur-sinav.sh` bazı çıktı metinlerini kontrol ediyor olabilir (doğrulanmadı).

## 3. Mimari boşluklar

"Üç mod" ayrımı yaşam döngüsü açısından doğru:
- **dagit:** tek atışlık devir.
- **dongu:** saatler süren orkestrasyon.
- **koru:** tedarik zinciri denetimi.

Tartışmaya açık olan koru. Bir tarayıcının, taradığı skill'lerden birinin içinde durması "denetlenenin denetçiyi barındırması" sorunu yaratır. Divan'ın kötü bir güncellemesi `selftest.sh` ya da `summarize.py`'yi de etkisiz bırakabilir. CLI'da mod olarak kalması iyi. Ancak taramada en azından divan klasörünün özetini (`git rev-parse HEAD` ve kirli ağaç denetimi) raporlaması önerilir.

dongu runner'ları ile dagit arka uçları aynı işi iki kez yapıyor: CLI çağırma, bekçi, olay akışından jeton sayma ve hata sınıflandırma. Çıkış kodu sözleşmesi ortak (0/2/3/5/6: `dagit.sh:50`, `runners/opencode.sh:4`). Ama sınıflandırma anahtar sözcükleri ayrışmış. `dagit.sh:414` "429" kodunu yakalıyor; `runners/opencode.sh:80` yakalamıyor, onun yerine "arrears" arıyor. dagit'in kendi içinde de dört kopya var: `dagit.sh:359-366`, `:411-416`, `:459-463` ve `:504-509`.

Ortak katman şu noktalarda tekrar ediyor:
- **Yol çözümleme:** dört farklı yöntem (bkz. Öneri 3).
- **Günlük ve kayıt:** dört kök (bkz. Öneri 6).
- **Doktor:** üç ayrı yer. `tests/doktor.sh` yüzeysel. Arka uçlardan yalnız `bl` ve `codex`'i denetliyor (`:11-12`). Üstelik `codex` için `command -v codex` bakıyor; oysa dagit önce `codex-app` kullanıyor (`dagit.sh:56-58`). `opencode`, `openclaw`, `agy` ve `claude` hiç denetlenmiyor. Bağlantı ve kurulum denetimi `tur-doktor.sh:752-822` içinde ve `tur-kayit.sh:39-43`'te. `divan doktor` bunları çağırmıyor. Yani "12/12 geçti", altı uygulamadaki bağlantıları kapsamıyor.
- **Sır tarama:** dagit'te istem kapısı var (rc=65, `dagit.sh:309-311`, `sir_tara.py`). dongu'nun Çinli modellere giden istemlerde aynı kapıyı kullanıp kullanmadığı doğrulanmadı; `sanitize_log.py` yalnız günlük temizliği gibi duruyor. Doğrulanırsa, birleştirmenin en değerli kazancı dongu runner'larının `dagit_yardim.py istem-kontrol` kullanması olur.
- **Yapılandırma:** dagit `DAGIT_*` ortam değişkenleri, dongu profilleri, koru `targets.txt` kullanıyor. Bunları birleştirmeyin; kapsamları farklı.

Birleştirilmesi gerekenler: yol çözümleme (`DIVAN_ROOT`), durum kökü, hata sınıflandırma ve OpenCode argüman katmanı (tek bir Python modülü ile bir kabuk parçası), ve doktor. `divan doktor`; `dagit.sh saglik` (varsayılanı jeton harcamaz, `dagit.sh:9`), `tur-doktor --kurulum` (`tur-sinav.sh:199` bunu kullanıyor) ve `koru oz-test` çağrılarını toplayan tek bir giriş olmalı.

Küçük temizlik: kökte `.gitignore` yok ve `tests/__pycache__/test_divan.cpython-313-pytest-9.0.3.pyc` git'e girmiş.

## 4. Hiç dokunulmaması gerekenler

- **Çıkış kodu sözleşmesi ve "yedeğe yalnız altyapı hatasında geç" kuralı** (`dagit.sh:50`, `:592`, `:685`). Kalite sorunu yüzünden sessizce başka modele geçilmesini engelliyor; Claude'un doğrulayıcı rolünü koruyor.
- **Devre kesici ve geçmişten öğrenen sıralama** (`dagit.sh:669-672`, `:682`, `:659-664`). `-m` verildiğinde sıralamaya dokunmaması, kullanıcının açık seçimini koruyor.
- **Salt okunur ihlal bekçisi** (`dagit.sh:485-530`). Git ağacının önce/sonra parmak izini karşılaştırıyor. Argon'un taslak yerine kayıt yayımlaması gibi olaylara karşı araç düzeyindeki izinden bağımsız ikinci bir güvence.
- **Sır izolasyonu.** Çalışan süreçlerin ortamından `env -u` ile anahtarlar çıkarılıyor (`:389`, `:489-490`). `alibaba_anahtari` dosyadan yalnız Qwen anahtarını alıyor (`:82-84`).
- **DEVİR ÇERÇEVESİ** (`dagit.sh:313-321`) ve bir dizinde dongu koşarken yazan hedefi reddeden `dizin_kapisi` (`:233-245`). Not: `dizin_kapisi` `pgrep -f 'tur-dongu'` ile çalışıyor; `tur-dongu.sh` yeniden adlandırılırsa bu kapı sessizce düşer.
- **`yonlendirme_denetle.py`** (JSON'u `dagit.sh` `case` etiketleriyle karşılaştırıyor) ve CockpitLLM kopyasının bayt bayt aynı kalmasını isteyen test (`tests/test_divan.py:55-63`).
- **Başlatıcının ince olması** (`divan:37-66`): içinde iş mantığı yok, yalnız `exec`. Modlar birbirinden bağımsız sınanabiliyor.
- **koru'nun kurulumu ve varsayılanı.** SkillSpector tam commit SHA'sıyla sabitlenmiş (`install.sh:7-8`, `:16`); varsayılan kip `--no-llm` (`scan.sh:2`, `:15`), yani içerik dışarı gitmiyor.
- **Profil dilbilgisi kapısı** (`profil-yukle.sh:8-20`, `profil-dogrula.py`): profiller `source` edilmeden önce doğrulanıyor. Ayrıca `tur-doktor.sh:752-822`'deki kurulum denetimi altı uygulamadaki bağlantıları ve eski adları tarıyor. Doğru yerde ama yanlış girişte; yalnız `divan doktor`'a bağlanmalı.

## 5. 90 günlük yol

1. **1. hafta (S):** Öneri 1 ve 2. Zehirli örneği ve iç SKILL.md'leri etkisizleştir, `yedek/` ve `arsiv/` klasörlerini depodan çıkar, `koru tek` hatasını ve göreli yol sorununu düzelt. Kök `.gitignore` ekle, `.pyc` dosyasını depodan çıkar. Hepsine test yaz.
2. **2-3. hafta (M, mekanik iş devredilebilir):** Öneri 7. Eski komut adlarını temizle ve bunları yakalayan testi ekle. `tur-kart.py`'yi düzelt; projelerdeki kartları önce kuru çalıştırmayla gözden geçirip yenile. GitHub `/tur` protokolüne dokunma.
3. **1. ay sonu (M):** Öneri 3 ve 6. Tek kök değişkeni, profillerde `${TUR_BECERI_KOK}`, `~/.local/state/divan` ve taşıma betiği. `divan doktor`'u dagit `saglik`, `tur-doktor --kurulum` ve koru öz-testini toplayan girişe çevir. Bu adımı döngüler dururken uygula.
4. **2. ay (M):** Öneri 4 ve §3. `modlar/ortak/` altında `opencode_argv`, hata sınıflandırma ve bekçi parçaları. Önce kurulu OpenCode sürümünü doğrula, sonra dongu'nun OpenCode runner'larını bu katmana taşı. dongu'nun istem sır kapısını doğrula; eksikse `istem-kontrol`ü bağla.
5. **3. ay (L):** Öneri 5. `hedefler.json` kaydı; `dagit.sh`'teki `case` blokları ve yedek zinciri bu kayıttan beslensin. SKILL tablosu ve CockpitLLM JSON'u buradan üretilsin. Tarihe bağlı ölü dallar silinsin. Başarı ölçütü: yeni bir model eklemek tek dosya ve bir test değişikliğiyle bitmeli.

Doğrulanamayanlar: kurulu OpenCode sürümü; ajan uygulamalarının skill'leri alt klasörlerde arayıp aramadığı; `~/.local/bin` ve uygulama bağlantılarının bugünkü durumu; dongu runner'larında sır kapısı olup olmadığı; `divan koru tek` hatası (komutu çalıştırma izni verilmedi, kodu okuyarak çıkardım).

--- dagit doğrulama: 62 iddia/referans denetlendi, 0 sorun ---
✓ tüm dosya:satır referansları ve SABİT=değer iddiaları kodla tutarlı
