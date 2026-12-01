# dongu · 5.43.1

`dongu`, uygulayıcı ile bağımsız inceleyiciyi dosya köprüsü üzerinden sırayla çalıştırır.
Her turda raporu, açık sorunları ve sonraki promptu taşır. Otomatik koşuda tur, süre,
token ve maliyet tavanlarıyla durur; izinli yolları ve proje kapılarını kullanır.
`tur` komutu ve eski `~/.agents/skills/divan/modlar/dongu` bağlantısı korunur.

İki biçimi vardır:

- **Elle:** Bir ajanın raporunu başka bir ajan doğrular; `SKILL.md` kurallarıyla
  `CURRENT_STATE.md`, `ACIK_SORUNLAR.md` ve sonraki promptu günceller.
- **Otomatik:** `divan dongu baslat` uygulayıcı ve inceleyici adaptörlerini çağırır. Kod kipinde
  izinli değişiklikleri ve inceleme kayıtlarını yerel commit'lere alır. `TUR_COMMIT=0`
  otomatik kaydı kapatır. Yayın ayrı bir kullanıcı işlemidir.

## Giriş komutları

| Komut | İşlev |
|---|---|
| `divan dongu liste` | Kayıtlı projeleri gösterir. |
| `divan dongu gorev PROJE "görev" --kuru` | Görev için profil, geçici defter, kabul ve başlatma komutunu gösterir. |
| `divan dongu gorev --dizin DİZİN "görev" --kabul "KOMUT"` | Kayıtlı profil olmadan tek görev başlatır. |
| `divan dongu gorev … --izin sinirli\|dontAsk\|bypassPermissions\|acceptEdits\|default\|manual` | Varsayılan `sinirli`: `dontAsk` + sabit açık araç listesi; listelenmeyen komut reddedilir. `default` eski adının CLI karşılığı `manual` olur. |
| `divan dongu gorev --temizle [--uygula] [--gun N] [--hepsi]` | Eski görev profillerini önizler; `--uygula` ile siler. |
| `divan dongu baslat PROJE [N]` | Hazır profil ve köprüyle en fazla N tur çalıştırır. |
| `divan dongu faz PROJE N` | N yol haritası fazını kapatmayı hedefler. |
| `divan dongu devral PROJE` | Son rapordan köprü işaretçisini hizalar. |
| `divan dongu yol PROJE` / `divan dongu harita PROJE durum` | Defteri gösterir. |
| `divan dongu dur PROJE` | Koşan turun ardından temiz duruş ister. |
| `divan dongu ikili PROJE` | Model ve adaptör kombinasyonunu gösterir. |
| `divan dongu doktor --ozet` / `divan dongu doktor --kurulum` | Proje ve kurulum sorunlarını bildirir. |
| `divan dongu sinav` | Sahte CLI ile yerel sözleşme sınavlarını çalıştırır. |
| `divan dongu surum` | Sürüm ve kurulum yollarını gösterir. |

## Yol haritası hazırlamadan tek görev

```bash
divan dongu gorev --dizin /yol/depo "Negatif adet girişini reddet" --kabul "npm test" --kuru
divan dongu gorev --dizin /yol/depo "Negatif adet girişini reddet" --kabul "npm test"
divan dongu gorev PROJE "Hatalı toplam hesabını düzelt" --uygulayici sonnet --inceleyici luna --tur 3 --kuru
divan dongu gorev --dizin /yol/depo "Tarih dönüşümünü düzelt" --izinli "src tests" --kabul "make test"
```

`--kuru` dosya yazmaz, model çağırmaz, kabul komutunu çalıştırmaz. Kabul verilmezse
`package.json` içindeki gerçek `test` betiği, `Makefile` içindeki `test` hedefi veya
pytest yapılandırması/test dosyaları aranır. Tespit edilemezse komut durur ve
`--kabul "KOMUT"` ister. Genel test paketinin görevin davranışını kapsadığını kullanıcı
değerlendirir; özel bir kabul komutu vermek mümkündür.

Gerçek koşu temiz bir git ağacı ve mevcut HEAD ister. `main`/`master` veya detached
HEAD üzerinde yeni bir `tur/gorev-*` dalı açar. Proje adı verilirse profil katı
yükleyiciden geçer; kilitli veya dilbilgisi bozuk profil başlamaz. `--dizin` profil
gerektirmez. Ürün kapsamı kayıtlı profilden, dizin kipinde git'teki üst düzey ürün
yollarından gelir; `--izinli` ile açıkça seçilebilir/daraltılabilir. Görev metni yalnız
`.tur-gorev/GOREV.md` dosyasına yazılır; kabuk komutuna dönüşmez.

