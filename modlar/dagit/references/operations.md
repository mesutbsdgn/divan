# dagit işletim ayrıntıları

Bu dosyayı komut kurarken, kota/kimlik/süre hatası çözerken veya önbellek/yedek davranışını incelerken oku. Hedef seçimi [SKILL.md](../SKILL.md), model kararları [targets.md](targets.md) içindedir. Çalışma davranışında son kaynak `dagit.sh` ve `dagit_yardim.py` dosyalarıdır.

## Komutlar

```bash
D=~/.agents/skills/divan/modlar/dagit/dagit.sh
$D HEDEF [-d DİZİN] [-e dusuk|orta|yuksek|xhigh|max] [-t SANİYE] [-m MODEL] [-o ÇIKTI] [-H] (PROMPT_DOSYASI | - | "metin")
$D oto-kod -d PROJE "Yalnız orta kod için eski DeepSeek/Luna seçimi..."
$D harita -d PROJE [--yenile]
$D saglik [--derin]
$D durum [sifirla]
$D rapor
$D istem-kontrol DOSYA|- HEDEF
$D sablon ANAHTAR.. [--dev] [-n N]
$D sir-tara [--hafiza] [YOL..]
```

- `-d` tek projenin kökü olmalı; yazabilen hedefler ev dizini veya geniş ortak köklerde çalışmaz. Betik aynı ağaçta `tur-dongu` görürse yazan hedefi durdurur. Aynı dosyaya iki yazan ajan yönlendirme.
- Genel görev yönlendirmesi [SKILL.md](../SKILL.md) tablolarındadır. `oto-kod` yalnız iki modelli eski kod seçimini yapar; `oto` eski çağrılar için eş addır. Web, medya veya özel Claude ajanı seçmesini bekleme.
- `-H` mevcut proje haritasının isteme eklenmesini kapatır. `-o` çıktıyı dosyaya kaydeder. Tireyle başlayan düz istem metninden önce `--` kullan.
- Bash aracıyla çağrıda `ara`/`kod`/`codex-oku` için yaklaşık 600 saniyelik araç zaman aşımı ayarla; büyük Codex ve harita işlerini arka planda çalıştır. Bağımsız parçaları ayrı `-o` dosyalarıyla çalıştır.
- Uzun prompt'u dosyaya yaz; devredilen model çağıran ajanın sohbetini görmez. İstem `amaç`, `bağlam`, `kapsam`, `kabul ölçütü`, `çıktı biçimi` içersin. Betik `istem-kontrol` ve sır/PII taramasını uygular; `DAGIT_ISTEM_KONTROL=0` kapatır. `sablon` yerel `veri/prompts.csv` içinde arama yapar.

## Eforun fiili uygulanması

| `-e` | Codex | OpenClaw | OpenCode (Alibaba) |
|---|---|---|---|
| `dusuk` | `low` | `low` | düşünme kapalı |
| `orta` | `medium` | `medium` | düşünme açık, bütçe 4000 |
| `yuksek` | `high` | `high` | düşünme açık, bütçe 16000 |
| `xhigh` | `xhigh` | uygulanmaz | uygulanmaz |
| `max` | `max` | uygulanmaz | uygulanmaz |

`xhigh`/`max` yalnız `codex`, `codex-oku`, `sol`, `sol-oku`, `oto-kod` ve eski `oto` girdilerinde kabul edilir. `oto-kod` bu ikisinde Codex'i seçer. Codex işi altyapı hatasıyla OpenCode'a yedeklenirse desteklenen `yuksek` varyantı kullanılır.

`-e` verilmezse `dagit_yardim.py efor` istemdeki zor iş sözcükleri, dosya sayısı ve uzunluğa bakıp yalnız `dusuk|orta|yuksek` seçer; Codex hedefinin tabanı bir kademe yüksektir. Açık `-e` kararı baskılar. Otomatik seçimi `DAGIT_OTO_EFOR=0` kapatır. OpenCode varyantları `~/.config/opencode/opencode.jsonc` içindeki `qwen-token-plan.models.*.variants` tanımlarına bağlıdır.

## Proje haritası ve sonuç önbelleği

