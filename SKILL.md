---
name: dagit
description: Görev dağıtıcı — Claude merkez ajandır; işi parçalara böler, ucuz/abonelikli parçaları başka modellere devreder, sonucu doğrular. Web araması, yüzeysel araştırma, doküman/sürüm sorgusu → OpenClaw + DeepSeek v4.1 Flash. Basit kod, betik, test yazımı, mekanik düzenleme, boilerplate → OpenCode + DeepSeek v4.1 Flash (Alibaba token planı). Daha zor kod, ikinci görüş, depo incelemesi → Codex GPT-6 Luna. Zor durumlar (turlarca ilerlemeyen iş, tersine mühendislik) → Fable 5.1; siber güvenlik analizi → Opus 4.8. Düşünme gücü görev başına seçilir (-e dusuk|orta|yuksek); takılma/kota durumunda otomatik yedeğe geçer. Kullanıcı "devret", "dağıt", "ucuz modele ver", "token harcama", "Codex'e/GLM'e/DeepSeek'e yaptır" dediğinde veya bir iş birden fazla arama ya da çok sayıda mekanik düzenleme içerdiğinde KENDİLİĞİNDEN kullan. Mimari karar, belirsiz gereksinim, güvenlik, deploy ve son doğrulama Claude'da kalır.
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
```

**Bash aracıyla çağırırken:** `ara`/`kod`/`codex-oku` için `timeout: 600000`; büyük `codex` ve `harita`
için `run_in_background: true`. Tireyle başlayan prompt metninden önce `--` koy.

## 1. Yönlendirme tablosu

| Hedef | Koşum + model | Ne için | Ne için DEĞİL | Varsayılan efor |
|---|---|---|---|---|
| `ara` | OpenClaw → DeepSeek v4.1 Flash (Alibaba) | web araması, sürüm/fiyat/doküman, karşılaştırma, özet, metin | **yerel dosya** (erişimi yok), kod | dusuk |
| `kod` | OpenCode → DeepSeek v4.1 Flash (Alibaba) | küçük dosya/betik, test, mevcut dosyada düzenleme, mekanik toplu değişiklik | çok dosyalı mimari, ince hata ayıklama | dusuk |
| `codex` | Codex → GPT-6 Luna, yazma yalnız `-d` içinde, ağ yok | net tanımlı orta-zor kod, modül hata düzeltme, refaktör | paket kurma, deploy | orta |
| `codex-oku` | Aynı model, **salt okunur** | depo analizi, ikinci görüş, inceleme | dosya değiştirme | orta |
| `sonnet` | Claude Code `claude -p` → Sonnet 5, yazma yalnız `-d` içinde | Codex'in takıldığı orta-zor kod, ön yüz/React, çok dosyalı düzenleme | deploy, push | orta |
| `sonnet-oku` | Aynı model, **salt okunur** (Read/Grep/Glob + git log/diff/grep) | inceleme, ikinci görüş | dosya değiştirme | orta |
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
| `sonnet` | Sonnet 5 → Codex |
| `sonnet-oku` | Sonnet 5 (salt okunur) → Codex (read-only) |
`-m` verilirse aynı hedef içinde alternatif model denenmez. `DAGIT_YEDEK=0` yedeği kapatır.
Her deneme `kayit.tsv`'ye ayrı satır (`deneme`, `not` sütunları).

## 6. Doğrulama (atlanamaz; betik ilk süzgeci yapar)

Başarılı `kod`/`codex`/`codex-oku` çıktısının sonuna **dagit doğrulama** bloğu eklenir:
- çıktıdaki `dosya:satır` referansları: dosya var mı, satır var mı;
- `SABİT_ADI = değer` iddiaları: kodda aynı adla tanım var mı, değer tutuyor mu (25 Eyl: Codex
  `YOLO_TWIN_RESCUE_FLOOR`'u 0,15 dedi, kod 0,08 — bu blok artık bunu yakalar).
⚠ satırı varsa o iddiayı kabul etme. Blok temizse bile: kodda `git status` + `git diff --stat` +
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

Ollama modelleri zincirde YOK (kota düşük); yalnız `-m ollama/...` ile, son çare ve kullanıcıya söyleyerek.

## 8. Ölçüm ve bakım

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
