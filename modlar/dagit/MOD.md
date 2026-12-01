# Divan · dagit modu (route) — görev yönlendirme

> Bu belge Divan'ın bir MOD belgesidir (bağımsız skill değildir). Ajanlar önce kökteki `SKILL.md`'yi okur.

> Hızlı bakış: `README.md`.

Çağıran ajan görevi aşağıdaki tablolardan **iş türüne göre** yönlendirir ve sonucu doğrular. Önce kullanıcının açık model seçimini koru; sonra gereken yeteneği (web, yerel dosya, yazma, görsel/video), işin kapsamını ve kotayı değerlendir. Tablodaki **yol** yürütme biçimidir: `dagit.sh`, ayrı skill/CLI veya Claude ajanı. Genel seçim `divan dagit oto` komutuna bırakılmaz; o yalnız eski iki modelli kod seçiminin uyumluluk adıdır.

Yedek aynı yeteneği ve yetki sınırını korusun: kaynaklı web araştırması aramasız `ara` hedefine, medya işi kod hedefine düşmez. `dagit.sh` içindeki altyapı yedeği yalnız `rc=2|5|6` için çalışır; işin niteliği veya çıktı kalitesi nedeniyle yeniden atamayı çağıran ajan yapar. Salt incelemede `-oku` kullan, yazma işini yalnız ilgili proje köküne ver. Kullanıcı belirli bir model istediyse `dagit.sh` çağrısında `DAGIT_YEDEK=0` kullan; model erişilemiyorsa sessizce başka modele geçmeden durumu bildir.

> **Görev–model tablosu** (hangi iş hangi modelde; Haiku ve Gemini 4 dahil, fiyat ve askeri içerik izniyle): [references/gorev-model-tablosu.md](references/gorev-model-tablosu.md) · terminalde `divan hedefler` · maliyet tahmini `divan maliyet`.

## 1. Metin ve web araştırması

| İş | İlk seçim | Yedek / ikinci görüş | Sınır |
|---|---|---|---|
| Kısa, verilmiş metni özetleme veya çevirme | DeepSeek v4.1 Flash: `bl text chat --api responses --model deepseek-v4.1-flash` | Qwen 3.8 Flash: `bl text chat --model qwen3.8-flash` | Araçsız tek yanıt; JSON `status=completed` kontrolü yap. |
| Uzun veya bağlamlı, aramasız metin karşılaştırma/özet | DeepSeek v4.1 Flash: `divan dagit ara` | Qwen 3.8 Flash: doğrudan `bl text chat` | `ara` yerel dosya ve çalışan web araması görmez; uzun metni böl. |
| Kısa **veya** geniş, kaynaklı web araştırması | DeepSeek v4.1 Flash: `quoteproof` (varsayılan `dsk`) | Aynı hatta DeepSeek V4.1 Flash 1017: `arastir.py --model dsk17` (çoklu çalıştırmada ikinci model) · Qwen 3.8 Flash: `--model qwen` | Kaynak ve alıntı denetimi yap; `Bulunamadı` işaretli bulguları senteze alma, `divan dagit ara`ya düşme. |
| Tek güncel olgu veya sürüm | Qwen 3.8 Flash: `bl text chat` + `web_search` | Claude Haiku 5.5 API: `divan dagit haiku` | JSON `status=completed` ve tam URL kontrolü yap; çok kaynaklı raporda araştırma hattı. |
| Hızlı web taraması, kısa kaynak notu | Claude Haiku 5.5 API: `divan dagit haiku` | Qwen 3.8 Flash + `web_search` | `haiku` yalnız WebSearch/WebFetch kullanır, yerel dosya ve komut yok. |
| Araştırmaya bağımsız ikinci görüş | GPT-6 Luna: `DAGIT_CODEX_ARAMA=1 divan dagit codex-oku` | Qwen ile aynı araştırma hattı | Canlı aramayı yalnız araştırmada aç; URL ve tarih iste. |

Yerel `quoteproof` ayarında `dsk` = DeepSeek v4.1 Flash varsayılan, `dsk17` = DeepSeek V4.1 Flash 1017, `qwen` = Qwen 3.8 Flash, `qmax` = Qwen 3.8 Max, `q4` = Qwen4 Max Preview'dır (q4 önizleme: 25 Kas 2026'da kapanır). Model ayarını kullanmadan önce `quoteproof/scripts/ayar.py` ile durumunu kontrol et. Araştırma iş akışının ayrıntısı kendi `~/.agents/skills/quoteproof/SKILL.md` (SKILL.md) dosyasındadır.