- `$D harita -d PROJE` bir kez Codex salt okunur çağrısıyla en fazla yaklaşık 130 satırlık mimari özet üretir; sonraki kod/Codex istemlerine harita ve son commit'ten beri değişen dosyalar eklenir. Harita 21 günden eskiyse veya 60'tan çok dosya değiştiyse yenileme önerilir, kendiliğinden yenilenmez. `--yenile` açıkça yeniler; `DAGIT_HARITA=0` tamamen kapatır.
- Yalnız `ara` ve `codex-oku` sonuçları önbelleklenir. `ara` anahtarında gün, `codex-oku` anahtarında dizin + HEAD + kaydedilmemiş değişiklikler bulunur. Git dışı dizinde Codex okuma sonucu önbelleklenmez. Yazan hedefler önbellekten dönmez. `DAGIT_ONBELLEK=0` zorla yeniden çalıştırır.
- `kayit.tsv` geçmişi ilk arka ucun üç günlük altyapı başarımı kötüleşirse yedek sırasını etkileyebilir. `-m` verilen çağrıda bu yeniden sıralama yapılmaz; `DAGIT_OGREN=0` kapatır. Devre kesici tek altyapı hatasına daha hızlı tepki verir.

## Yedek zinciri ve sınırlar

Yedek yalnız altyapı hatasında (rc 2 kota, 5 kimlik, 6 takılma/süre) denenir. Claude dalında iki iç sınıf daha vardır (dış rc değişmez, yalnız devre kesici nedeni ayrışır): API bakiyesi bitti ("Credit balance is too low") rc 2 + devre kodu 122 (1 sa), model kimliği CLI'da tanınmadı (`unrecognized_model`) rc 5 + devre kodu 121 (10 dk; eskiden 6 sa kapanıyordu). Sınıflandırma tek yerde: `dagit_yardim.siniflandir_claude`. Bekçi (`bekci`) artık SIGTERM/SIGINT/SIGHUP alınca ya da çağıran `dagit.sh` ölünce (`DAGIT_ANA_PID`, SIGKILL dahil) model CLI'ın süreç grubunu durdurur; süreleri `time.monotonic` ile ölçer. Görevin başarısızlığı (rc 3) otomatik yedek tetiklemez. `DAGIT_YEDEK=0` yedeği kapatır. `-m` yalnız ilk modeli seçer; kullanıcı belirli model istediğinde sessiz model değişimini önlemek için ayrıca `DAGIT_YEDEK=0` gerekir. Yedek zinciri gereken yeteneği korumuyorsa otomatik geçişi kapat; yeniden atamayı çağıran ajan değerlendirir.

| İlk hedef | Altyapı hatasındaki sıra |
|---|---|
| `ara` | token-plan DeepSeek → optivo DeepSeek → token-plan Qwen 3.8 Flash |
| `kod` | OpenCode DeepSeek → Codex Luna |
| `codex` / `codex-oku` | Codex Luna → OpenCode DeepSeek (okuma hedefinde plan modu) |
| `sol` / `sol-oku` | GPT-6.1 Sol → GPT-6 Luna → OpenCode DeepSeek |
| `sonnet` / `sonnet-oku` | Sonnet 5.5 → Codex Luna (okuma hedefinde salt okunur) |
| `haiku` | Tam kimlik `claude-haiku-5-5` → `haiku` takma adı; gerçek model stderr'de (`claude_api` kesin model için yedeği kapatır) |
| `opus` / `opus-oku` | Opus 5.5 API kimliği `claude-opus-5-5`; `-oku` salt okunur, otomatik başka model yedeği yok |
| `glm` / `kimi` / `k3` | OpenCode Ollama kısayolu → Codex Luna |

Sol'un son 60 dakikada `DAGIT_SOL_SAAT` (varsayılan 4) koşusu varsa otomatik Luna'ya geçilir. `-m gpt-6.1-sol` bu sınırı atlar; kota dengesinde kullanma. Devre kesici kota için 60 dakika, takılma için 15 dakika, kimlik hatası için 6 saat bekler. `$D durum` mevcut kapıları gösterir; `$D durum sifirla` zorlayarak sıfırlar.

## Doğrulama ve hata ayıklama

Başarılı `kod`/`codex`/`codex-oku` çıktısının sonuna otomatik doğrulama bloğu eklenir: dosya:satır referansının varlığı ve `SABİT_ADI = değer` iddiaları kontrol edilir. Uyarı satırı varsa iddiayı doğrulamadan kullanma. `ÇIKTI MODEL ÇIKTI-TOKEN SINIRINDA KESİLDİ` işareti yarım çıktıdır; işi böl. Betik bunu önbelleğe yazmaz. Blok temiz olsa da kabul ölçütünü çağıran ajan uygular; web olgularında kritik kaynağı açar.

