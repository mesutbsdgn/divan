# Hedef ve model ayrıntıları

Bu dosyayı özel model, kota veya alternatif arka uç seçerken oku. İlk görev seçimi [SKILL.md](../SKILL.md) tablolarındadır. Diğer yerel model ayarları 10 Eki 2026 görünümüdür; Claude API kimlikleri 27 Eki 2026 Anthropic model kataloğundan kontrol edilmiştir. Çağrı öncesi erişimi ve gerçek CLI ayarını doğrula.

## Araştırma ve metin

- Kısa, verilmiş metin işinde `bl text chat --api responses --model deepseek-v4.1-flash --message "..." --max-tokens 400 --output json` doğrudan yoludur. 10 Eki tek cümle denemesinde `status=completed`, 90 girdi ve 121 çıktı tokenı görüldü; `--max-tokens 100` aynı görevde düşünme tokenları nedeniyle `status=incomplete` verdi. Bu sınırı evrensel sayı sayma: tamamlanma durumunu kontrol et.
- `dagit.sh ara`, OpenClaw + `qwen-token-plan/deepseek-v4.1-flash` kullanır. Yerel dosyaya erişmez. OpenClaw web arama sağlayıcısı bu kurulumda Ollama'ya işaret ettiği için kaynak keşfi yapamaz; yalnız bilinen URL'leri açabilir. Bağlamlı aramasız metin işinde kullan. Tek çağrıda uzun rapor isteme; yaklaşık 3.000 sözcüklük parçalara böl. 10 Eki tek cümle denemesi yaklaşık 50 bin girdi tokenı raporladığı için çok küçük işte doğrudan yolu tercih et.
- `quoteproof`, ayrı bir skill'dir. Yerel `~/.config/quoteproof/config.json` dosyasında 10 Eki 2026 itibarıyla `default_model=dsk`; `dsk` OpenCode modeli `qwen-token-plan/deepseek-v4.1-flash`, `dsk17` (20 Eki) `qwen-token-plan/deepseek-v4.1-flash-1017`, `qwen` modeli `qwen-token-plan/qwen3.8-flash`. OpenCode ortamında yalnız yerleşik `websearch` ve izin verilen okuma araçları açıktır. İş akışı kaynak ve alıntı denetimi yapar. Model/anahtar durumunu `python3 ~/.agents/skills/quoteproof/scripts/ayar.py` ile değerleri yazdırmadan kontrol et.
- Qwen 3.8 Flash tek güncel olgu için `bl text chat --api responses --model qwen3.8-flash --tool '{"type":"web_search"}' --message "..." --max-tokens 1200 --output json` yoluyla çağrılabilir. JSON `status` alanını ve URL'nin tamamını kontrol et; CLI çıkış kodu 0 iken `status=incomplete` görülebilir. Aramasız özet/çeviri için aynı model araçsız kullanılabilir. `dagit.sh ara` zincirinde Qwen bir yedektir; bu yol da OpenClaw'ın web arama sorununu çözmez.
- `dagit.sh haiku`, Claude Haiku 5.5 API kimliği `claude-haiku-5-5` ile yalnız `WebSearch` ve `WebFetch` çağırır. Dosya ve kabuk erişimi yoktur; `--effort` gönderilmez. API kredisi için `SKILL.md` içindeki `claude_api` yardımcı fonksiyonuyla çağır; bu fonksiyon Keychain kaydı yoksa çalışmayı durdurur ve yedeği kapatır.
- `DAGIT_CODEX_ARAMA=1 dagit.sh codex-oku`, Luna'nın sunucu tarafındaki canlı aramasını araştırma için açar. Kod işi için açma; kaynaklı raporda URL ve tarih iste, kritik iddiaları kaynağında doğrula.

## Kod ve Claude ajanları