Her görev ayrı bir profil kökü kullanır: `TUR_PROFILLER` verilmişse onun altında
`gorev-*`, aksi halde `~/.tur-gorev/profiller/gorev-*`. Skill'in `profiller/` dosyaları
değiştirilmez. Ana `YOL_HARITASI.md` korunur. Tek fazlı görev defteri
`.tur-gorev/YOL_HARITASI.md` olur; `TUR_YOL_HARITASI` bu dosyayı gösterir.
Önceki aktif prompt varsa `.tur-gorev/ONCEKI_ACTIVE_TURN.md` içinde korunur.
Mevcut `.tur-gorev` üzerine yazılmaz; devam etmek için çıktıdaki profil diziniyle
`TUR_PROFILLER=/görev/profil/dizini divan dongu baslat GOREV… 3 --faz 1` kullanılır.

Görev modunda proje adı ve değişmezler, Blok A dondurulmadan önce bir kez doldurulur;
sonraki turlarda aynı baytlar donmuş dosyadan geri yüklenir. Görev Blok B'si,
en az iki farklı davranışın mutasyon manifestini ve ham log yolunu ister.
Uygulayıcı commit durumu beyan etmez; commit sürücü tarafından atılır.

Claude uygulayıcıya verilen sabit araçlar: `Read`, `Edit`, `Write`, `Glob`, `Grep`,
`Bash(bash .tur-gorev/kabul.sh)`, `Bash(git status)`, `Bash(git diff)`,
`Bash(git diff --check)`, `Bash(git log -5 --oneline)`. Görev veya kabul metninden
ek kural üretilmez. `TUR_CLAUDE_IZINLI_ARACLAR` JSON dizisidir; runner her girdiyi
ayrı argv olarak `--allowedTools` bayrağına geçirir. Örneğin profil satırı
`TUR_CLAUDE_IZINLI_ARACLAR='["Read","Bash(bash .tur-gorev/kabul.sh)"]'` olabilir;
mevcut katı profil dilbilgisi değişmez. `divan dongu baslat/faz/devral` profillerine yeni
varsayılan uygulanmaz. `--kuru` ve başlatma çıktısı gerçek kipi ve tam listeyi gösterir.
`--izin bypassPermissions` açık tercih olarak kalır; bütün komutlar onaysızdır,
ayrı dal ve `TUR_IZINLI_YOLLAR` komutları veya depo dışı erişimi sınırlamaz.
Diğer kiplerde de CLI'ın Read/Edit/Write yetkileri ve izinli kabul/test kodu yerel
kullanıcı yetkisiyle çalışır. Bu araç listesi ağ, sır veya dosya sandbox'ı sağlamaz.

Uygulayıcı `.tur-gorev/mutasyon.json` dosyasını yazar. Örnek biçim (gerçek ürün
dosyaları ve tek eşleşen dizeler seçilmelidir):

```json
{"surum":1,"mutasyonlar":[
  {"davranis":"negatif-adet","dosya":"src/app.py","bul":"adet < 0","degistir":"adet < -1","beklenen":"kirmizi"},
  {"davranis":"bos-ad","dosya":"src/app.py","bul":"not ad.strip()","degistir":"False","beklenen":"kirmizi"}
]}
```

`MIN_MUTASYON = 2`, `MAX_MUTASYON = 12`. Farklı davranış adları ve farklı değişiklikler
gerekir; anlamsal davranış ayrımını inceleyici değerlendirir. Hedef, izinli tracked
normal ürün dosyası olmalı; test/köprü/symlink/depo dışı dosya kabul edilmez.
`bul` tam dizesi HEAD'de yalnız bir kez eşleşmeli; aynı/örtüşen ürün bölgesi,
no-op veya eksik manifest geçmez.

İnceleyici raporu `reports/INCELEME_TurNN.md` olur; `*_raporu.md` ve
`ACTIVE_REPORT.md` uygulayıcıya ayrılmıştır. Sürücü yanlış adlandırılmış incelemeyi
başlığından veya inceleyici sırasında yazılan içerik imzasından ayırır; dosyayı
taşımadan/silmeden sayımdan çıkarır ve günlüğe yazar. İmza kaydı
`reports/.tur-rapor-rolleri.json` içindedir. Aynı yola uygulayıcı yeni içerik yazarsa
eski imza onu dışlamaz. Doktor, devral ve ikiz onarımı aynı rol ayrımını kullanır.

`divan dongu gorev --temizle` yalnız önizler. Varsayılan olarak 7 günden eski, görevi bitmiş
veya proje kökü artık bulunmayan görev profilleri adaydır. `--gun N` yaşı değiştirir;
`--hepsi` yaş/durum koşulunu kaldırır. Silme için ayrıca `--uygula` gerekir.
Proje depolarındaki `.tur-gorev/` kayıtları korunur.