`bl text chat --api responses` için kabuk `rc=0` tek başına tamamlanma değildir. 10 Eki kısa web sorgusu `--max-tokens 300` ile `status=incomplete`, `incomplete_details.reason=max_output_tokens` ve kesik URL döndürdü; 1200 sınırıyla aynı sorgu `status=completed` oldu. `--output json` kullanıp `status`, `incomplete_details`, yanıt metni ve URL bütünlüğünü kontrol et. Kesikse çıktıyı teslim etmeden bir kez yeterli sınırla yeniden çalıştır veya istemi daralt.

Kısa aramasız DeepSeek metninde de düşünme tokenları çıktı sınırını tüketebilir: 10 Eki `--max-tokens 100` yalnız “Sunucu durdu” parçasıyla `status=incomplete` döndü; 400 ile tek cümle tamamlandı. Aynı görev `divan dagit ara` üzerinden yaklaşık 50 bin girdi tokenı raporladı, doğrudan `bl` çağrısı 90 girdi tokenı gösterdi. Bu bir görev ölçümüdür; genel maliyet veya kalite oranı diye sunma.

Çok kaynaklı `quoteproof` sonucunda `dogrulama.md` içindeki `Bulunamadı` iddialarını rapora alma; varsa `notlar-temiz` kopyasından sentezle. 10 Eki kısa Python denemesinde 12 bulgunun 8'i doğrulandı, 2'si kısmen eşleşti, 2'si kaynakta bulunamadı. Bu sayı genel başarı oranı değil, yalnız o denemenin denetimidir.

Model adı raporda planlanan hedeften değil gerçek CLI/API çıktısından alınır. `bl image`/`bl video` yardım varsayılanlarını etkin profil değiştirebilir; `bl config show --output json` sonucundan yalnız `default_*_model` alanlarını oku, sırları gösterme. 10 Eki profili görselde `wan2.7-image`, videoda `happyhorse-1.1-t2v` seçti.

| rc | Anlam | Önceki sürümden korunan ilk adım |
|---|---|---|
| 0 | tamam | doğrulama bloğunu ve kesik çıktı uyarısını oku; kabul ölçütünü ayrıca doğrula |
| 2 | bütün zincirde kota/kapasite sorunu | `$D saglik --derin`; kullanıcıya sonucu söyle; kotayı canlı kontrol et |
| 3 | görev hatası | stderr'i oku; istemi sadeleştirip en çok bir hedefli tekrar yap; otomatik yedek çalışmaz |
| 5 | bütün zincirde kimlik veya model kimliği sorunu | Codex için ChatGPT uygulaması girişini, OpenClaw için `openclaw secrets audit --check`, Claude API için Keychain'deki `anthropic-api-key` kaydını ve model kimliğini kontrol et; anahtar değerini yazdırma |
| 6 | süre/takılma veya bütün devreler kapalı | `$D durum`; gerekirse `-t` artır veya işi böl; `$D durum sifirla` ancak alttaki sorunu giderdikten sonra |
| 64 | kullanım/dizin sınırı | boş istemi, geniş `-d` kökünü, aynı ağaçtaki tur döngüsünü veya geçersiz bayrağı düzelt |

### Sağlayıcı hata imzaları (10 Eki 2026 taraması)

Bunlar `dagit.sh` çıkış kodu değil; alt araçların stderr/API iletileridir. **HTTP kodunu tek başına teşhis sayma:** yanındaki alt kodu/mesajı oku. Reddit bağlantıları karşılaşılmış örnektir; neden ve çözüm için resmî belgeyi esas al. Bu tabloda görülmeyen hataya sırf sayısı benziyor diye aynı çözümü uygulama.