- Genel yönlendirmeyi çağıran ajan [SKILL.md](../SKILL.md) iş tablolarından yapar. `dagit.sh oto-kod` yalnız DeepSeek v4.1 Flash (`kod`) ve GPT-6 Luna (`codex`) arasında eski orta kod seçimini yapar; `oto` geriye dönük uyumluluk adıdır. Güvenlik/sır, göç, eşzamanlılık, para/tutar, tenant izolasyonu, kişisel veri işaretleri; dört dosyadan fazla yol; 8.000 karakterden uzun istem veya açık `-e yuksek|xhigh|max` Luna'yı seçtirir. Seçilenin devre kesicisi kapalıysa ötekine geçer. Bu dar kod seçimi Sol, Sonnet, Haiku, Ollama veya Claude `Agent` modellerini seçmez.
- `dagit.sh kod` OpenCode üzerinde DeepSeek v4.1 Flash kullanır. Mekanik ve orta düzey kod için ilk adaydır. `deepseek-v4-pro-0813` yalnız kullanıcı özel talimat, yorum/inceleme veya rapor için açıkça istediğinde `DAGIT_YEDEK=0 dagit.sh kod -m qwen-token-plan/deepseek-v4-pro-0813 ...` ile kullanılır. `kod` yazabildiği için salt incelemede geçici depo kopyası ver ya da `kod-oku` kullan.
- `dagit.sh kod17` / `kod17-oku` (ya da herhangi bir hedefte `-m 1017`) modeli `qwen-token-plan/deepseek-v4.1-flash-1017` yapar. DeepSeek V4.1 Flash 1017 (`deepseek-v4.1-flash-1017`, 20 Eki 2026): V4.1 Flash'ın küçük güncellemesi. Üretici bildirimine göre akıl yürütme, kod, ajan işi ve görsel kıyaslarda belirgin iyileşme; görev süresi ve çıktı uzunluğu kısalır, yani aynı iş daha hızlı ve daha ucuz biter, performans-maliyet dengesi birden çok ajan altyapısında öne geçer. Kendi ölçümümüz bitene kadar varsayılan V4.1 Flash'tır; 1017 ikinci görüş, denetim ve hız/maliyet duyarlı işte seçilir, altyapı hatasında V4.1 Flash'a düşer. `kod17` zinciri: 1017 → V4.1 Flash → Luna; `kod17-oku`: 1017 → V4.1 Flash → Luna `codex-oku`. 20 Eki deneme: `kod17-oku` 21 sn, rc=0, doğrulama 0 sorun. OpenClaw (`ara -m 1017`) ve `bl text chat --model deepseek-v4.1-flash-1017` da tanımlı.
- `dagit.sh q4` / `q4-oku` (ya da `-m q4`): `qwen-token-plan/qwen4-max-preview`, Qwen4 Max Preview (12 Kas 2026 eklendi). Yalnız Token Plan; 1M bağlam, 393K çıktı (düşünme + yanıt ortak), metin + görsel + araç çağrısı (12 Kas sınandı, OpenCode ve OpenClaw rc=0). **Önizleme 25 Kas 2026 24:00 (UTC+8) sonra emekli** ([belge](https://www.alibabacloud.com/help/en/model-studio/qwen4-max-preview)); dagit o tarihten sonra kendiliğinden qwen3.8-max'e döner. Zincir: q4 → qwen3.8-max → Luna. `dagit.sh qmax` / `qmax-oku` (ya da `-m qmax`): `qwen-token-plan/qwen3.8-max`, zincir qmax → Luna. İkisi de varsayılan değildir.
- `dagit.sh codex` / `codex-oku`, GPT-6 Luna'dır. `dagit.sh sol` / `sol-oku`, GPT-6.1 Sol'a yönlenir. Sol'un son 60 dakikadaki sınırı `DAGIT_SOL_SAAT` (varsayılan 4) dolarsa ve model `-m` ile zorlanmamışsa Luna'ya geçer. `-m gpt-6.1-sol` bu korumayı aşabildiği için kota dengesinde kullanma. GPT-6 Sol (6.0) önceki sürümdür; `sol` hedefi GPT-6.1 Sol'dur.
- Sol'a ayrılmış iyi tanımlı zor işte `-e yuksek`, çapraz modül/çok adımlı işte `-e xhigh`, Xhigh'ın yetmediği kritik tekil işte `-e max` kullan. Luna'da High kapsamı net zor kod, Xhigh bağımlı çok dosyalı iş, Max Xhigh'ın yetmediği en kritik parça içindir. Bunlar görev eşleştirme önerileridir, başarı garantisi değildir. Resmi model sayfaları desteklenen eforları belirtir; topluluk yorumları Max'in ek yararı konusunda karışıktır: [GPT-6 Sol](https://developers.openai.com/api/docs/models/gpt-6-sol), [GPT-6.1 Sol](https://developers.openai.com/api/docs/models/gpt-6.1-sol), [Sol 6.0 deneyimleri](https://www.reddit.com/r/codex/comments/1wpasz8/anybody_not_having_a_bad_time_with_gpt_6_sol/), [Sol 6.1 High/Max tartışması](https://www.reddit.com/r/codex/comments/1wwnx0l/what_effort_do_you_use_sol_61_on_and_is_max_worth/).
- `dagit.sh sonnet` / `sonnet-oku`, Claude Sonnet 5.5 API kimliği `claude-sonnet-5-5` ile çağırır. Ön yüz/React, çok dosyalı düzenleme ve Codex'in takıldığı kod için uygundur. Yazma yalnız `-d` içinde; `-oku` salt okunur. API kredisi için `SKILL.md` içindeki `claude_api` yardımcı fonksiyonuyla çağır.
- `dagit.sh glm`, `kimi`, `k3` sırasıyla `ollama/glm-5.3-flash:cloud`, `ollama/kimi-k2.7-code:cloud`, `ollama/kimi-k3:cloud` ile `kod` altyapısını kullanır. Ana otomatik yedek zincirine ve `oto-kod` seçimine girmez; iş tablosunda kendi uzmanlık satırları vardır. GLM ön yüz/görsel döngü, Kimi K2.7 araç/MCP ağırlıklı kod, Kimi K3 büyük depo/uzun bağlam içindir. Ollama kotası düşük; kullanıcıya ikincil model kullanıldığını söyle. `-e` OpenCode varyantı tanımlı olmadığında etkisizdir; bağlam/başarım rakamlarını canlı doğrulamadan kesin kabul etme.
- `dagit.sh opus` / `opus-oku`, Claude Opus 5.5 API kimliği `claude-opus-5-5` ile çalışır. En zor kod, mimari karar, geniş depo incelemesi ve yetkili güvenlik denetimi için kullan. Yazma yalnız `-d` içinde; `opus-oku` salt okunur. Bu hedefte otomatik başka modele yedek yoktur.
- Claude API çağrıları, Keychain anahtarıyla `dagit.sh` üzerinden yapıldığında yerel tahmini maliyet defterine eklenir. `dagit.sh rapor` 98,00 $ başlangıç tutarından kalan yerel tahmini gösterir; bu Anthropic Console bakiyesi değildir ve dagit dışındaki kullanımı saymaz. Ayrıntı ve tahmin sınırı [SKILL.md](../SKILL.md) içindedir.
- API kredisi kullanmak için aşağıdaki tek çağrılık Keychain önekini ekle; Claude Code `-p` ortamda `ANTHROPIC_API_KEY` bulduğunda API anahtarını aboneliğe tercih eder:

  ```bash
  claude_api ~/.agents/skills/yonlendir/dagit.sh opus-oku -d /mutlak/proje/yolu "Mimariyi salt okunur incele."
  ```

- Fable 5.2 (`Agent` model `fable` veya `claude -p --model claude-fable-5-2`; 5.1'in (`claude-fable-5-1`) yerini aldı, fiyat $8 / $40 MTok, 1M bağlam) turlarca çözülemeyen iş, tersine mühendislik ve hipotez/deney döngüsü içindir. API anahtarını bu çağrıya da ortamdan verirsen API kredisi kullanılır. Temiz oda projelerinde yasak kaynakları ve yalnız gözleme dayalı hipotez kuralını isteme ekle; erişim kaydına modeli yaz. Güvenlik, ürün/mimari kararı ve son doğrulama çağıran ajanda kalır.

## Üst katman modellerin güçlü alanları (Fable 5.2 çizelgesi, 10 Kas 2026)

Kaynak: Anthropic'in Claude Fable 5.2 duyuru çizelgesi (üretici bildirimi; bağımsız doğrulanmadı, görüntüsü kullanıcıdan alındı). Karşılaştırılanlar: Fable 5.2, Fable 5.1, Opus 5.5, GPT-6 Astra, Gemini 4 Carbon. DeepSeek, Qwen, Haiku, Sonnet ve Luna/Sol çizelgede **yok**; onların sırası SKILL.md'deki önceki ölçümlerle kalır. Fable 5.2'nin API kimliği `claude-fable-5-2`: 10 Kas 2026'da Anthropic model belgesinde ve `GET /v1/models/claude-fable-5-2` yanıtında (`Claude Fable 5.2`) doğrulandı; `yonlendirme-kurallari.json` buna geçirildi. Not: Claude Code 2.1.295 bu kimliği kendi katalogunda tanımıyor (`unrecognized_model` uyarısı, 200k pencere varsayar); `[1m]` ekle ya da Claude Code'u güncelle.

| İş türü (ölçüt) | Fable 5.2 | Fable 5.1 | Opus 5.5 | GPT-6 Astra | Gemini 4 Carbon | Önde |
|---|---|---|---|---|---|---|
| Ajan kodlama (FrontierCode 2.0, xhigh) | 49,1 | 32,4 | 45,5 | 42,8 | 41,1 (medium) | Fable 5.2 |
| Ajan kodlama (FrontierSWE v2) | 69,9 | 56,3 | 62,3 | 65,5 | 61,2 | Fable 5.2 |
| İş akışı otomasyonu (AutomationBench) | 51,4 | 31,4 | 42,5 | 41,4 | **53,9** | Gemini 4 Carbon |
| Ajan bilimsel araştırma (Terminal-Bench-Science 0.1) | 74,6 | 52,6 | 58,7 | 68,1 | 64,8 | Fable 5.2 |
| Siber senaryo (CyScenarioBench) | 76,3 (Mythos 5.2) | 61,7 (Mythos 5.1) | 67,6 (korumasız) | 61 (GPT-6 Cyber) | — | Mythos 5.2 |
| CVE yeniden keşfi | 89,6 (Mythos 5.2) | 78,3 | 81,3 (korumasız) | — | — | Mythos 5.2 |
| Protein tasarımı (de novo, 24 sa) | 85,1 (Mythos 5.2) | 79,1 | 82,6 (korumasız) | — | — | Mythos 5.2 |
| Ajan web araması (WANDR) | 82,1 | 68,7 | 72,3 | — | — | Fable 5.2 |
| Bilgisayar kullanımı (OSWorld 2.1, çevrimdışı, kısmi) | 89,3 | 83,5 | 87,2 | 79,5 | 81,5 | Fable 5.2 |
| Robotik (RoboDojo Sim) | 64,9 | 27,6 | 39,4 | 29,8 | — | Fable 5.2 |
| Bilgi işi (AA-Briefcase v1.1, rubrik) | 66,1 | 61,5 | 61,2 | 52,0 | 61,8 | Fable 5.2 |
| Bilgi işi (AA-Briefcase v1.1, Elo) | 1785 | 1669 | **1800** | 1569 | 1611 | Opus 5.5 |
| Bilgi işi (Remote Labor Index, high) | 41,3 | 17,9 | 21,3 | 20,8 | — | Fable 5.2 |
| Çok alanlı akıl yürütme (HLE, araçlı) | 74,2 | 65,6 | 67,7 | 57,2 | — | Fable 5.2 |
| Grafik okuma (Chartography, araçsız) | 73,4 | 44,8 | 64,4 | 71,0 | 72,5 | Fable 5.2 |

Yönlendirmeye etkisi (Fable 5.2 kural sözleşmesine işlendi; diğer hedefler değişmedi):
- Fable 5.2 en zor ajan kodlama, uzun terminal/araştırma işi, ajan web araştırması, bilgisayar kullanımı, uzun bilgi işi ve grafik/tablo okuma için en güçlü katman. Fable 5.1'e göre sıçrama büyük: FrontierCode +16,7, RLI +23,4, Robotik +37,3, Grafik okuma +28,6 puan.
- Opus 5.5 bilgi işi Elo'da (1800) Fable 5.2'nin (1785) önünde, rubrikte geride; insan beğenisi sıralamasının önem taşıdığı yazı/rapor işinde geçerli seçenek kalır.
- İş akışı otomasyonunda (AutomationBench) Gemini 4 Carbon önde; `dagit.sh` hedefi yok, kullanıcı özellikle isterse harici olarak değerlendir.
- Siber güvenlik, CVE ve protein satırlarındaki Fable 5.2 değerleri aslında **Mythos 5.2** modelinindir; Mythos dagit/Agent ile erişilebilir değildir. Yetkili siber analiz Opus 4.8 / `opus-oku` yolunda kalır, saldırı tekniği istenmez.
- GPT-6 Astra'nın Luna/Sol ile ilişkisi çizelgeden anlaşılmaz; Luna ve Sol sırasını Astra puanlarına bakıp değiştirme.
- Hacimli ve ucuz işler (DeepSeek, Qwen, Haiku) bu çizelgeyle değişmez: üst katmana yalnız alttaki yetmediğinde çık.

## Alibaba görsel ve video

- `bl image generate` ve `bl image edit` yardım metni `qwen-image-3.0` varsayılanını gösterebilir; **aktif profil bunu ezer**. 10 Eki canlı çağrıda `bl config show` içindeki `default_image_model=wan2.7-image` uygulandı. Qwen-Image 3.0, `qwen-image-3.0-pro` veya `wan2.7-image-pro` gerekiyorsa model erişimini kontrol edip açıkça seç. Görselin içeriğini anlamak için `bl vision describe` varsayılanı `qwen3-vl-plus` olarak belgelenmiştir.
- `bl video generate` ve `bl video ref` yardım metni `wan3.0-video` varsayılanını gösterebilir; **aktif profil bunu ezer**. 10 Eki `default_video_model=happyhorse-1.1-t2v` ve çağrıdaki `[Model: happyhorse-1.1-t2v]` satırı görüldü. Wan 3.0 gerekirse erişimini kontrol edip açık seç; video düzenleme modelini de etkin profil ve komut çıktısından doğrula.
- Bunlar `dagit.sh` hedefi değildir. `bl image` komutları API anahtarı kullanır; metin `qwen-token-plan` kotasıyla aynı sayma. Kullanıcı model adı belirttiyse koru. Komut bayrakları ve güncel varsayılanlar için [bailian-gen](../../bailian-gen/SKILL.md), `bl <komut> --help`, kullanım/kota için `bl usage` ve `bl quota` kaynaklarını kullan. Medya brief'ine sır ve kişisel veri ekleme; üretilen dosya ve modeli raporla.