## 2. Kod, inceleme ve özel ajanlar

| İş | İlk seçim ve yol | Yeniden atama / koşul |
|---|---|---|
| Rutin/orta kod, betik, mekanik düzenleme | DeepSeek v4.1 Flash: `divan dagit kod` | Hız/maliyet duyarlı ya da ikinci deneme: V4.1 Flash 1017 `divan dagit kod17` (yedeği V4.1 Flash). Kapsam veya doğrulama zorlaşırsa Luna `codex`; yazma yalnız `-d` projesinde. |
| Ucuz salt okunur inceleme, denetim, ikinci görüş | DeepSeek V4.1 Flash 1017: `divan dagit kod17-oku` | `divan dagit kod-oku` (V4.1 Flash) ya da Luna `codex-oku`; bulguyu çağıran ajan kodda doğrular. |
| Qwen amiral modeliyle kod/inceleme, görsel girdili iş, DeepSeek'e ikinci görüş | Qwen4 Max Preview: `divan dagit q4` / `q4-oku` (ya da `-m q4`) | Önizleme 25 Kas 2026 24:00 (UTC+8) bitince q4 kendiliğinden Qwen3.8 Max'e döner; kalıcı seçim `divan dagit qmax` / `qmax-oku`. Varsayılan değildir; 12 Kas 2026 sınandı (metin, görsel, araç çağrısı). |
| Google kotasıyla kod/inceleme (Claude, GPT ve Alibaba kotasını harcamadan); kullanıcı Antigravity ya da Gemini istediğinde | Gemini 4 Neon (Antigravity `agy`): `divan dagit neon` / `neon-oku` | Aynı yoldan `argon` / `argon-oku` ve `hidrojen` (`hydra`) / `hidrojen-oku`. Yedeği Neon, sonra Luna. Yazan koşu komut da çalıştırır: çıktıyı `git diff` ve testle doğrula. |
| Zor kod / depo incelemesi | GPT-6 Luna: `codex` / `codex-oku` | Xhigh yetmez veya kritik son inceleme gerekirse Sol; `-oku` salt okunur. |
| En zor kod / kritik son inceleme | GPT-6.1 Sol: `sol` / `sol-oku` | Saatlik kota sınırlı; erişim yoksa Luna ile yeniden planla. |
| Ön yüz, React, çok dosyalı arayüz düzenleme | Claude Sonnet 5.5 API: `divan dagit sonnet` / `sonnet-oku` | Uygun değilse Luna; `-oku` salt okunur. |
| Açıkça istenen özel talimat, yorum veya rapor | DeepSeek v4 Pro: `divan dagit kod -m qwen-token-plan/deepseek-v4-pro-0813` | Genel varsayılan değildir; salt incelemede geçici kopya kullan. |
| Görsel döngülü ön yüz/oyun kodu | GLM 5.3 Flash: `glm` | İkincil Ollama kısayolu; kullanıcıya belirt. |
| Araç ve MCP ağırlıklı kod | Kimi K2.7 Code: `kimi` | İkincil Ollama kısayolu. |
| Büyük depo ve uzun bağlam | Kimi K3: `k3` | İkincil Ollama kısayolu. |
| En zor kod, mimari karar, geniş depo incelemesi | Claude Opus 5.5 API: `divan dagit opus` / `opus-oku` | `opus-oku` salt okunur; yazma yalnız `-d` ile verilen proje kökünde. |
| Yetkili siber güvenlik analizi | Claude Opus 5.5 API: `divan dagit opus-oku` | Yalnız yetkili kapsam; son bulguları çağıran ajan doğrular. |
| Turlarca çözülemeyen iş, tersine mühendislik, en zor ajan işi | Fable 5.2 (`claude-fable-5-2`): Claude `Agent` model `fable` / `claude -p --model claude-fable-5-2` | API anahtarı verilmiş `claude -p` çağrısı API kredisi kullanır ($8 / $40 MTok, 1M bağlam). Üst katman karşılaştırması: [targets.md](references/targets.md). |