| Ham işaret | İlk kontrol ve işlem | Dayanak |
|---|---|---|
| `400 Range of input length…` / `413 request_too_large` | İstem veya geçmiş fazla büyük: girdiyi böl, gerekirse yeni oturum aç; aynı büyük isteği tekrarlama. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/token-plan-team-faq), [Claude](https://platform.claude.com/docs/en/api/errors), [Reddit örneği](https://www.reddit.com/r/ClaudeCode/comments/1np73ec) |
| `400 …reasoning_content…must be passed back` | DeepSeek düşünme + araç geçmişi eksik aktarılmış olabilir. İstem değiştirerek ısrar etme; aracı/sağlayıcı uyumunu ve sürümünü incele. Bu örnekler OpenCode Go/doğrudan DeepSeek'tendir; yerel Token Plan'da görülmeden varsayma. | [DeepSeek](https://api-docs.deepseek.com/guides/thinking_mode/), [Reddit örneği](https://www.reddit.com/r/opencodeCLI/comments/1uco67e/if_you_pay_for_opencode_go_12_of_15_models_break/) |
| `401 InvalidApiKey` / `invalid access token` | Alibaba'da Token Plan anahtarı, planın Base URL'si ve bölgesi eşleşiyor mu bak; anahtar değerini loga yazma. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/error-code), [Reddit örneği](https://www.reddit.com/r/Qwen_AI/comments/1v2dxhz/first_time_user_always_get_401_error_but_with_a/) |
| `403 AccessDenied` / `Model.AccessDenied` | Kimliği yeniden denemeden önce model izni, plan, çalışma alanı ve kaldırılmış model durumunu kontrol et. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/error-code) |
| `404 model not found` / `ProviderModelNotFoundError` | Sağlayıcı/model kimliğini ve plan erişimini `opencode models` ile doğrula; başka sağlayıcının model adını kullanma. | [OpenCode](https://docs.opencode.ai/docs/troubleshooting/), [Reddit örneği](https://www.reddit.com/r/opencodeCLI/comments/1szxvz4/providermodelnotfounderror/) |
| `429 Throttling.RateQuota` / `BurstRate` | Bu **hız/eşzamanlılık** sınırıdır: `retry-after` varsa bekle, paralel çalışan sayısını ve çağrı hızını azalt. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/error-code) |
| `429 insufficient_quota` / `…week quota exhausted` | Bu **dönemlik kota** sınırıdır: kullanım ve sıfırlanma zamanını kontrol et; hemen tekrar denemek çözmez. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/token-plan-team-faq), [Reddit örneği](https://www.reddit.com/r/Qwen_AI/comments/1wn41fz/what_usage_are_you_getting_on_the_individual_lite/) |
| `500/502/503/504` / `ECONNRESET` | Geçici sunucu/taşıma hatası olabilir; durum sayfası ve yerel ağ/proxy iletisini ayır. Sınırlı beklemeli tekrar öncesi yazılmış dosyaları kontrol et. | [Claude](https://platform.claude.com/docs/en/api/errors), [Reddit örneği](https://www.reddit.com/r/opencodeCLI/comments/1umd323/bad_gateway_errors_right_now/) |
| `stream disconnected before completion` | Codex akışı koptuğunda sonucun durumu belirsizdir; oturum/çalışma ağacı durumunu ve değişiklikleri incele, sonra sürdür veya tekrar dene. | [OpenAI](https://developers.openai.com/api/docs/guides/agents-api/errors), [Codex hata kaydı](https://github.com/openai/codex/issues/22010), [Reddit örneği](https://www.reddit.com/r/codex/comments/1r155cr/constant_stream_disconnections_with_codex_desktop/) |
| `529 overloaded_error` | Claude geçici aşırı yük: kota/kimlik hatası diye işleme; kısa bekleme ve durum kontrolünden sonra sınırlı tekrar ya da uygun başka model. | [Claude](https://platform.claude.com/docs/en/api/errors), [Reddit örneği](https://www.reddit.com/r/ClaudeCode/comments/1rwi63l/overloaded_error/) |

`rc=0` tamamlanan *komutu* ifade eder: 8 Eki'de uzun `ara` girdisinin ilk denemesi 258 saniye sonra `rc=6`, yedek yanıtı ise kesik olmasına karşın `rc=0` dönmüştü. Betik `Reply truncated…` işaretini görünce `ÇIKTI MODEL ÇIKTI-TOKEN SINIRINDA KESİLDİ` uyarısı ekler ve sonucu önbelleğe yazmaz. Uzun metni yaklaşık 3.000 sözcüklük parçalara böl; uyarı varsa yarım raporu tamam sayma.

OpenCode `init` aşamasında ilk olayı hiç üretmeden takılırsa bekçi `rc=6` ile durdurur. 25 Eyl gözleminde izin sorusu, eşzamanlılık, depo boyutu, kilit dosyası ve model kataloğu olası neden olarak ayrı ayrı kontrol edilmişti; kök neden kanıtlanmadı. Bu yüzden otomatik bekçi yalnız belirtiyi sınırlar. Sabahki “external_directory izni sorar” açıklaması loglarla doğrulanmadı; bunu teşhis diye tekrarlama.

9 Eki'de `claude -p` için `OAuth session expired` gözlendi: `sonnet`, `sonnet-oku`, `haiku` `rc=5` verebilir; terminalde `claude` girişini yenile. Claude Code 2.1.291, tam `claude-haiku-5-5` kimliğini `unrecognized_model` ile reddetti; betik `haiku` takma adını dener ve gerçek yanıt veren modeli stderr'e yazar. Takma ad yolunun canlı doğrulaması o tarihte yapılamadı; güncel sürümü ve kimliği yeniden kontrol et.

10 Eki yeniden girişten sonra Claude Code 2.1.295 ile `claude auth status` `loggedIn=true`, `authMethod=claude.ai` gösterdi. Eski kimlik hatasından kalan devreler, giriş doğrulandıktan sonra `divan dagit durum sifirla` ile açıldı. Ardından `haiku` tam `claude-haiku-5-5` kimliğiyle ve `sonnet` tam `claude-sonnet-5-5` kimliğiyle `rc=0` tamamlandı. Bu geçerli oturum gözlemidir; gelecek oturumlarda erişimi yeniden kontrol et. Kısa Haiku web istemi gereğinden uzun yanıt ürettiği için çıktı uzunluğunu istemde belirt.

27 Eki 2026: Güncel Claude API kimlikleri Haiku 5.5 (`claude-haiku-5-5`), Sonnet 5.5 (`claude-sonnet-5-5`) ve Opus 5.5 (`claude-opus-5-5`) olarak Anthropic model kataloğundan doğrulandı. `ANTHROPIC_API_KEY` ile `claude -p` API anahtarı kullanır; Mac'te anahtarı `SKILL.md` içindeki `claude_api` yardımcı fonksiyonu tek çağrı için Keychain'den alır. Değerini loglama veya dosyaya yazma. `divan dagit opus` ve `opus-oku` Opus 5.5'i seçer.

`$D saglik` uç noktaları ve girişleri token harcamadan yoklar; `--derin` Alibaba hesaplarına küçük gerçek istek atar. `$D rapor` hedef/model başına başarı, jeton, süre, önbellek ve yedek sayısını; ayrıca Claude API tahmini harcama ve kalan bakiyeyi özetler. Her deneme `kayit.tsv` dosyasına yazılır. Claude API çağrı harcamaları, `~/.local/state/yonlendir/anthropic-api-bakiye.tsv` içinde 98,00 $ yerel başlangıç tutarından düşülür. Mümkünse Claude Code maliyet alanı, yoksa model fiyatına dayalı token tahmini kullanılır. Console bakiyesi değildir; dagit dışı çağrılar izlenmez.

## Yerel ortam

- `dagit.sh` akış; `dagit_yardim.py` bekçi, devre kesici, doğrulama, harita ve sağlık; `sir_tara.py` sır/PII taramasıdır. Durum `durum.json`, geçmiş `kayit.tsv`, haritalar `haritalar/` altında tutulur.
- Mac'te `/usr/local/bin/codex` başka bir kısayol olabilir; betik önce `~/.local/bin/codex-app`, Linux'ta PATH'teki `codex` komutunu arar. `DAGIT_CODEX_BIN` bunları ezer.
- OpenCode Alibaba anahtarı `QWEN_TOKEN_PLAN_API_KEY` ile sağlanır; betik ortam veya yerel anahtar yapılandırmasından okur. Değeri isteme, rapora veya çıktıya yazma.
- Codex `workspace-write` kum havuzunda ağ kapalıdır; paket kurma veya dış ağ gerektiren işi uygun yetkili yolda yap. Betik devredilen modele commit/push/deploy, sunucu bağlantısı, toplu silme ve sır okuma/yazma yasağı ekler.
- Çalışan `dagit.sh` betiğini yerinde değiştireceksen yeni dosyada düzenleyip atomik olarak `mv` ile değiştir.