Başlatıcı kapı kitini mevcut `divan dongu baslat` yoluyla hazırlar. Asgari kitin bağsız modül
ölçümü, ürün kökleri tanımlanana kadar kapalıdır; durumu `divan dongu kapi durum PROJE` gösterir.
Sürücü inceleyiciden önce kullanıcı/tespit kabul komutunu HEAD'in ayrı ve başlangıçta
temiz bir git worktree'sinde ölçer (**rc=0**). Her mutasyon ayrı bir temiz HEAD
worktree'sinde uygulanır ve kabulün **rc>0** olması gerekir. Canlı kalan mutant,
süre aşımı, kirli ürün/manifest/kabul veya HEAD uyuşmazlığında mühür `devam` kalır.
Mutant hedefi eski baytlarına döner; hash ve geri-alma diff'i denetlenir.
`reports/gorev-muhur-son.json` güncel kanıt yolunu gösterir: `olcum.json`,
`manifest.json`, `mutasyon.json`, `M*/stdout.txt`, `stderr.txt`, `mutasyon.diff` ve
`geri-alma.diff`. İnceleyici bu sürücü ölçümünü kanıt kabul eder; manuel tekrar gerekmez.
Nihai mühür profil kökündeki kayıtla HEAD/ürün/sözleşme/kanıt hash'lerini doğrular;
ölçüm sonrası uyuşmazlıkta `DONGU_BITTI` hükmünü kaldırır. İnceleyicinin köprü
güncellemeleri ürün kirliliği sayılmaz; ürün, kabul ve manifest bu istisnaya girmez.
Ölçüm worktree'leri profil kökünün
`olcumler/` dizininde kanıt olarak korunur; disk kullanımı zamanla artar.
Görev kapanmadan döngü durursa `divan dongu gorev` çıkış kodu `1` ve devam komutu verir;
mevcut `divan dongu baslat` çıkış davranışı değişmez.

Görev mührü bir işletim sistemi sandbox'ı değildir. Kabul komutu kullanıcı tarafından
çalıştırılmasına izin verilen yerel koddur; mutlak yol/dış hizmet kullanan bir komutun
neyi ölçtüğü komutun içeriğine bağlıdır. Bağımlılık kurulmaz. HEAD worktree'sinde
bulunmayan `.venv/bin/python` gibi göreli yorumlayıcılar yerine `python3 -m pytest …`
kullanılabilir; ölçüm PATH'i ana deponun `.venv/bin` dizinini de içerir.

Varsayılan görev tavanları: **3 tur, 30 dakika, 400000 token, 5.00 USD**. Bütçe denetimi
tamamlanan turdan sonra yapılır; bunlar tek model çağrısını anında kesen sınırlar değildir.
Yeşil kabul ve bütün mutantların paylaştığı mühür kabul süresi **600 saniye**;
süre aşımı kırmızı mutasyon sayılmaz. `sonnet` Claude adaptörünü,
`luna` Codex `gpt-6-luna` modelini seçer; `motor:model` yazımı da desteklenir.
Modelin erişilebilirliği proje doktorunun mevcut envanter denetimine tabidir.

## Yerel doğrulama

```bash
bash scripts/tur-sinav.sh
python3 -I kapilar/kapsam_test.py
# Ayrı runner sözleşmesi; kanıt dizini yeni/boş olmalı:
python3 -I scripts/runner-sozlesme-test.py "$PWD" /tmp/dongu-runner-kanit
bin/tur doktor --ozet
bin/tur doktor --kurulum
```

Ana sınav yeni görev/kapanış sınavını da çağırır. Sınavlar sahte CLI kullanır;
model/ağ çağrısı yapmaz. Yalıtılmış fikstürlerde yerel git commit/worktree işlemleri
gerçekten yürür. Ana sınavın kanıtlarını tutmak için `TUR_SINAV_TUT=1` kullanılabilir.
Gerçek model/CLI doğrulaması (18 Eki 2026): varsayılan `sinirli` izinle (dontAsk + sabit araç listesi)
Sonnet 5.5 + Luna, çok dosyalı karmaşık bir görevi 2 turda tamamladı; sürücü mutasyon ölçümüyle
mühürledi, bağımsız 29 maddelik doğrulayıcı 29/29 verdi. Araç kuralı eşleşmesi bu koşuda çalıştı
(uygulayıcı kabul komutunu koşturabildi, liste dışı komutlar reddedildi).

## Ajan kayıtları

18 Ekim 2026'da aşağıdaki `dongu` bağlantıları `~/.agents/skills/divan/modlar/dongu` köküne bağlı
olarak doğrulandı. Güncel kontrol: `divan dongu doktor --kurulum`.

| Ajan | Skill bağlantısı |
|---|---|
| Claude | `~/.claude/skills/divan/modlar/dongu` |
| Codex | `~/.codex/skills/divan/modlar/dongu` |
| OpenCode | `~/.config/opencode/skills/divan/modlar/dongu` |
| OpenClaw | `~/.openclaw/skills/divan/modlar/dongu` |
| Antigravity | `~/.gemini/antigravity/skills/divan/modlar/dongu` |

Kanonik kılavuz [SKILL.md](SKILL.md), künye ve sürüm geçmişi [ABOUT.md](ABOUT.md),
çalışan sürüm [VERSION](VERSION) dosyasındadır.