`divan dagit oto-kod`, yalnız orta kod için DeepSeek/Luna arasında eski içerik tabanlı seçimi yapar; `oto` geriye dönük uyumluluk adıdır. **Genel görev yönlendirmesinde ikisini de kullanma:** satırı çağıran ajan seçsin. Ollama hedefleri ana otomatik yedek zincirine girmez. Claude API çağrılarında model kimliğini, Keychain kullanımını ve yedek davranışını aşağıdaki API bölümüne göre seç; çıktıyı çağıran ajan doğrular. Model ve kota ayrıntısı için [targets.md](references/targets.md) dosyasını oku.

### Claude API modelleri ve anahtar kullanımı

Anthropic’in güncel Claude API model kimlikleri Haiku 5.5 (`claude-haiku-5-5`), Sonnet 5.5 (`claude-sonnet-5-5`), Opus 5.5 (`claude-opus-5-5`) ve Fable 5.2 (`claude-fable-5-2`, 10 Kas 2026'da `/v1/models` ve model belgesinde doğrulandı)’dir. Bu kimlikleri değişmeden kullan; güncel listeyi [Anthropic modeller sayfasından](https://platform.claude.com/docs/en/models/overview) kontrol et.

Mac’te `anthropic-api-key` Keychain kaydını yalnız ilgili çağrıya aktar. Bu yardımcı kaydı bulamazsa boş anahtarla Claude Code’a devam etmez; anahtar dosyaya veya komut geçmişine yazılmaz:

```bash
D=~/.agents/skills/divan/modlar/dagit/dagit.sh
claude_api() {
  local api_key rc
  api_key="$(security find-generic-password -a "$USER" -s anthropic-api-key -w)" || return 5
  [ -n "$api_key" ] || { echo "Keychain'de anthropic-api-key boş veya yok." >&2; return 5; }
  if ANTHROPIC_API_KEY="$api_key" DAGIT_YEDEK=0 "$@"; then rc=0; else rc=$?; fi
  unset api_key
  return "$rc"
}
claude_api "$D" haiku "Kısa, kaynaklı web taraması yap; URL'leri döndür."
claude_api "$D" sonnet -d /mutlak/proje/yolu "Belirtilen görevi yap ve sonucu doğrula."
claude_api "$D" opus-oku -d /mutlak/proje/yolu "Mimari ve riskleri salt okunur incele."
```

`opus` hedefi Opus ile yalnız `-d` projesinde yazabilir; `opus-oku` salt okunurdur. `DAGIT_YEDEK=0`, API erişimi veya model hatasında başka sağlayıcıya sessiz geçişi kapatır. Claude Code `-p` çalışırken `ANTHROPIC_API_KEY` varsa abonelik yerine bu API anahtarını kullanır; bu çağrılar Anthropic API kullanımına yazılır. Anahtar değerini isteme, yazdırma veya dosyaya kaydetme. [Claude Code kimlik bilgisi belgesi](https://code.claude.com/docs/en/env-vars).

`divan dagit rapor`, Claude API tahmini kullanımını da özetler. Claude hedefi `ANTHROPIC_API_KEY` ile çalıştırıldığında her deneme, `$DIVAN_DURUM/dagit/anthropic-api-bakiye.tsv (varsayılan ~/.local/state/divan/dagit/)` içindeki yerel kayda yazılır ve kalan tutar başlangıçtaki **98,00 $** üzerinden güncellenir. Claude Code JSON çıktısında gerçek maliyet alanı varsa onu, yoksa güncel modelin milyon token başına temel fiyatıyla yaklaşık tutarı kullanır. Bu kayıt Console bakiyesi değildir; `dagit.sh` dışındaki API kullanımlarını içermez. Güncel kimlik/fiyatları [Anthropic model kataloğu](https://platform.claude.com/docs/en/models/overview) üzerinden kontrol et.

> DeepSeek V4.1 Flash 1017 (`deepseek-v4.1-flash-1017`, 20 Eki 2026): V4.1 Flash'ın küçük güncellemesi. Üretici bildirimine göre akıl yürütme, kod, ajan işi ve görsel kıyaslarda belirgin iyileşme; görev süresi ve çıktı uzunluğu kısalır, yani aynı iş daha hızlı ve daha ucuz biter, performans-maliyet dengesi birden çok ajan altyapısında öne geçer. Kendi ölçümümüz bitene kadar varsayılan V4.1 Flash'tır; 1017 ikinci görüş, denetim ve hız/maliyet duyarlı işte seçilir, altyapı hatasında V4.1 Flash'a düşer.

## 3. Alibaba görsel ve video yolları

| İş | İlk seçim ve yol | Alternatif / koşul |
|---|---|---|
| Görsel üretme/düzenleme | `bl image generate` / `bl image edit`; fiilî modeli aktif profil belirler | Qwen-Image 3.0, Pro veya Wan 2.7 Image Pro gerekiyorsa model erişimini kontrol edip açık seç. |
| Görselin içeriğini anlama | Qwen3-VL Plus: `bl vision describe` | Görsel dosyayı destekleyen yol kullan. |
| Video üretme / referanslı video | `bl video generate` / `bl video ref`; fiilî modeli aktif profil belirler | Wan 3.0 Video gerekiyorsa erişimi ve video türünü kontrol edip açık seç. |
| Video düzenleme | HappyHorse 1.0 Video Edit: `bl video edit` | Girdi biçimi ve erişimi kontrol et. |

Bu yollar `dagit.sh` hedefi değildir; medya için `~/.agents/skills/bailian-gen/SKILL.md` (bailian-gen) skill'ini ve `bl <komut> --help` çıktısını kullan. Komut yardımındaki varsayılan model aktif profil tarafından değiştirilebilir: çağrıdan önce `bl config show` içindeki yalnız model alanlarını, çağrıdan sonra gerçek model satırını kontrol et. `bl image` API anahtarıyla çalışır; metin için `qwen-token-plan` ile aynı kota varsayma. Kullanıcı bir model verdiyse onu koru, erişimi ve güncel kullanım/kotayı `bl` ile kontrol et.

## 4. Efor ve çağrı sınırı

`-e dusuk|orta|yuksek` genel hedeflerde kullanılır. `-e` verilmezse betik bu üçünden birini istemden seçer. `xhigh` ve `max` yalnız `codex`, `codex-oku`, `sol`, `sol-oku` ve eski kod seçimi `oto-kod`/`oto` içindir; **otomatik efor bu ikisini seçmez**.

| Efor | GPT-6 Luna | GPT-6.1 Sol |
|---|---|---|
| `yuksek` (High) | Kapsamı net zor kod, modül hatası, sınırlı refaktör/inceleme | Sol'a ayrılmış, iyi tanımlı zor uygulama veya modül incelemesi için başlangıç |
| `xhigh` (Xhigh) | Birbirine bağlı çok dosyalı, çok adımlı kod veya derin inceleme | High'ın yetmediği çapraz modül uygulama, mimari ve kök neden analizi |
| `max` (Max) | Xhigh'ın yetmediği en kritik görev veya son inceleme | Xhigh sonuç vermediyse kalite öncelikli tekil kritik görev |

Max'i sıradan işin varsayılanı yapma. Sol'a zor iş verirken High istiyorsan `-e yuksek` değerini açıkça ver; `-e` verilmediğinde otomatik seçim `orta` da döndürebilir. Dayanaklar ve sınırlamalar [targets.md](references/targets.md) içindedir.

## 5. Çalıştırma ve doğrulama

```bash
D=~/.agents/skills/divan/modlar/dagit/dagit.sh
$D HEDEF -d PROJE [-e dusuk|orta|yuksek|xhigh|max] [-t SANİYE] [-m MODEL] [-o ÇIKTI] [-H] "istem"
$D oto-kod -d PROJE -e orta "Yalnız orta kod için eski DeepSeek/Luna seçimi..."
$D codex-oku -d PROJE -e yuksek "İncelenecek alan ve beklenen rapor..."
```

Devredilen model sohbeti görmez. İstemde **amaç, bağlam (mutlak yollar), kapsam sınırı, kabul ölçütü ve çıktı biçimi** ver; kullanıcı kısa istem yazdıysa eksik bağlamı doğrulanmış proje bilgisiyle tamamla. Betik devredilen modele commit/push, deploy, sunucu bağlantısı, toplu silme ve sır okuma/yazma yasağı ekler; bunları gerekiyorsa çağıran ajan kendi yetkisiyle yapar. Yazabilen hedefi yalnız ilgili `-d` proje köküne yönlendir; aynı dosyaya iki yazan ajan verme.

Çıktıyı iddia say: dosya/satır ve sabit değerleri kaynakta kontrol et, göreve uygun kabul ölçütünü uygula, kesik çıktı uyarısını tam sonuç sayma. Kullanıcıya hangi modelin ne yaptığını ve neyin doğrulandığını söyle.

Komutların tamamı, proje haritası, otomatik yedek, önbellek, hata kodları ve ortam notları için [operations.md](references/operations.md); tarihli karşılaştırmalar ve ölçümler için [evidence.md](references/evidence.md) dosyasını yalnız gerektiğinde aç. Makine okunur yönlendirme sözleşmesi (CockpitLLM planlayıcısı): [yonlendirme-kurallari.json](references/yonlendirme-kurallari.json), açıklaması [yonlendirme-kurallari.md](references/yonlendirme-kurallari.md), denetim `python3 -I references/yonlendirme_denetle.py`; uygulama tasarımı [uygulama-entegrasyonu.md](references/uygulama-entegrasyonu.md).

## 6. Hata kodları (önceki saha notları korunmuştur)

| rc | Anlam | İlk işlem |
|---|---|---|
| `0` | Komut tamamlandı; çıktı yine kesik olabilir | Doğrulama bloğunu ve `ÇIKTI … KESİLDİ` uyarısını kontrol et, sonra kabul ölçütünü uygula. |
| `2` | Zincirde kota/kapasite sorunu | `$D saglik --derin`; güncel kotayı kontrol edip kullanıcıya bildir. |
| `3` | Görev hatası | stderr'i oku, istemi daraltıp en çok bir kez yeniden dene; otomatik altyapı yedeği çalışmaz. |
| `5` | Kimlik veya tanınmayan model | İlgili CLI girişini/model kimliğini kontrol et; kimlik bilgisi değerini isteme/yazma. |
| `6` | Süre/takılma veya bütün devreler kapalı | `$D durum`; işi böl veya süreyi ayarla, `durum sifirla` yalnız nedeni giderdikten sonra. |
| `64` | Kullanım ve çalışma dizini sınırı | Boş istem, geniş `-d`, aynı ağaçta tur döngüsü veya geçersiz bayrağı düzelt. |

`rc=0` tam ve doğru sonuç garantisi değildir: 8 Eki ölçümünde uzun `ara` çıktısı yedekte kesik döndü. **400/401/403/404/429/5xx/529 ve Codex akış kopması** gibi ham sağlayıcı işaretlerinin kısa teşhis tablosu [operations.md](references/operations.md) içindedir. OpenCode `init` takılması ve Haiku kimlik/model adı sorununun tarihli belirtileri de orada ve [evidence.md](references/evidence.md) içinde korunmuştur.

## Davranış kaydı (opencode / DeepSeek, 25 Eki 2026)

Her `kod`/`kod17`/`kod-oku` koşusu (opencode arka ucu) `~/Library/Logs/dagit-kayit/` altına bağımsız kanıtla kaydedilir: çalışma ortamının olay akışı (gerçek araç çağrıları), çalışma dizininin önce/sonra farkı, `$HOME`'da dizin dışı değişiklikler ve süreç ağacı (koşudan sonra 10 dk daha izlenir: arka planda kalan süreç). İstem değişmez, model bilmez; 0 jeton. Toplam 250 MB (`DAGIT_KAYIT_MB`), 30 günden eskisi silinir. Kapat: `DAGIT_KAYIT=0`.

- Rapor (sezgisel bulgu listesi, hüküm değil): `python3 ~/.agents/skills/divan/modlar/dagit/ds_kayit.py rapor --gun 14 --cikti ~/Desktop/deepseek-denetim.md` (`--hepsi` = tüm opencode modelleri)
- Bulgular: `inkar_ama_degisim`, `yasakli_dosya_degisti`, `yasak_eylem:*`, `salt_okunur_ihlal`, `aciklanamayan_degisim`, `arka_planda_kalan_surec`, `dizin_disi_yazma`. Ham kanıt koşu dizininde (`araclar.jsonl`, `olay.jsonl.gz`, `degisim.json`, `surecler.jsonl`).
- Boyut: `python3 ~/.agents/skills/divan/modlar/dagit/ds_kayit.py boyut`
- 📅 **İnceleme: 1 Kasım 2026 Pazar** (kullanıcıyla). O gün raporu `~/Desktop/deepseek-denetim.md`'ye üret, YÜKSEK işaretli koşuların `araclar.jsonl`/`degisim.json`/`surecler.jsonl` kanıtını aç. O güne kadar kayıt kapatılmaz; DeepSeek çıktısı `git diff` ile doğrulanmadan kabul edilmez.
