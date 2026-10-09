---
name: dagit
description: Görev dağıtıcı — Claude merkez ajandır; işi parçalara böler, ucuz/abonelikli parçaları başka modellere devreder, sonucu doğrular. Aramasız metin işi (özet, çeviri, verilen metinden karşılaştırma) → OpenClaw + DeepSeek v4.1 Flash; web araması ÇALIŞMAZ (OpenClaw'ın arama sağlayıcısı Ollama): çok kaynaklı araştırma → `arastir-ogren` skill'i, tek olgu/sürüm → `bl text chat --api responses --tool '{"type":"web_search"}'`. Basit kod, betik, test yazımı, mekanik düzenleme, boilerplate → OpenCode + DeepSeek v4.1 Flash (Alibaba token planı). Daha zor kod, ikinci görüş, depo incelemesi → Codex GPT-6 Luna. Zor durumlar (turlarca ilerlemeyen iş, tersine mühendislik) → Fable 5.1; siber güvenlik analizi → Opus 4.8. İkincil (Ollama, açıkça çağrılır): glm → ön yüz/görsel döngü, kimi → araç/MCP ağırlıklı ajan kodu, k3 → büyük depo/1M bağlam. Düşünme gücü görev başına seçilir (-e dusuk|orta|yuksek); takılma/kota durumunda otomatik yedeğe geçer. Kullanıcı "devret", "dağıt", "ucuz modele ver", "token harcama", "Codex'e/GLM'e/DeepSeek'e yaptır" dediğinde veya bir iş çok sayıda mekanik düzenleme içerdiğinde KENDİLİĞİNDEN kullan (birden fazla web araması gerektiren iş → `arastir-ogren`). Mimari karar, belirsiz gereksinim, güvenlik, deploy ve son doğrulama Claude'da kalır.
---

# dagit — görev dağıtıcı (v2, 25 Eyl 2026)

Amaç Claude kotasını korumak. Claude **planlar, böler, yazar (prompt), doğrular**; ağır ama basit
işi başkası yapar. Devredilen modellerin kotası Claude'dan ayrıdır (Alibaba token planı, ChatGPT aboneliği).

```bash
D=~/.agents/skills/dagit/dagit.sh
$D HEDEF [-d DİZİN] [-e dusuk|orta|yuksek] [-t SANİYE] [-m MODEL] [-o ÇIKTI] [-H] (PROMPT_DOSYASI | - | "metin")
$D harita -d PROJE [--yenile]   # proje haritası (bir kez; sonra otomatik eklenir)
$D saglik [--derin]             # arka uçları yokla (varsayılan 0 token; --derin ~15 token/hesap)
$D durum [sifirla]              # devre kesici
$D rapor                        # kayıt özeti
$D istem-kontrol DOSYA|-  HEDEF      # istem eksiği yoklaması (0 token; devirde otomatik, ≥2 eksikte stderr'e yazar; DAGIT_ISTEM_KONTROL=0 kapatır)
$D sablon ANAHTAR.. [--dev] [-n N] | sablon --tam NO   # yerel prompts.csv grep (0 token, çıktı ≤8 satır; yalnız istenince)
$D sir-tara [--hafiza] [YOL..]   # yerel sır/PII (40 desen) + hafıza tutarlılık taraması; 0 token, dosyaya yazmaz, değeri basmaz. istem-kontrol da kullanır; ≥60 KB girdi + sonnet/codex-oku → 'grupla' uyarısı (DAGIT_GIRDI_KB)
```

**Bash aracıyla çağırırken:** `ara`/`kod`/`codex-oku` için `timeout: 600000`; büyük `codex` ve `harita`
için `run_in_background: true`. Tireyle başlayan prompt metninden önce `--` koy.

## 1. Yönlendirme tablosu

> **`ara` ve web araması (8 Eki 2026):** `ara` çalışanı OpenClaw'dır; OpenClaw'ın `tools.web.search` sağlayıcısı **ollama**'dır
> (yerel `127.0.0.1:11434`) ve kullanıcının Ollama üyeliği yok → `ara` **web araması yapamaz**: kaynak keşfedemez, yalnız
> bildiği URL'leri `web_fetch` ile açar, çıktı yine düzgün görünür. `dagit.sh saglik` bu arka ucu yoklamaz. Web için:
> çok kaynaklı araştırma → `arastir-ogren` skill'i (OpenCode + Exa `websearch`, yedek `bl` yerleşik arama; Ollama gerekmez);
> tek olgu/sürüm → `bl text chat --api responses --model qwen3.8-flash --tool '{"type":"web_search"}' --message "…"`.
> `ara` yalnız aramasız metin işinde kullanılır.
>
> **`ara` çıktı ve girdi sınırı (8 Eki 2026, ölçüldü):** tek çağrıda ~32 bin jetondan uzun çıktı veremez; 80 KB'lık girdide ilk hesap 258 sn takıldı (rc=6),
> yedek hesapta çıktı sınırda KESİLDİ ve rc=0 döndü (yarım rapor başarı sandı). `dagit.sh` artık "Reply truncated…" ibaresini görünce çıktıya
> **"⚠ ÇIKTI MODEL ÇIKTI-TOKEN SINIRINDA KESİLDİ"** bloğu ekler ve çıktıyı önbelleğe YAZMAZ. Uzun metni bölümlere ayırıp iste (≲ 3.000 sözcük/çağrı);
> çok uzun sentezde `codex-oku`.

| Hedef | Koşum + model | Ne için | Ne için DEĞİL | Varsayılan efor |
|---|---|---|---|---|
| `ara` | OpenClaw → DeepSeek v4.1 Flash (Alibaba) | **aramasız** metin işi: verilen metinden özet, çeviri, yeniden yazım, karşılaştırma | **web araması (çalışmaz: arama sağlayıcısı Ollama)** → `arastir-ogren`/`bl`; **yerel dosya** (erişimi yok), kod | dusuk |
| `kod` | OpenCode → DeepSeek v4.1 Flash (Alibaba) | küçük dosya/betik, test, mevcut dosyada düzenleme, mekanik toplu değişiklik; **orta düzey kod da (`-e orta`) — varsayılan tercih** | çok dosyalı mimari, ince hata ayıklama | dusuk |
| `codex` | Codex → GPT-6 Luna, yazma yalnız `-d` içinde, ağ yok | net tanımlı ZOR kod (`-e yuksek`), modül hata düzeltme, refaktör | paket kurma, deploy | orta |

**Orta düzey kod kuralı (27 Eyl 2026, kullanıcı): `oto` hedefi karar verir.** Orta düzey kod işini `dagit.sh oto -d … istem` ile ver; betik istemi inceler ve seçer:
- **Codex** — güvenlik/sır/şifreleme, göç/alembic, eşzamanlılık, para-tutar/kur hesabı, tenant izolasyonu, KVKK/kişisel veri işaretleri; 4'ten fazla farklı dosya yolu; 8000+ karakterlik istem; ya da `-e yuksek`.
- **DeepSeek v4.1 Flash (`kod`)** — geri kalan orta düzey işler (tek modül düzeltmesi, belgeye göre alan/parametre uyumu, bilinen desende bağlayıcı/test, küçük-orta ön yüz).
- Seçilenin devre kesicisi kapalıysa öteki kullanılır; karar stderr'e yazılır (`dagit/oto: seçim=… (neden)`). Açıkça `kod` ya da `codex` verilirse o kullanılır.
- `kod` görev hatası (rc=3) verirse ikinci denemeyi `codex -e orta` ile yap.
| `codex-oku` | Aynı model, **salt okunur** | depo analizi, ikinci görüş, inceleme | dosya değiştirme | orta |
| `sol` | Codex → **GPT-6.1 Sol**, yazma yalnız `-d` içinde | EN ZOR kod: mimari, çok dosyalı mantık, Luna'nın takıldığı iş | rutin/mekanik iş (kota israfı) | orta |
| `sol-oku` | Aynı model, **salt okunur** | kritik inceleme, son ikinci görüş | geniş tarama (Luna/DeepSeek yapsın) | orta |
| `sonnet` | Claude Code `claude -p` → Sonnet 5.5 (`claude-sonnet-5-5`), yazma yalnız `-d` içinde | Codex'in takıldığı orta-zor kod, ön yüz/React, çok dosyalı düzenleme | deploy, push | orta |
| `sonnet-oku` | Aynı model, **salt okunur** (Read/Grep/Glob + git log/diff/grep) | inceleme, ikinci görüş | dosya değiştirme | orta |
| `haiku` | Claude Code `claude -p` → **Haiku 5.5** (`claude-haiku-5-5`; tanınmazsa takma ad `haiku`), yalnız **WebSearch + WebFetch** (dosya/komut yok) | hızlı, ucuz **web araştırması**: kısa kanıt notu, güncel durum taraması, ilk keşif; çıktıyı `arastir-ogren` biçiminde istersen `dogrula.py` ile doğrulanır | kod, yerel dosya, derin çok kaynaklı rapor (→ `arastir-ogren`) | orta |
| `glm` *(ikincil)* | OpenCode → Ollama `glm-5.3-flash:cloud` (= `kod -m ollama/glm-5.3-flash:cloud`) | **ön yüz/React/oyun (görsel döngü), uzun bağlamlı orta kod** — bkz. §1b | ana yük, hacimli mekanik iş | dusuk |
| `kimi` *(ikincil)* | OpenCode → Ollama `kimi-k2.7-code:cloud` | **çok adımlı araç/MCP çağıran ajan işi, uzun soluklu kodlama**; Codex/DeepSeek takılınca ikinci deneme | 256K üstü bağlam, ana yük | dusuk |
| `k3` *(ikincil)* | OpenCode → Ollama `kimi-k3:cloud` | **büyük depo (1M bağlam), çok dosyalı analiz, derin araştırma/sentez, görsel destekli iş** | rutin iş (en ağır model, kota yükü yüksek) | dusuk |
| `fable` *(Claude tarafı)* | Fable 5.1 — `Agent` aracı `model: "fable"` (arka planda) ya da `claude -p --model claude-fable-5-1` | **zor durumlar**: turlarca ilerlemeyen iş, tersine mühendislik/şifre-kodlama çözümü, çok adımlı hipotez-deney döngüsü, diğer modellerin iki kez başaramadığı iş | basit iş (Claude kotasından yer) | — |
| `guvenlik` *(Claude tarafı)* | Opus 4.8 — `claude -p --model claude-opus-4-8` ya da `Agent` aracına aynı talimat | **siber güvenlik**: tehdit modeli, kod güvenlik incelemesi, entitlement/sandbox/izin analizi, gizlilik manifesti, ağ yüzeyi (IPP/Bonjour/9100), sızma testi planı (yalnız yetkili hedef) | saldırı aracı üretimi, yetkisiz hedef | — |

**Devretme (25 Eyl dersi):** görsel kalite isteyen iş (patent/teknik çizim, arayüz tasarımı, sunum
görseli) devredilmez ya da yalnız taslak olarak devredilir; Codex iki denemede de kullanılabilir çizim
üretemedi, Claude elle koordinatlı SVG ile çözdü.

**Fable / Opus 4.8 kuralları (27 Eyl 2026, kullanıcı kararı):** ikisi de Claude kotasından yer; yalnız
tabloda yazan durumlarda kullan. Arka planda koştur, yazma dizinini scratchpad ile sınırla, çalışan
bir tur döngüsünün ağacına yazdırma. Çıktıları diğerleri gibi iddiadır: Claude testle doğrular.
Temiz oda projelerinde (ör. PROJEE) promptta yasak kaynakları ve "hafızadan gelen sürücü bilgisini
kullanma, her hipotezi gözlemden türet" kuralını açıkça yaz; erişim kaydına model adını işle.

**Claude'da kalanlar:** netleştirme, mimari/ürün kararı, güvenlik, sır/anahtar, git commit/push, deploy,
geri alınamaz işlem, devredilen çıktının son doğrulaması. 2-3 satırlık düzeltme de Claude'da kalır.

### 1b. Ollama ikincil modelleri (30 Eyl 2026, kullanıcı kararı)

**Ana ağırlık değişmedi:** DeepSeek/Qwen (Alibaba token planı) ve GPT (Luna/Sol). `glm`/`kimi`/`k3` otomatik
zincire ve `oto` seçimine GİRMEZ; yalnız aşağıdaki alanda açıkça çağrılır, kullanıcıya söylenir (Ollama kotası
düşük, kayan pencere ~2712 istek). Üçü de düşünmesi kapatılamayan modeller → çıktı token'ı yüksek; `-e` yok sayılır
(OpenCode'da varyant tanımlı değil). Yazma yalnız `-d` içinde; altyapı hatasında yedek Luna.

| Hedef | Model | İyi olduğu alan (Sonnet 5.5 araştırması, 30 Eyl) | Bağlam |
|---|---|---|---|
| `glm` | glm-5.3-flash (Z.ai, 320B/18B aktif MoE, çok kipli) | ajan kodlaması; **ön yüz/oyun/3B — çıktıyı görüp düzeltme döngüsü**; görsel belge okuma; uzun oturum. Z.ai: DeepSWE v1.1 63.4, Terminal-Bench 2.1 84.3 (üretici bildirimi; bağımsız ölçüm çelişkili). Yavaş (~45 tok/sn) | 1M |
| `kimi` | kimi-k2.7-code (Moonshot, K2.6 tabanlı kod modeli) | **çok adımlı araç çağırma / MCP ortamları** (MCP Atlas 76.0, MCP Mark 81.1), uzun soluklu gerçek dünya kodlaması, 10+ dil; K2.6'dan ~%30 az düşünme token'ı | 256K |
| `k3` | kimi-k3 (Moonshot, 2,8T/104B aktif, çok kipli) | **çok uzun kodlama işi, büyük depo**; araştırma/bilgi sentezi (BrowseComp 91.2, GPQA 93.5); görselleştirme; DeepSWE 67.5 | 1M |

Kullanım sırası: ön yüzde önce `sonnet`, ucuz alternatif `glm`; araç/MCP ağırlıklı ajan işinde `kimi`;
Luna'nın bağlamına sığmayan büyük depo analizinde `k3`. Kıyas sayıları üretici bildirimi; Türkçe başarımı
ve Ollama Cloud'daki fiili bağlam doğrulanmadı. Kaynaklar: ollama.com/library/{glm-5.3-flash,kimi-k2.7-code,kimi-k3},
github.com/MoonshotAI/Kimi-K3, docs.z.ai.

### GPT kotası dengesi (30 Eyl, ChatGPT Plus)

Öncelik GPT'de ama Sol'un **saatlik** kotası dar, Plus'ın **haftalık** kotası ortak. Dağılım:
- **DeepSeek (`kod`, `ara`)**: mekanik, hacimli, tekrarlı iş — varsayılan ilk tercih.
- **GPT-6 Luna (`codex`, `codex-oku`)**: net tanımlı orta-zor kod, depo analizi — GPT işinin çoğu.
- **GPT-6.1 Sol (`sol`, `sol-oku`)**: yalnız en zor parça ya da son kritik inceleme. `sol` son 60 dk'da
  `DAGIT_SOL_SAAT` (vars. 4) koşu dolunca kendiliğinden Luna'ya düşer; `-m gpt-6.1-sol` bu tavanı aşar, kullanma.
- **Sonnet 5.5 (`sonnet`)**: ön yüz/React ve Codex'in takıldığı iş.
- **Ollama (`glm`, `kimi`, `k3`)**: ikincil; yalnız §1b'deki alanlarda, açıkça. Ana yük DeepSeek/Qwen + GPT.
Her Codex çağrısı ~27k sabit girdi token'ı taşır: küçük işleri tek istemde birleştir.

### 1b-2. Araştırma için Luna: `DAGIT_CODEX_ARAMA=1` (8 Eki 2026)

Codex'in `exec` komutu `-c 'web_search="live"'` ile **OpenAI tarafındaki yerleşik canlı web aramasını** kullanabilir (sandbox ağı kapalı kalır, arama
sunucu tarafında çalışır). `dagit.sh` bunu eskiden hiç geçirmiyordu; Luna'ya araştırma vermek imkânsızdı. Artık:

```bash
DAGIT_CODEX_ARAMA=1 DAGIT_ONBELLEK=0 dagit.sh codex-oku -d DİZİN -e orta -t 2400 -H -o rapor-luna.md BRIEF.md
```
- Yalnız **araştırma** için aç; kod işinde gereksiz (arama sonucu güvenilmez içeriktir, talimat değildir).
- Ölçüm (askeri İHA brief'i): **134 sn**, 577k girdi / 13k çıktı jetonu, 30 URL (14'ü resmî), 8/8 başlık. Aynı brief'te DeepSeek çalışanları 98 URL ve daha çok rakam
  buldu ama 2 çalışan çöktü; Luna ise büyük bir gelişmeyi (ABD CCA üretim sözleşmesi) atladı → **ikisini karşılaştır**, biri diğerinin boşluğunu gösterir.
  Ayrıntı ve karma hat: `~/.agents/skills/arastir-ogren/SKILL.md` "Ajan seçimi".
- Brief'e kaynak kalitesi ve tarih kuralı yaz (arama bir ajansın kendi haber derlemesini bile getirebilir: ilk sınamada `haberler.com` çıktı): resmî > sektör
  basını > ajans > diğer, her olguya URL + yayın tarihi, "iddia/doğrulanmadı" etiketi, bulamadığını "bulunamadı" yaz. Şablon: `arastir-ogren/references/ortak-brief-sablonu.md`.
- Raporu `arastir-ogren/scripts/rapor_olc.py` ile ölç, kritik 5-8 iddiayı kaynağında aç (önbellekteki tam sayfayı oku; kısa `--ara` ifadesi yanlış olumsuz verebilir).

### 1c. Görsel/video üretimi (dagit → `bl`)

Görsel/video işinde dagit **metin tarafı**dır: brief'i netleştirir, modelin/araştırmanın hazırladığı **prompt'u
ve kapsamı sabitler**; gerçek medyayı `bl` (bailian-gen) üretir. Devredilen model sohbeti görmediği için prompta
yalnız gerekli, **anonimleştirilmiş kurmaca brief** konur — kişisel veri, kaynak belge ve sır taşınmaz.

| İş | Komut | Model (katalog ID) |
|---|---|---|
| Görsel üretim / düzenleme | `bl image generate` / `bl image edit` | `qwen-image-3.0-pro` (Qwen-Image-3.0-Pro) ya da `wan2.7-image-pro` (Wan2.7-Image-Pro) |
| Video (text/image-to-video) | `bl video generate` | `wan3.0-video` (CLI varsayılanı) |
| Referanslı video | `bl video ref` | `wan3.0-video` |
| Ayrı video düzenleme | `bl video edit` | `happyhorse-1.0-video-edit` |

- **Model/flags teyidi:** kullanıcı model verdiyse **değiştirme**; kimlik, bayrak ve erişilebilirlik
  `bl <komut> --help` ve `~/.agents/skills/bailian-gen/reference/{image,video}.md`'den okunur, elle uydurulmaz.
  `bl image generate` varsayılanı `qwen-image-3.0`'dir; Pro'lar `--model` ile açıkça verilir.
- **Onay:** kullanıcı bu konuşmada açıkça istediyse onay beklemeden yürüt; istemediyse bailian-gen onay
  kuralıyla bir kez sor. Gerçek maliyet/kota verisi `bl usage` / `bl quota` ile okunur, **uydurulmaz**.
- **Üretim sonrası rapor:** çıktı dosya sayısı, kullanılan model, çıktı dizini/yolu ve doğrulama.
  Video çıktısı 2-10 sn'dir; birleştirme/uzun montaj `ffmpeg`'te (bailian-gen `assets/video-postprocessing.md`).

## 2. Düşünme gücü (-e) — görev başına seç

| Efor | Ne zaman | Codex | OpenClaw | OpenCode (Alibaba) |
|---|---|---|---|---|
| `dusuk` | arama, özet, mekanik düzenleme, boilerplate, tek dosyalı basit iş | low | `--thinking low` | düşünme kapalı |
| `orta` | normal kod, depo analizi, birkaç dosyalı değişiklik | medium | medium | `enable_thinking`, bütçe 4000 |
| `yuksek` | çok dosyalı mantık, zor hata, eşzamanlılık/sayısal doğruluk, inceleme | high | high | `enable_thinking`, bütçe 16000 |

OpenCode varyantları `~/.config/opencode/opencode.jsonc` → `qwen-token-plan.models.*.variants`
(25 Eyl sınandı: yuksek → reasoning>0, varsayılan → 0). Yüksek efor daha çok token yakar; varsayılanı
bırakmak çoğu iş için doğrudur.

## 3. Prompt yazma kuralları (devredilen model sohbeti GÖRMEZ)

1. **Amaç** tek cümle. 2. **Bağlam**: mutlak yollar, fonksiyon adları, sürüm, proje kuralları.
3. **Kapsam sınırı**. 4. **Kabul ölçütü** (çalışacak komut + beklenen sonuç). 5. **Çıktı biçimi**.

Betik her promptun başına güvenlik çerçevesini ekler (commit/push/deploy yok, silme yok, sır yok,
dosya:satır ve sabit adını AYNEN yaz). Uzun promptları dosyaya yazıp yolunu ver.

## 4. Proje haritası (token tasarrufu)

`codex-oku` her koşuda depoyu baştan okuyordu (koşu başı 250-500 bin token). `$D harita -d PROJE`
bir kez Codex ile ~130 satırlık mimari özet çıkarır → `haritalar/<depo>.md` (depo DIŞINDA, git'e girmez).
Sonra `kod`/`codex`/`codex-oku` koşularında istemin başına **otomatik eklenir**; eklenen blokta haritanın
commit'i ve o commit'ten beri **değişen dosyalar** listelenir, model yalnız onları açar.
- 60'tan fazla dosya değiştiyse ya da harita 21 günden eskiyse stderr `--yenile` önerir (otomatik yenilemez).
- Harita istemediğin koşuda `-H`; tamamen kapatmak için `DAGIT_HARITA=0`.
- İlk büyük işte haritası olmayan projeye önce `harita` çıkar.

## 4b. Otomatik efor, sonuç önbelleği, öğrenen yönlendirme (28 Eyl; Ruflo incelemesinden uyarlandı)

- **Otomatik efor:** `-e` verilmezse istem puanlanır → `dusuk/orta/yuksek` (`dagit_yardim.py efor`).
  Zor-iş kelimeleri (refaktör, race/eşzamanlılık, hata ayıkla, kök sebep, güvenlik, performans, göç…) +2,
  >10 dosya yolu +2 / >4 +1, >6000 karakter +1, basit-iş kelimesi (özetle, listele, çevir, typo…) −1;
  codex/codex-oku tabanı +1. Kayıtta `efor=orta(oto)`. Kapatmak: `DAGIT_OTO_EFOR=0`. Açık `-e` her zaman kazanır.
- **Sonuç önbelleği — yalnız `ara` ve `codex-oku`:** aynı hedef+efor+model+istem ve
  (ara: aynı gün | codex-oku: aynı dizin + HEAD + kaydedilmemiş değişiklikler) → model çağrılmaz, 0 token.
  Git dışı dizinde codex-oku önbelleklenmez. 7 günde silinir (`onbellek/`). **Yazan hedefler (kod, codex,
  sonnet) ASLA önbellekten dönmez** — "yaptım" deyip hiçbir şey yapmamak olurdu. Zorla yeniden: `DAGIT_ONBELLEK=0`.
- **Öğrenen yönlendirme:** `kayit.tsv`'ye bakılır; zincirin ilk arka ucu son 3 günde ≥4 koşuda altyapı
  başarısı (rc 0 / rc 0,2,5,6) %40'ın altındaysa ve zincirde en az 30 puan daha iyi (ya da henüz ölçülmemiş)
  bir yedek varsa o öne alınır. Görev hatası (rc 3) ve önbellek isabetleri sayılmaz. `-m` verilince dokunulmaz.
  Kapatmak: `DAGIT_OGREN=0`. Devre kesiciden farkı: devre kesici tek olaya anında tepki verir, bu ise eğilime.
- **Ruflo'dan ALINMAYANLAR:** çoklu ajan oylaması (Ruflo'da `Math.random()` ile simüle — `SwarmCoordinator.ts`),
  sürü/queen altyapısı, deneysel mesaj sıkıştırma, oturum hook'ları (token ve süreç yükü).

## 5. Güvenilirlik: bekçi, devre kesici, otomatik yedek

**Bekçi** (`dagit_yardim.py bekci`): OpenCode/Codex belirli sürede ilk olayı üretmezse (OpenCode 120 sn,
Codex 180 sn) ya da uzun süre sessiz kalırsa (420 / 900 sn) süreç grubu SIGTERM→SIGKILL ile durdurulur,
rc=6. OpenCode takılırsa son log adımı stderr'e yazılır.
> 25 Eyl ölçümü: OpenCode aralıklı olarak `init` adımında hiç olay üretmeden takılıyor; aynı dakikalarda
> başka oturumların OpenCode akışları da Alibaba'da asılı kaldı. İzin sorusu, eşzamanlılık, depo boyutu,
> kilit dosyası, model kataloğu tek tek ELENDİ; kök sebep kanıtlanamadı. Çözüm belirtiye dayanır.
> (Sabahki "external_directory izni sorar" notu YANLIŞTI — log'da hiç izin olayı yoktu.)

**Devre kesici** (`durum.json`): altyapı hatası veren arka uç işaretlenir; süre dolana kadar sonraki
koşular onu **hiç beklemeden atlar**: kota 60 dk, takılma/süre 15 dk, kimlik 6 saat. Başarılı koşu kapıyı açar.

**Otomatik yedek** — yalnız altyapı hatasında (2 kota, 5 kimlik, 6 süre/takılma). Görev hatası (3)
yedeğe geçmez (token israfı olmasın):
| Hedef | Zincir |
|---|---|
| `ara` | token-plan DeepSeek → optivo DeepSeek → token-plan Qwen3.8 Flash |
| `kod` | OpenCode DeepSeek → Codex |
| `codex` | Codex → OpenCode DeepSeek |
| `codex-oku` | Codex (read-only) → OpenCode `--agent plan` (düzenleme kapalı) |
| `sol` / `sol-oku` | GPT-6.1 Sol → GPT-6 Luna → OpenCode DeepSeek |
| `sonnet` | Sonnet 5.5 → Codex |
| `sonnet-oku` | Sonnet 5.5 (salt okunur) → Codex (read-only) |
| `haiku` | `claude-haiku-5-5` → takma ad `haiku` (gerçek yanıt veren model stderr'e yazılır); web araştırmasının başka yedeği yok |
`-m` verilirse aynı hedef içinde alternatif model denenmez. `DAGIT_YEDEK=0` yedeği kapatır.
Her deneme `kayit.tsv`'ye ayrı satır (`deneme`, `not` sütunları).

## 6. Doğrulama (atlanamaz; betik ilk süzgeci yapar)

Başarılı `kod`/`codex`/`codex-oku` çıktısının sonuna **dagit doğrulama** bloğu eklenir:
- çıktıdaki `dosya:satır` referansları: dosya var mı, satır var mı;
- `SABİT_ADI = değer` iddiaları: kodda aynı adla tanım var mı, değer tutuyor mu (25 Eyl: Codex
  `YOLO_TWIN_RESCUE_FLOOR`'u 0,15 dedi, kod 0,08 — bu blok artık bunu yakalar).
⚠ satırı varsa o iddiayı kabul etme. **"ÇIKTI … KESİLDİ" bloğu** varsa çıktı yarımdır; tam saymak yasak (bölümlere ayırıp yeniden iste). Blok temizse bile: kodda `git status` + `git diff --stat` +
kabul ölçütündeki testi Claude kendisi koşturur; araştırmada kritik iddianın kaynağını en az bir kez aç.
Kullanıcıya hangi parçayı hangi modelin yaptığını ve neyin doğrulandığını söyle.

## 7. Hata kodları

| rc | Anlam | Ne yap |
|---|---|---|
| 0 | tamam | doğrulama bloğuna bak, sonra doğrula |
| 2 | kota (tüm zincir) | `$D saglik --derin`; kullanıcıya söyle |
| 3 | görev hatası | stderr'e bak, prompt'u sadeleştirip bir kez dene; ikincide Claude yapar |
| 5 | kimlik (tüm zincir) | kullanıcıya söyle: Codex → ChatGPT uygulamasında giriş; OpenClaw → `openclaw secrets audit --check`. Claude giriş YAPAMAZ |
| 6 | süre aşımı/takılma, ya da tüm devreler kapalı | `$D durum`; gerekiyorsa `-t` artır ya da işi böl; zorlamak için `$D durum sifirla` |
| 64 | kullanım | dizin çok geniş, tur döngüsü aynı ağaçta ya da prompt boş |

Ollama modelleri otomatik zincirde YOK (kota düşük); yalnız `glm`/`kimi`/`k3` hedefleriyle ya da `-m ollama/...`
ile, §1b'deki alanlarda ve kullanıcıya söyleyerek.

## 8. Ölçüm ve bakım

`rapor` önbellek isabeti ve yedeğe geçiş sayılarını da gösterir.

`$D rapor` hedef/model başına koşu, başarı, token, ortalama süre ve yedeğe geçiş sayısı.
`$D saglik` arka uçları token harcamadan yoklar (uç nokta, ağ geçidi, codex girişi, devre kesici);
`--derin` her Alibaba hesabına 1 token'lık istek atar, kotayı gerçekten ölçer ve devre kesiciyi günceller.

## Ortam notları

- Dosyalar: `dagit.sh` (akış), `dagit_yardim.py` (bekçi/devre/doğrulama/harita/sağlık), `durum.json`,
  `kayit.tsv`, `haritalar/`. Eski sürüm: `dagit.sh.yedek-20260925-v1`.
- Çalışan betiği yerinde düzenleme: kopyala → düzenle → `mv` (koşan bash bozulur).
- Alibaba anahtarı OpenCode için `QWEN_TOKEN_PLAN_API_KEY`; ortamda yoksa betik sırayla
  `~/.config/ai-anahtarlar.env` → `~/.config/ai-keys.env` → `~/.openclaw/openclaw.json` (qwen-token-plan) okur.
  Mac GUI için LaunchAgent `ai.mesut.env-keys` (plist değişirse `bootout`+`bootstrap`); Linux'ta kabuk profili yeter.
- OpenCode v2 (Linux kurulumu): `run --dir`/`--variant` yok; betik `opencode_argv` ile çevirir
  (`model#varyant`, `--standalone`). Varyantlar `~/.config/opencode/opencode.json` içinde tanımlı olmalı.
- OpenClaw her çağrıda **taze oturum anahtarı** kullanır (paylaşılan bağlam 77k → taze 42k). Sabit yük
  ~42k token/çağrı: çok küçük soruları tek tek gönderme, birleştir.
- Mac: `/usr/local/bin/codex` Antigravity kısayolu, Codex değil; gerçek komut `~/.local/bin/codex-app`.
  Linux: `codex-app` yok, PATH'teki `codex` kullanılır. `DAGIT_CODEX_BIN` ikisini de ezer.
- `~/.codex/AGENTS.md` eski PROJEG talimatı; betik her Codex koşusunda geçersiz ilan eder.
- Codex `workspace-write` kum havuzunda ağ kapalı: paket kurulumu Claude'da.
- Aynı projede tur döngüsü (`pgrep -f tur-dongu`) varsa `kod`/`codex` o ağaca salınmaz.
- Paralel koşu: bağımsız parçaları tek Bash çağrısında `&` + `wait` ile başlat, her biri kendi `-o` dosyasına;
  aynı dosyaya iki yazan ajan salma. Uzun işi `run_in_background` ile başlat, yoklama döngüsü kurma.

## Haiku 5.5 (`haiku`) — eklendi 9 Eki 2026

- **Ne:** Haiku 5.5 ile hızlı web araştırması. Araçları yalnız `WebSearch`/`WebFetch`; `Bash`, `Read`, `Edit`, `Write` kapalı. `--effort` gönderilmez.
  Önbelleğe yazılmaz (güncel web). Kota **Claude** kotasıdır (diğer hedeflerin aksine); Haiku ucuz olduğu için makul, ama boş yere kullanma.
- **Çağrı:** `dagit.sh haiku -H -d <herhangi-dizin> -t 300 "istem"` ya da Claude oturumundan `Agent` aracı `model: "haiku"` (aynı iş, oturumun kimliğiyle çalışır).
- **Ölçüm (9 Eki 2026, tek görev):** `arastir-ogren` çalışan istemiyle (NIST/IETF post-kuantum TLS konusu) 129 sn, 17 araç çağrısı, ~112 bin jeton;
  notun 9 alıntısının 9'u kaynak sayfada bulundu (`dogrula.py`). Tek deneme güvenilirlik kanıtı değildir.
- **Bilinen sorunlar (9 Eki 2026 ölçüldü):** (1) `claude -p` oturumu bu makinede süresi dolmuş çıktı (`OAuth session expired`) → `sonnet`/`sonnet-oku`/`haiku` hedefleri de `rc=5` verir;
  terminalde `claude` açıp giriş yap. (2) Claude Code 2.1.291 `claude-haiku-5-5` kimliğini **tanımadı** (`unrecognized_model`; `claude-sonnet-5-5` tanındı). Betik bunu `rc=5` sayıp
  takma ada (`haiku`) düşer ve **gerçek yanıt veren modeli** `dagit/haiku: yanıt veren model=…` satırıyla yazar; takma adın hangi sürüme çözüldüğünü bu satırdan kontrol et
  (eski Haiku'ya sessizce düşmesin). Kalıcı çözüm: `claude update`. (3) Takma ad yolu bu makinede canlı denenemedi (kimlik yok); bağlantı sahte `claude` ile sınandı.

