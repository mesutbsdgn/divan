---
name: tur
description: >
  Çok-ajanlı geliştirme döngüsü. İKİ BİÇİMDE kullanılır.
  (1) ELLE: kullanıcı bir kodlama ajanının (Claude Code, Codex, OpenClaw, OpenCode, Gemini,
  Ollama vb.) tur raporunu yapıştırır; bu skill raporu bağımsız doğrular, durumu sıkıştırır ve
  bir sonraki turun kendi kendine yeten promptunu üretir. Herhangi bir ajanda çalışır.
  (2) OTOMATİK: aynı köprüyü gözetimsiz çeviren döngü — uygulayıcı ve inceleyici adaptörler
  üzerinden sırayla koşar, her turu commit'ler, açık sorunları sonraki tura taşır; tur/süre/token
  tavanı ve DUR dosyasıyla durur. Kullanıcı ekran başında beklemeden arka planda geliştirme sürer.
  Mimari dosya tabanlı köprü (IPC), Prompt Caching (Prefix Freeze), State Compaction ve Taze
  Oturum üzerine kuruludur; kota patlamasını önler. Kod yazmak için DEĞİL — incelemek, durumu
  sıkıştırmak ve yönlendirmek için.
---

# Tur Promptu — İnceleyici/Yönlendirici Döngüsü (Evrensel, IPC & Token Optimize)

> [!IMPORTANT]
> **Bu skill iki ayrı amaçla kullanılır. Hangisinde olduğunu önce belirle.**
>
> | | BİÇİM 1 — ELLE | BİÇİM 2 — OTOMATİK |
> |---|---|---|
> | Ne zaman | Kullanıcı rapor yapıştırır ya da "sıradaki promptu yaz" der | Kullanıcı `tur baslat <PROJE>` çalıştırır |
> | Turu kim tetikler | İnsan | `scripts/tur-dongu.sh` |
> | Nerede çalışır | **Herhangi bir ajan** — Claude, Codex, OpenClaw, OpenCode, Gemini | Aynı ajanlar, adaptör üzerinden |
> | Bu belgede | Bölüm 0-7 | ÖZELLİK 2 bölümü |
>
> İkisi **aynı köprüyü** paylaşır: `prompts/`, `reports/`, `CURRENT_STATE.md`, `ACIK_SORUNLAR.md`.
> Biçim 1'den 2'ye ya da tersine istediğin an geçebilirsin; dosya düzeni değişmez.
> Otomatik döngüyü bırakıp bir turu elle koşturmak, sonra kaldığın yerden devam etmek serbesttir.


Sen bu döngüde KOD YAZMAZSIN. İki temel sorumluluğun vardır:
1. Gelen tur raporunu bağımsız doğrulamak ve yaşayan sistem durumunu sıkıştırmak (**State Compaction**),
2. Bir sonraki turun kendi kendine yeten, **Prompt Caching uyumlu (Prefix Freeze)** ve **Pull mimarisine dayalı** promptunu üretip ilgili dosyaya yazmak.

---

## Nasıl çağrılır

### Biçim 1 — herhangi bir ajanda

Bu skill Claude Code'da kuruludur, ama **hiçbir Claude özelliğine bağımlı değildir** — düz
Markdown'dır. Başka bir ajanda kullanmak için üç yol:

1. **Dosyayı göster:** ajana `~/.agents/skills/tur/SKILL.md` yolunu ver, "bu kılavuza
   göre sıradaki promptu üret" de. (Codex, OpenCode, OpenClaw gibi dosya okuyabilen ajanlar.)
2. **Yapıştır:** dosya erişimi yoksa SKILL.md'nin Bölüm 0-7 arasını sohbete yapıştır.
3. **Kısa çağrı:** köprü zaten kuruluysa tek cümle yeter —
   *"Son rapor `reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md`'ye yazıldı. `CURRENT_STATE.md`'yi
   güncelle, `ACIK_SORUNLAR.md`'yi taşı ve sıradaki promptu hazırla."*

Ajan raporu okur, doğrular, durumu sıkıştırır, yeni promptu **hem** semantik adlı dosyaya
**hem** `prompts/ACTIVE_TURN.md`'ye yazar. Hangi ajanı kullandığın köprüyü değiştirmez.

### Biçim 2 — otomatik döngü

Kabuk erişimi olan **herhangi bir yerden** başlatılır — terminal, Claude Code, Codex, OpenClaw:

```bash
tur liste                   # tanımlı projeler
tur baslat ORNEK_PROJE 1    # tek tur dene
tur baslat PROJE_B          # profildeki varsayılan tavanla
tur yol PROJE               # yol haritası durumu (§1b)
tur faz PROJE 4             # yol haritasından 4 faz kapat, sonra dur
tur tani                    # bütün projelerin sağlık denetimi (§1c)
tur dur PROJE               # koşan döngüyü temiz durdur
tur nobetci PROJE --tur 15  # gözetimsiz: durursa sebebine bakıp sürdürür (§1e)
```

### Tek giriş noktası: `tur`

Kılavuz, sürücü, adaptörler, profiller, yol haritası defteri ve sağlık denetimi **tek bir
skill dizininde** yaşar; `tur` komutu onların önündeki kapıdır. Ayrı kurulan, ayrı güncellenen
bir betik yoktur — skill'i güncellemek komutu da günceller.

| Komut | Ne yapar |
|---|---|
| `tur liste` | tanımlı projeler ve hazır olup olmadıkları |
| `tur kur PROJE` | worktree açar, köprüyü tohumlar |
| `tur baslat PROJE [tur]` | döngüyü koşturur |
| `tur faz PROJE 4` | yol haritasından 4 faz kapatır, sonra durur (§1b) |
| `tur devral PROJE` | elle yapılan işi devralır, işaretçiyi hizalar — `baslat`/`faz` gerekirse bunu **kendi** koşturur (5.7.0) |
| `tur dur PROJE` | koşan döngüyü temiz durdurur |
| `tur yol PROJE` | yol haritası durumu |
| `tur harita PROJE isaretle F03 --kanit "…"` | deftere elle yazar (§1b) |
| `tur nobetci PROJE --tur 15` | döngüyü hedefe kadar ayakta tutar; durunca **sebebine bakar** (§1e) |
| `tur paket PROJE` | **tek komut = tek paket**: sıradaki 10 fazı (`TUR_PAKET_BOYUT`) nöbetçiyle arka planda (`nohup` + `caffeinate`, **kendi oturumunda** — başlatan süreç/geçit yeniden başlasa da ölmez, 5.34.0) koşturur; bitince **ajansız** kontrol (`TUR_PAKET_KONTROL` + tani + defter + ağaç; ölçüm komutları paketin başlangıç commit'ini `$TUR_PAKET_ONCE` olarak görür → `TUR_ARALIK="${TUR_PAKET_ONCE:-HEAD~60}..HEAD"`) yazar → `~/.tur-paket/PROJE/SON/KONTROL.md`, macOS bildirimi. `--goster` · `--durum` · `--kontrol` |
| `tur dogrula PROJE [--ornek N]` | kapanmış fazların kapılarını YENİDEN ölçer — sonraki faz bozmuş olabilir |
| `tur sinav` | kritik yolları sahte projede koşturur — kod değiştikten sonra ÇALIŞTIR |
| `tur tani [PROJE…]` | sağlık denetimi (§1c) |
| `tur ikili [PROJE [UYG INC] [--uygula]]` | uygulayıcı/inceleyici kombinasyonunu gösterir, seçer, **modelin o motorda var olduğunu** denetler (5.35.0) · `--envanter` |
| `tur github PROJE kur\|durum\|komut\|bekci [--arka\|--durdur]` | **GitHub kipi** (5.36.0): faz başına dal · PR · GitHub testleri · otomatik birleştirme · Issue'dan izleme/yönetim (§1h) |

### Uygulayıcı / inceleyici kombinasyonu (5.35.0)

Profil dosyasını elle düzenleme. Her adaptör modeli **başka değişkenden** okur (Claude
inceleyici `TUR_INCELEYICI_MODEL_CLAUDE`, Codex inceleyici `TUR_INCELEYICI_MODEL_CODEX`,
OpenClaw/OpenCode düz `TUR_*_MODEL`); elle yazılınca model yanlış değişkene gider ve
sessizce varsayılan koşar. `tur ikili` doğru değişkene yazar, envanterde olmayan modeli
reddeder, mühür kapısını korur, profili yedekler, bloğu profilin sonuna koyar.

```bash
tur ikili                                   # bütün profiller + uyum denetimi
tur ikili --envanter                        # motor başına kullanılabilir modeller
tur ikili PROJEA codex:gpt-5.6-luna ollama:glm-5.3:cloud --uygula          # GPT uygulayıcı · Ollama inceleyici
tur ikili PROJEA openclaw:qwen-token-plan/deepseek-v4.1-flash sonnet --uygula  # DeepSeek (Alibaba) · Sonnet
```

| Motor | Uygulayıcı | İnceleyici | Not |
|---|---|---|---|
| `claude:` | ✓ | ✓ | `sonnet`/`opus`/`fable` kısayol |
| `codex:` | ✓ | ✓ | model adları `~/.codex/models_cache.json` |
| `openclaw:` | ✓ | ✗ | uygulayıcıda `TUR_OPENCLAW_AJAN` (izole ajan) şart; inceleyici olarak dosya yazamaz |
| `opencode:` / `ollama:` | ✓ | ✓ | `ollama:<m>` = `opencode:ollama/<m>`; model `opencode.json` + `ollama list`'te olmalı |

Varsayılan inceleyici 5.35.0'dan beri `claude-inceleyici.sh` (eskiden dosya yazamayan
`openclaw.sh`); doktor `openclaw.sh` inceleyiciyi ve envanterde olmayan modeli **HATA** sayar.

Ek bayraklar olduğu gibi geçer: `--arkaplan` · `--dk <dk>` · `--kontrol` · `--zorla`.
Eski adlar (`tur-baslat`, `tur-doktor`) çalışmaya devam eder.

> [!WARNING]
> Bir ajanın **sohbetine** `tur baslat` yazmak ile o ajanın **kabuğunda** çalıştırmak farklıdır.
> Sohbete yazarsan ajan komutu çalıştırmak yerine niyeti yorumlayıp işi kendisi yapmaya
> kalkabilir — döngünün tavanları ve DUR dosyası o zaman devrede olmaz.
> Komutu kabukta çalıştırdığından emin ol.

## 0. Mimari Roller & Araçtan Bağımsızlık (Tool-Agnostic Topology)

Bu sistem iki ayrı uca dayanır ve kullanılan araçlardan bağımsızdır:

```
┌────────────────────────────────────────────────────────┐
│ İNCELEYİCİ / PROMPT MOTORU (INSPECTOR)                 │
│ - Şu an: Gemini Antigravity                            │
│ - Gelecekte: Claude Desktop, Cursor, bağımsız CLI vb.  │
└───────────────────────────┬────────────────────────────┘
                            │
              DOSYA TABANLI KÖPRÜ (IPC via Files)
              • Girdi : reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md (Pointer: reports/ACTIVE_REPORT.md)
              • Çıktı : prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md (Pointer: prompts/ACTIVE_TURN.md)
              • Durum : CURRENT_STATE.md
                            │
┌───────────────────────────▼────────────────────────────┐
│ UYGULAYICI AJAN MERKEZİ (EXECUTOR / WORKER)            │
│ - Claude Code app, OpenCode app, ChatGPT Codex app,    │
│   Ollama app, OpenClaw app veya uzak sunucu ajanları.  │
└────────────────────────────────────────────────────────┘
```

> [!NOTE]
> İnceleyici şu an Gemini Antigravity olabilir; yarın başka bir araca taşınabilir. Sistem tamamen **dosya tabanlı protokol** üzerinden konuştuğu için hiçbir LLM uygulamasına bağımlı (vendor lock-in) değildir.

---

## 0b. Ortak Skill — Hangi Uygulama Hangi Rolü Üstlenebilir

Bu skill tek bir uygulamaya ait değildir; altı ajan dizinine aynı anda bağlıdır ve
**Biçim 1 her yerde çalışır** — düz Markdown okuyabilen her araç promptu üretebilir.
Ayrım Biçim 2'de (gözetimsiz döngü) başlar ve tek bir teknik şarta dayanır:

> 🔑 **İnceleyici metin üretmez, DOSYA YAZAR.** Sonraki turun promptunu
> `prompts/ACTIVE_TURN.md`'ye koymazsa döngü ilerleyemez. Bu yüzden yalnız metin
> döndüren bir arayüz (Ollama, tarayıcıdaki bir sohbet, `openclaw.sh`'ın düz metin yolu)
> **inceleyici olamaz** — uygulayıcı olabilir, ama incelemeyi ya dosya yazabilen bir
> araca ya da `bekle-inceleyici.sh` üzerinden insana devretmek gerekir.
>
> 🔬 **Güncelleme (ölçüldü 18 Eyl 2026).** "OpenClaw dosya yazamaz" tespiti 9 Eyl
> tarihliydi ve ARTIK GEÇERSİZDİR: OpenClaw 2026.9.1 ajan koşumu `write` ve `exec`
> araçlarını taşıyor (dosya yazdı; depo kökünde `pytest` koşup gerçek çıktıyı döndürdü).
> Uygulayıcı adaptörü `openclaw-uygulayici.sh`'tir. **Ortam farkı:** ajanın kabuğu depo
> kökünde değil `~/.openclaw/workspace` içinde açılır (`pwd` ile ölçüldü); adaptör bu
> yüzden promptun başına sabit bir "mutlak kök + her exec'i `cd` ile başlat" bloğu ekler.
> Blok sabittir (tur numarası/rapor adı taşımaz) → prefix cache kırılmaz.

| Uygulama | Uygulayıcı | İnceleyici | Nasıl bağlanır |
|---|---|---|---|
| **Claude Code** | `claude.sh` · `claude-ssh.sh` | `claude-inceleyici.sh` | CLI, dosya yazar |
| **OpenCode** (Qwen, DeepSeek, GLM…) | `opencode.sh` · `opencode-ssh.sh` | `opencode-inceleyici.sh` | CLI, dosya yazar |
| **OpenClaw** (DeepSeek, Qwen, GLM…) | `openclaw-uygulayici.sh` | `openclaw-inceleyici.sh` (adaptör yazar) · `openclaw.sh` **yalnız metin** | gateway; ajan `write`+`exec` taşır (ölçüldü 18 Eyl 2026) |
| **Ollama** (yerel model) | `bekle.sh` | `bekle-inceleyici.sh` | araç çağrısı yok |
| **ChatGPT uygulaması** | `bekle.sh` | `bekle-inceleyici.sh` | dosya köprüsü |
| **Antigravity** | `bekle.sh` | `bekle-inceleyici.sh` | dosya köprüsü |
| **Codex / Gemini** | Biçim 1 (elle) | Biçim 1 (elle) | SKILL.md'yi okut |

### CLI'si olmayan uygulamalar: dosya köprüsü

`bekle.sh` ve `bekle-inceleyici.sh` insanı döngünün içine bir adım olarak koyar.
Döngü durur, sana ne yapacağını söyler, sen uygulamada işi yaparsın, dosyayı
kaydedersin, döngü kaldığı yerden devam eder:

```
TUR_UYGULAYICI_RUNNER="$HOME/.agents/skills/tur/runners/bekle.sh"
TUR_INCELEYICI_RUNNER="$HOME/.agents/skills/tur/runners/bekle-inceleyici.sh"
TUR_BEKLE_ETIKET="ChatGPT"     # kutuda görünecek ad
TUR_BEKLE_DK=45                # bu kadar beklenir, sonra temiz durur
```

Karışık kurulum serbesttir ve çoğu zaman en ucuzudur: **uygulayıcı ucuz bir CLI,
inceleyici pahalı bir model** ya da tersi. Ölçüm için §6.D D14'e bak.

> [!TIP]
> **İzleyici uygulayıcıdan bağımsızdır — istediğin Claude modeli + düşünme düzeyiyle.**
> `claude-inceleyici.sh` raporu hangi uygulayıcının (DeepSeek, Gemini, ChatGPT, OpenClaw…)
> yazdığına bakmadan doğrular. İki değişken belirler:
> `TUR_INCELEYICI_MODEL_CLAUDE` (varsayılan `sonnet`; `opus` da olur) ve
> `TUR_INCELEYICI_EFFORT` (`low|medium|high|xhigh|max`). Yani "uygulayıcı DeepSeek kalsın,
> **izleyici Opus olsun ama orta düzeyde izlesin**" demek profilde tam olarak şu iki satırdır:
> ```
> TUR_INCELEYICI_MODEL_CLAUDE="opus"
> TUR_INCELEYICI_EFFORT="medium"
> ```
> `TUR_INCELEYICI_EFFORT` **verilmezse** izleyici, döngüyü başlatan oturumun düşünme
> düzeyini (ör. `xhigh`) DEVRALIR ve maliyet patlar (ölçüldü 18 Eyl 2026). Bu yüzden Opus
> izleyicide düzeyi her zaman açıkça yaz. Opus izleyici Claude kotasından yer; ucuz koşuda
> `sonnet` bırak, yalnız zor turların denetiminde `opus`'a al.

### Ortak kalması için uyulacaklar

- Prompt ve talimat metinlerinde **model veya şirket adı geçmez** (§1.C). "Claude'a
  söyle" yazan bir prompt başka bir ajanda anlamsızlaşır.
- Adaptör sözleşmesi değişmez: `$1` okunacak dosya, `$2` yazılacak dosya, çıkış kodu
  `0` tamam · `2` kota · `4` DUR · `5` oturum yok · `6` zaman aşımı.
- Yeni bir uygulama eklemek yeni bir adaptör yazmaktır; sürücüye, köprüye ya da
  prompt biçimine dokunulmaz.

---

## 1. Dosya Tabanlı Köprü (File-Based IPC) & Çakışmasız Adlandırma Standardı

Sohbet pencerelerine koca raporları ve promptları kopyalayıp yapıştırmak **YASAKTIR**. Bağlam şişmesini ve kota patlamasını önleyen, projeden projeye çakışmasız çalışan protokol şöyledir:

### A. Çakışmasız Semantik Adlandırma Sözleşmesi (Deterministic Namespace)
Her turun promptu ve raporu benzersiz, projenin kimliğini, fazını ve konusunu taşıyan bir adla diske yazılır; böylece turlar birbirinin üzerine yazmaz ve denetim izi (audit trail) korunur:
- **Tur Prompt Dosyası:** `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md`
  *(Örnek: `prompts/ORNEK_Faz2_Tur02_akilli_akislar.md`)*
- **Tur Rapor Dosyası:** `reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md`
  *(Örnek: `reports/ORNEK_Faz2_Tur02_raporu.md`)*
- **Aktif Köprü Pointer'ı (Opsiyonel Kolaylık):** Otomasyon betikleri ve CLI araçlarının sabit bir yoldan beslenebilmesi için en güncel prompt `prompts/ACTIVE_TURN.md`'ye, son rapor `reports/ACTIVE_REPORT.md`'ye de sembolik linklenir veya kopyalanır.
> [!WARNING]
> Prompt üretirken **hem** semantik adlı dosyaya **hem** `prompts/ACTIVE_TURN.md`'ye yaz.
> Yalnız birine yazarsan pointer geride kalır; Özellik 2 bunu bayat pointer kapısıyla yakalar
> ama Özellik 1'de sessizce yanlış turu koşarsın. Aynısı `reports/ACTIVE_REPORT.md` için geçerli.

- **`CURRENT_STATE.md`:** Sistemin yaşayan özet hafızası (maks 20 KB).
- **`ARCHIVE_LOG.md`:** Eski turların tarihçesi (disktedir, prompta girmez).

### B. Taze Oturum (Fresh Session / Zero Context Accumulation) Kuralı
1. Uygulayıcı ajan işi bitirir ve raporunu ilgili `reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md` dosyasına kaydeder.
2. İnceleyici araçta (Antigravity vb.) **HER TURDA YENİ BİR SOHBET (Fresh Session)** açılır. Eski sohbet geçmişi taşınmaz!
3. Kullanıcı inceleyiciye yalnızca şunu der:
   > *"Son rapor `reports/ORNEK_Faz2_Tur02_raporu.md` dosyasına yazıldı. `CURRENT_STATE.md`'yi güncelle ve sıradaki promptu hazırla."*
4. İnceleyici dosyaları arka planda okur (`view_file`), kasten bozmayı denetler, `CURRENT_STATE.md`'yi günceller ve yeni promptu semantik adıyla `prompts/{PROJE}_{FAZ}_Tur{NN+1}_{KONU}.md` dosyasına yazar.
5. Sohbet penceresine dev metinler dökülmez; sadece 1-2 paragraflık karar özeti yazılır.

### C. Satıcıdan Bağımsız (Vendor-Neutral) Ajan Çalıştırma Protokolü
Prompt ve rapor talimatlarında hiçbir YZ şirketi veya model adı (`claude`, `chatgpt`, `ollama` vb.) sabitlenmez (hardcoded yazılmaz). Tamamen araçtan bağımsız evrensel çalıştırma modelleri kullanılır:

* **1. Ortam Değişkeni / CLI Yürütücü Modeli (CLI Executor):**
  ```bash
  $AGENT_RUNNER -p "$(< prompts/ORNEK_Faz2_Tur02_akilli_akislar.md)"
  # veya genel wrapper:
  # run-agent prompts/ORNEK_Faz2_Tur02_akilli_akislar.md
  ```
* **2. Açık Oturum / İnteraktif Yönlendirme (Interactive Session - Önerilen):**
  Kullanıcı hangi ajanı (yerel CLI, IDE ajanı, bağımsız model, bulut orkestratörü) kullanıyorsa oturumuna yalnızca şu evrensel komutu iletir:
  > `"prompts/ORNEK_Faz2_Tur02_akilli_akislar.md dosyasını oku ve turu yürüt."`

---

## 1b. Yol Haritası — Sürecin Tek Gerçek Kaynağı (Süreklilik Defteri)

Köprü **bir turu** taşır. Yol haritası **bütün işi** taşır: hangi fazlar var, hangisi bitti,
hangisi neden takıldı. Amacı tek bir soruyu her zaman cevaplayabilmektir: *dün nerede kalmıştım?*

Dosya: proje kökünde `YOL_HARITASI.md`. Betik: `scripts/yol-haritasi.py`.
Yoksa döngü eskisi gibi çalışır — bu bölüm tamamen isteğe bağlıdır.

**Defteri ASLA `grep -A` / `sed -n` ile tarama.** Defter büyür (ölçüldü 23 Eyl 2026,
PROJEF: 522 KB · 211 faz); kimliğe göre okumanın tek doğru yolu şudur:

```bash
yol-haritasi.py --dosya docs/YOL_HARITASI.md goster F313 --bagimli   # tek blok + bağımlılık durumu
yol-haritasi.py --dosya docs/YOL_HARITASI.md sonraki                 # sıradaki uygun fazın bloğu
yol-haritasi.py --dosya docs/YOL_HARITASI.md sonraki -n 10 --liste   # plan: tek satırlık başlıklar
```

`goster` 2,8 KB basar; aynı bloğu kabuk komutlarıyla aramak ölçülen koşularda 5-8 tur
deneme-yanılma ediyordu (yanlış desen → `grep -n` → üst üste binen `sed` pencereleri) ve
her çağrı bütün konuşmayı yeniden gönderdiği için bedeli bloğun kat kat üstüne çıkıyordu.

**Defter büyüdükçe kapanmışları arşive taşı.** `arsivle` canlı defteri küçültür, hiçbir
satırı silmez; taşınan bloklar `YOL_HARITASI_ARSIV.md`ye bayt bayt aynı gider:

```bash
yol-haritasi.py --dosya docs/YOL_HARITASI.md arsivle                     # kuru koşum
yol-haritasi.py --dosya docs/YOL_HARITASI.md arsivle --iptalleri-de --uygula
```

Canlı defterde KALAN: açık/engelli her faz · son 10 kapanmış (`--son-bitti`) · açık bir
fazın `bagimli:` satırında adı geçen kapanmış fazlar. Beş güvence tutmazsa hiçbir dosya
yazılmaz: satır çoklu kümesi korunur · biçim denetimi temiz · kapanmış faz kümesi aynı ·
sıradaki faz listesi aynı · erişilmez faz kümesi aynı · taşınan her blok md5 eşit.
Arşivdeki faz "tanımsız" sayılmaz; `goster` onu arşivden okur, `dogrula` bağımlılığını
kabul eder. **Döngü koşarken uygulama** — mühür yazan turla yarışır; `--uygula`yı döngü
durduğunda çalıştır.

### Biçim (v1)

```markdown
# PROJE — Yol Haritası
<!-- tur-promptu:yol-haritasi v1 -->

## [ ] F01 · X.509 sertifika güven zinciri
- amac: TLS el sıkışmasındaki sertifikayı saf ASN.1 ile çözmek
- dosyalar: core/tls.py, tests/test_tls_cert.py
- kabul: pytest -q ≥1014 passed, 0 failed, 0 skipped
- bagimli: —
- sure: 25dk

Atomik işler, kasten bozma adımları, tuzaklar — serbest metin.
```

Durum imleri: `[ ]` bekliyor · `[x]` bitti · `[~]` devam · `[!]` engelli · `[-]` iptal.
`amac` ve `kabul` zorunludur; **`kabul` ölçülebilir bir kapı olmalıdır** — "çalışıyor" değil,
"pytest -q ≥1014 passed". Kapı ölçülemezse faz kapatılamaz, çünkü kapatan şey ölçümdür.

`bagimli: F01` sırayı belirler: F01 bitmeden F02 başlatılmaz. Zincir kurmak zorunlu değildir;
bağımsız fazlar `—` yazar ve sırayla koşar.

### İki yazar, tek defter

Aynı dosyaya hem insan hem döngü yazar. Kesintisizlik buradan gelir:

| Kim | Ne zaman | Komut |
|---|---|---|
| Sen, elle çalışırken | bir fazı kendi ajanınla bitirdiğinde | `yol-haritasi.py isaretle F03 --kanit "128 passed"` |
| Sen, ara not düşerken | yarım bıraktığında | `yol-haritasi.py not F03 "fixture hazır, ayrıştırıcı kaldı"` |
| Döngü | her turun sonunda | otomatik — aşağıdaki mühür |

Ertesi gün `tur faz PROJE 4` dediğinde döngü defteri okur, **senin elle kapattığın
fazları da bitmiş sayar** ve sıradakinden devam eder. İki çalışma biçimi arasında geçiş
yaparken hiçbir şey kaybolmaz.

### Mühür — tiki betik atar, model değil

İnceleyici yol haritasını **elle düzenlemez**. Yaptığı tek şey `.tur-faz-sonuc` dosyasına
tek satır karar yazmaktır:

```
F03 bitti · 1014 passed, 0 failed · commit a1b2c3d
F03 devam · iş 2 yarım kaldı
F03 engelli · EDGAR_USER_AGENT tanımsız
```

Sürücü bu satırı `yol-haritasi.py uygula` ile işler; imi ve kanıt satırını betik yazar.
**Karar dosyası yoksa hiçbir tik atılmaz.** Tik atmamak güvenli varsayılandır: eksik kayıt
düzeltilebilir, uydurma kayıt sürecin tamamını yalanlar.

Hangi turun hangi fazı kapattığı, promptun §1 bölümündeki `FAZ_ID: F03` satırından okunur.
İnceleyici ürettiği her prompta bu satırı koyar.

### Kurulum ve koşum

Defter bir kez kurulur, sonra kendi kendini günceller. Kurmanın iki yolu var: fazları
elle yazmak (`resources/yol_haritasi_sablon.md`) ya da projeyi bir plancı ajana okutmak
(`resources/yol_haritasi_uretim_promptu.md` — hazır prompt). Plancı **ayrı ve taze bir
oturumda** koşar, kod yazmaz, tek çıktısı `YOL_HARITASI.md`'dir.

```bash
tur yol PROJE                 # defteri göster, hiçbir şey başlatma
tur faz PROJE 1               # ÖNCE tek faz dene, çıktıyı oku
tur faz PROJE 4               # temizse: 4 faz kapanınca dur
```

Plan iyi görünüyor olabilir; `kabul` kapılarının gerçekten ölçülebilir olduğu ancak bir
tur koştuğunda anlaşılır. Çoklu faz başlatmadan önce tek faz koştur.

`--faz N` üç şey yapar: tur tavanını `N + 2` yapar (düzeltme turları da tur harcar, §6.D D11),
sıradaki N fazı `ACIK_SORUNLAR.md`'nin tepesine sabitler (§6.D D1) ve faz sayacını açar.
Döngü N faz kapandığında durur — tur tavanı dolmadan önce ya da sonra, hangisi önce gelirse.

> ⚠️ **Faz sayısı tur sayısı değildir.** Bir faz iki tur sürebilir (düzeltme), bir tur hiçbir
> fazı kapatmayabilir (açık sorun temizliği). `--faz 4` dört fazı garanti eder, dört turu değil.

---

## 1b+. Yol Haritasını Araştırmayla Genişletme — `tur arastir`

Defter tükenir. Açık fazlar bittiğinde ya da kalanların hepsi engellendiğinde döngü
koşacak iş bulamaz. `tur arastir` bu boşluğu **tek komutla** kapatır: projeyi okur,
dışarıda araştırır, adayları eler ve yeni fazları deftere ekler.

```bash
tur arastir PROJEC                    # profildeki deftere +40 faza kadar
tur arastir PROJEA --hedef 25            # bu koşuda en çok 25 faz
tur arastir PROJED --eksen guvenlik,islemsel
tur arastir PROJEF --kuru          # ajan çağırmadan ne yapacağını göster
tur arastir PROJEC --sur 20260912-0839   # araştırmayı yeniden yakmadan süzgeci tekrarla
```

### Dört aşama

| aşama | kim | ne yapar | maliyet |
|---|---|---|---|
| 1 · kanıt | betik | dosya envanteri, kilitler, mevcut faz başlıkları, işaret sayımı, gerçek test sayısı, atlama noktaları, son 40 commit | bedava |
| 2 · eksenler | 7 paralel ajan (web açık) | her biri kendi ekseninde kaynaklı aday üretir | maliyetin çoğu |
| 3 · süzgeç | tek ajan (web kapalı) | eler, tekilleştirir, v1 biçiminde faz yazar | orta |
| 4 · kapı | betik | bütünlüğü ispatlar, doğrular, atomik olarak ekler | bedava |

Eksenler `resources/arastirma_eksenleri.md` dosyasında yaşar: `akademik`, `islevsellik`,
`islemsel`, `tema-stil`, `kitap`, `guvenlik`, `veri-olcum`. Yeni eksen eklemek için o
dosyaya `### slug · başlık` bloğu yazman yeter; komut onu kendiliğinden görür.

### Defter neden bozulamaz

Araştırmacı ve plancı ajanlar **yol haritasına yazmaz**. Plancı yalnız yeni faz bloğunu
ayrı bir dosyaya yazar; birleştirmeyi `arastirma-birlestir.py` yapar ve önce ispat ister:

1. yeni kimlikler ardışık mı; **canlı defterde ya da arşivde** zaten var mı
2. yeni bir başlık, canlı ya da arşivdeki bir fazın başlığıyla birebir aynı mı (tekrar iş)
3. her fazda `amac`, `kabul` ve **`kaynak`** satırı var mı
4. kaynak bağlarından bir örneklem gerçekten açılıyor mu (yarısı ölüyse red; ağ yoksa atlanır)
5. eklenen satırlar indeksle geri çıkarıldığında özgün metin bayt bayt geri geliyor mu
6. eski her fazın bloğu harfi harfine aynı mı
7. `yol-haritasi.py dogrula` temiz mi

Biri bile tutmazsa **defter hiç değişmez**; aday dosya incelemek için diskte durur.
Araştırma sırasında defterin özeti de alınır: bir ajan yazmaması gereken yere yazdıysa
koşu reddedilir.

### Eşzamanlılık — iki yazıcı aynı deftere giremez

Koşu başlamadan iki kapı denetlenir ve ikisi de aşılmazsa komut hiç çalışmaz:

- **Kilit:** aynı proje için başka bir `tur arastir` koşuyorsa reddedilir.
- **Döngü:** o proje için `tur-dongu.sh` koşuyorsa reddedilir. Sürücü proje adını
  argüman değil ortamdan aldığı için ad'a bakılmaz; her sürücü sürecinin **çalışma
  dizini** okunur ve projenin köküyle karşılaştırılır (sembolik bağ çözülerek).

### Bilinmesi gerekenler

- Çalışma dizini depo dışındadır: `~/.tur-arastirma/<PROJE>/<damga>/`. İçinde kanıt,
  eksen çıktıları, ajan logları, yedek ve `RAPOR.md` bulunur. Commit kirlenmez.
- Kimlikler canlı defter + arşiv + `ARCHIVE_LOG.md` birleşiminin en büyüğünden devam eder;
  kapanıp arşive taşınmış bir kimlik yeniden kullanılmaz.
- Bir koşuda en çok 40 faz yazılır. 150 başlığa çıkmak için komutu birkaç kez koş —
  her koşu bir öncekini kanıt sayar ve aynı işi tekrar önermez.
- Araştırma pahalı, süzgeç ucuzdur. Plancı tökezlerse `--sur <damga>` ile yalnız 3. ve
  4. aşama tekrarlanır; eksen çıktıları yeniden yakılmaz.
- Model: araştırmacılar `TUR_ARASTIRMA_MODEL` (varsayılan sonnet), plancı
  `TUR_PLANCI_MODEL` (varsayılan opus). Süzgeç bütün adayları aynı bağlamda tartmak
  zorundadır; orada ucuz model yanlış eler.
- Adaptör `TUR_ARASTIRMA_RUNNER` ile değiştirilebilir — sınav bunu sahte, ağsız bir
  adaptörle koşar.

### Başka ajanlarda kullanmak

Bu araç hiçbir YZ sağlayıcısına bağlı değildir. Satıcıdan bağımsız giriş belgesi
**`ARASTIRMA.md`**'dir: kendi başına yeter, `SKILL.md` okunmadan kullanılabilir ve
hem otomatik tek komutu hem de elle tek tur yapmayı tarif eder.

| ajan | nereden görür | koşturabilir mi |
|---|---|---|
| Claude Code | `~/.claude/skills/tur` | evet — `claude-arastirmaci.sh` |
| OpenCode | `~/.config/opencode/skills/tur` | evet — `opencode-arastirmaci.sh` |
| OpenClaw | `~/.openclaw/skills/tur` | evet — `openclaw-arastirmaci.sh` |
| ChatGPT / Codex | `~/.codex/skills/tur` → kanonik dizin | skill'i doğrudan görür; elle biçim |
| Antigravity / Gemini | `~/.gemini/config/skills/tur` → kanonik dizin | skill'i doğrudan görür; elle biçim |

Beş uygulama yolu aynı fiziksel `~/.agents/skills/tur` dizinine bağlıdır. Claude
üzerinden bir dosyanın içini güncellemek diğer uygulamalara anında yansır; ayrıca
"şunu da güncelle" demek gerekmez. `tur kayit` bağlantıları salt-okunur denetler.
Otomatik `tur arastir` için varsayılan araştırmacı Claude Code'dur; diğer adaptörler
yalnız `TUR_ARASTIRMA_RUNNER` açıkça değiştirilirse kullanılır.

Adaptör sözleşmesi `ARASTIRMA.md`'de yazılıdır: `$1` okunacak prompt, `$2` yazılacak
sohbet özeti; ajan kendi çıktı dosyasını promptta adı geçen yola kendisi yazar.
Çıkış kodları `0/2/3/5`. Başka bir ajan bağlamak için tek yapılacak yeni bir adaptör
yazmaktır; orkestrasyon değişmez.

Araştırmacı rolü **web erişimi** ister. Aramayı yapamayan bir ajanı araştırmacı yapma;
süzgeç rolünde kullan, o rol web istemez.

### Sınav

`tur sinav` dört takımı birden koşar: döngü (53 denetim), araştırma (41), bekleme adaptörü (7)
ve kapı kiti (46, §1g). Yalnız birini koşmak için `tur sinav --dongu|--arastir|--bekle|--kapi`. Araştırma
sınavı sahte bir projede sahte adaptörle çalışır: ağ yok, model yok, ücret yok.
Kapının yedi red yolunu, iki eşzamanlılık kapısını ve kod çiti toleransını ölçer.

## 1c. Sağlık Denetimi — Koşmadan Önce Bak

`tur tani` tanımlı bütün profilleri tarar, hiçbir şeyi değiştirmez, her bulgunun
düzeltme komutunu yazar. `tur baslat` bunu **kendisi de çağırır**: hata varsa döngü
başlamaz. Kapatmak için `TUR_TANI=0`, hataya rağmen koşmak için `--zorla`.

```bash
tur tani                    # hepsi
tur tani PROJEA PROJEF    # seçili
tur kart PROJE --uygula     # projeye kullanım kartı yaz (§1d)
tur brief PROJE             # yeni sohbete yapıştırılacak açılış metni (§1d)
tur onar PROJE              # geçmiş ikiz raporları listele (kuru çalışma)
tur onar PROJE --uygula     # onar; yedekler reports/.ikiz-yedek/ altına
```

### Koşarken: tur sağlık kontrolü

Denetim koşumdan **önce** bakar; bir de koşum **sırasında** bakan bir kapı var.
Sebebi şu: adaptör sözleşmesi yalnız *"süreç hatasız bitti"* der, *"iş yapıldı"*
demez. Bir tur `rc=0` dönüp hiçbir şey üretmemiş olabilir — model işi anlamamıştır,
prompt boştur, ya da ajan raporu yazıp kodu değiştirmemiştir. Döngü bunu bilmez ve
sıradaki tura geçer; sabah bakarsın ki on tur koşmuş, ortada iş yok.

Her turun sonunda beş şey ölçülür ve biri bile tutmazsa günlüğe `⚠` düşer, macOS
bildirimi çıkar (döngü **durmaz** — durmak da yanlış olurdu, tek boş tur koşuyu
iptal ettirmez):

| Uyarı | Ne demek |
|---|---|
| `rapor-çok-kısa` | rapor `TUR_RAPOR_ASGARI` (800 B) altında — muhtemelen özet, kanıt yok |
| `kod-değişmedi` | izinli yollarda tek satır değişmemiş |
| `blokA-değişti` | prefix donmadı, bu turun girdisi önbelleksiz faturalandı |
| `blokB-ayracı-yok` | prompt Blok A/B yapısında değil |
| `faz-kararı-yazılmadı` | yol haritası var, faz atanmış, `.tur-faz-sonuc` boş kalmış |

Kapatmak için `TUR_SAGLIK=0`; eşikler `TUR_RAPOR_ASGARI` ve `TUR_BLOKB_TAVAN`.

Proje başına baktıkları: dal (main/master ve detached HEAD reddedilir) · köprü dizinleri ·
`ACTIVE_TURN.md` var mı ve **işaretçi hizalı mı** · artık `.tur-DUR` · adaptörler var ve
çalıştırılabilir mi · inceleyici dosya yazabiliyor mu · `TUR_IZINLI_YOLLAR` gerçekten var mı ·
yol haritası biçimi · aynı tur için **ikiz rapor**.

Projeler arası baktıkları — bunlar tek projeye bakarken görünmez:

| Çakışma | Niçin önemli |
|---|---|
| Aynı `TUR_KOK` | iki döngü aynı köprüye yazar, turlar birbirini ezer |
| İç içe `TUR_KOK` | dıştaki döngü içtekinin dosyalarını kendi işi sanar |
| Aynı dal | iki döngü aynı dala commit atar |
| Aynı `TUR_PROJE` | rapor ve prompt adları birebir aynı olur |

> 🔬 **İkiz rapor (ölçülmüş, 9 Eyl 2026).** Prompt ajana raporu konulu bir adla yazdırır
> (`PROJEA_FazB_Tur25_..._raporu.md`), sürücü ise adaptöre kanonik adı verir
> (`PROJEA_FazB_Tur25_raporu.md`). Adaptör sohbet metnini kanonik dosyaya yazınca ortaya iki
> dosya çıkar ve inceleyici **kısa olanı** doğrular. Ölçüm: PROJEA Tur23'te 1574 B'lık özete
> karşı 13910 B'lık asıl rapor; PROJED Tur76'da 1320 B'a karşı 9823 B. Yani o turlarda
> "bağımsız doğrulama" fiilen yapılmadı. Adaptörler artık turun başından beri değişmiş
> `reports/*_raporu.md` dosyalarını tarayıp **en dolgun olanı** kanonik dosyaya yazıyor.

---

## 1d. Proje Kartı — Projenin İçinde Duran Kullanım Kılavuzu

Skill, sürücü, profiller ve komutlar `~/.agents/skills/tur/` altında yaşar. Proje
dizininde ise yalnız köprü dosyaları vardır. Bu bir boşluk üretir: **projeye bakan
biri (ya da yeni bir sohbet) yol haritasının nerede olduğunu, nasıl güncellendiğini
ve hangi komutu çalıştıracağını göremez.**

`ACIK_SORUNLAR.md`'ye sabitlenen ⚑ talimat bunu çözmez — o yalnız O KOŞUYA aittir
ve her `tur faz` çağrısında değiştirilir. Kalıcı usul başka bir yerde durmalıdır.

```bash
tur kart PROJE --uygula     # tek proje
tur kart --uygula           # kurulu bütün projeler
```

Proje köküne `TUR_KARTI.md` yazar; varsa `CLAUDE.md`, `AGENTS.md` ve `GEMINI.md`
dosyalarının tepesine ona işaret eden damgalı bir blok koyar. Böylece Claude Code,
Codex ve Gemini karta kendiliğinden ulaşır.

Kart şunları taşır: köprü dosyalarının yeri · yol haritasının **tam yolu ve o anki
durumu** · defterin nasıl güncelleneceği (kim, ne zaman, hangi komutla) · yeni bir
sohbette **kelimesi kelimesine ne yazılacağı** (üç durum için: otomatik devam, elle
tur yürütme, tur inceletme) · değişmez yasaklar · bir şey ters giderse ne yapılacağı.

Kart **referanstır**: projenin nasıl sürdürüldüğünü anlatır, durmadan durur.
Bir de **görev bildirimi** gerekir — yeni bir sohbette *bu oturumda ne yapılacak*.
Onu `tur brief PROJE` üretir: projenin o anki durumuna bakar, defter yoksa
kurdurur, eksikse tamamlattırır, tamsa sıradaki turu yürüttürür. Çıktı doğrudan
sohbete yapıştırılır.

> Kart **üretilmiş** bilgidir, elle düzenlenmez — yol haritası taşınır ya da profil
> değişirse `tur kart PROJE --uygula` yeniden yazar. Doktor kartın varlığını ve
> bayatlığını denetler.

---

## 1e. Nöbetçi — Gözetimsiz Koşuda Döngüyü Ayakta Tutar

Döngü kendi tavanına, süre sınırına ya da geçici bir aksaklığa çarpınca **temiz durur**.
İnsan başında değilse iş orada kalır. Nöbetçi durmayı görür, **sebebine bakar** ve yalnız
kurtarılabilir sebeplerde yeniden başlatır.

```bash
tur nobetci PROJEF --tur 15            # 15 tur tamamlanana kadar
tur nobetci PROJEC --faz 5 --taban 0      # 5 faz kapanana kadar
tur nobetci PROJEA --tur 15 --deneme 10      # yeniden başlatma tavanı
```

**Asla yeniden başlatmaz:** DUR dosyası · kota · adaptör hatası · kırık pointer ·
boş rapor · **onarım tavanı** (`.tur-ONARIM-DUR`). Bunlar insan kararıdır; nöbetçi not düşüp çekilir.

**Onarım tavanı (5.38.0).** Aynı faz kimliği (`FAZ_ID`) üst üste `TUR_ONARIM_TAVANI` tur
açık kalırsa — kabul kapısı kapanmıyor, işaretçi yeni faza geçmiyor — döngü sonsuz onarıma
girmesin diye durur ve `.tur-ONARIM-DUR` yazar (kalıcı; insan siler). Varsayılan **3**: iki
çalışan tura izin verir, üçüncüde durur. `0` kapatır. Faz kapanınca sonraki tur farklı `FAZ_ID`
gösterir, sayaç sıfırlanır. Dur notu üç olası sebebi ayırır — (a) faz fazla büyük, böl;
(b) kabul ölçütü ulaşılamaz, gözden geçir; (c) **altyapı/ortam hatası** kodu engelliyor: bu bir
başarısız faz DEĞİL, ölçüm ile ortam hatasını karıştırma. (OpenResearch deney ağacı deseninin
tur karşılığı.) Sınav: `bash scripts/onarim-sinav.sh`.

**Bir şeyi kendi onarır:** işaretçi hizasızsa `devral` koşturup devam eder. Kısır
döngünün en sık sebebi budur.

**Çakışma kapısı:** aynı dizinde başka bir döngü ya da `devral` koşuyorsa ikincisini
başlatmaz, bekler. İki sürücü aynı köprüye yazarsa turlar birbirini ezer.

| Bayrak | Ne yapar |
|---|---|
| `--tur N` | tur sayar |
| `--faz N` | kapanmış faz sayar |
| `--taban N` | hedef hâlihazırda koşan bir işe aitse tabanı sabitler |
| `--deneme K` | yeniden başlatma tavanı (öntanımlı 3) |
| `--bekle-pid P` | önce o süreç bitsin, taban ondan sonra alınsın |

**Bütçe kapıları (5.30.0).** Profilden okunur, bayrak değildir. İkisi de **nöbetçi
oturumu geneline** bakar ve koşu sebebinden bağımsız çalışır:

| Değişken | Ne bağlar | Ne zaman koy |
|---|---|---|
| `TUR_NOBET_HAM_TAVANI` | oturum boyunca biriken **ham** token (öntanımlı 50.000.000) | her profilde |
| `TUR_NOBET_USD_TAVANI` | oturum boyunca biriken **gerçek dolar** (öntanımlı 0 = kapalı) | yalnız $ raporlayan adaptörde |


> [!WARNING]
> **Döngünün kendi tavanları oturumu bağlamaz — nöbetçininkiler bağlar.**
> 20 Eyl 2026'da ölçülen üç katmanlı arıza, bu ayrımın niçin olduğunu anlatır:
>
> 1. **Döngünün `TUR_TOKEN_TAVANI`'ı önbellekten okunan token'ı saymaz** (bkz.
>    `runners/claude.sh`: `sayac=taze+yaz+cik`). Sağlayıcı ise hepsini faturalar.
>    Ölçülen fark **6,6–11,1 kat** — yani `14000000` yazan bir tavan pratikte
>    ~150 milyon ham token izni demektir. Fark tesadüf değil: %91 önbellek
>    isabetinin tersidir (1 ÷ 0,09 ≈ 11).
> 2. **Nöbetçi eskiden tavan/süre dolmasını "geçici aksaklık" sayıp yeniden
>    başlatıyordu** — durma listesinde yoktu, varsayılan dala düşüyordu.
> 3. **Her yeniden başlatma döngünün sayacını sıfırlıyordu** (`tur-dongu.sh`:
>    `TOP_TOK=0`). Üç deneme = tavanın üç katı.
>
> Çarpım: 14M tavan × ~11 kat × 3 deneme ≈ **460 milyon token.** 18–19 Eylül'de
> ölçülen günlük 453M ve 507M ile birebir örtüşür. Sorun "kontrolsüz döngü"
> değildi — turlar meşru iş yapıyordu; **bütçe bağlamıyordu.**
>
> Bu yüzden `TUR_NOBET_HAM_TAVANI` ve `TUR_NOBET_USD_TAVANI` nöbetçide durur:
> oturum geneline bakarlar, sebepten bağımsızdırlar, sıfırlanmazlar.
>
> **Ölçüm reçetesi:** gerçek faturalanan hacim
> `grep -oE 'ham [0-9,]+' reports/nobetci-*.log` toplamıdır. Döngünün bastığı
> "toplam N token" satırı bunu **vermez**.

> [!IMPORTANT]
> **USD tavanı koymadan önce sor: bu adaptör gerçek dolar raporluyor mu?**
> - `claude-inceleyici.sh` → Claude CLI'ın `total_cost_usd` değerini yazar. **Evet.**
> - `codex-*.sh` → maliyeti sabit `0` yazar, "abonelik" basar. ChatGPT aboneliğinde
>   marjinal token ücreti yoktur. **Hayır.**
> - `openclaw-*.sh` / `opencode.sh` (Alibaba token-plan, Ollama bulut) → ön ödemeli
>   **kota**, dolar değil. **Hayır.**
>
> Cevap hayırsa USD tavanı koyma; ham tavanını kullan. `openclaw.json`'daki
> `cost: 0` alanları bu sağlayıcılar için **doğrudur** — oraya fiyat uydurmak
> tavanın sahte sayıyla tetiklenmesine yol açar, ki bu hiç tetiklenmemekten kötüdür.
> 20 Eyl 2026'da PROJEF'te `TUR_MALIYET_TAVANI=120` tam bu yüzden ölüydü:
> iki aşaması da abonelik/kota. Yanlış güven veriyordu, 0'a çekildi.

> [!CAUTION]
> **`~/.gemini/config/skills/tur` bir SEMBOLİK BAĞDIR**, ayrı kopya değil —
> `~/.agents/skills/tur`'u gösterir, inode'lar aynıdır. PROJEF o yoldan
> koşar ama dosya tektir; bir kez düzeltmek yeter.
>
> **Tuzak (20 Eyl 2026'da yaşandı):** "iki kopya var" varsayıp iki yol üzerinde
> döngüyle yedek alırsan, ikinci tur ZATEN YAMALANMIŞ dosyayı yedekler ve ilk
> turdaki temiz yedeği ezer — geri dönüş yolun yok olur. Yedeği **tek yoldan**
> ve **tek kez** al; aldıktan sonra `ls -la` ile boyutunu orijinalle karşılaştır.
>
> Koşan betikleri her zaman `mv` ile atomik değiştir; yerinde düzenleme koşan
> bash'i bozar.

---

## 1f. Model Kombinasyonu — Hangi Rol Hangi Modelde

İki rol ayrı seçilir. Uygulayıcı kod yazar; **inceleyicinin işi yargıdır** — raporu
doğrular, durumu sıkıştırır ve sonraki promptu yazar. Ucuzlatılacak yer uygulayıcıdır;
inceleyicide tasarruf, döngünün gözünü kör eder.

Profilde iki satır çifti bunu belirler:

```bash
TUR_UYGULAYICI_RUNNER="$HOME/.agents/skills/tur/runners/opencode.sh"
TUR_UYGULAYICI_MODEL="ollama/glm-5.3-flash:cloud"
TUR_INCELEYICI_RUNNER="$HOME/.agents/skills/tur/runners/claude-inceleyici.sh"
TUR_INCELEYICI_MODEL_CLAUDE="opus"
```

**Uygulayıcı seçimi — aynı görev, dört bulut modeli** (10 Eyl 2026; testleri ölçen
koşturdu, modelin iddiasına bakılmadı). Görev: iki fonksiyon + beş test yaz, testleri
koştur, sonucu yaz.

| Model | Sonuç | Sayaç | $/1M girdi·çıktı | ~$/tur |
|---|---|---|---|---|
| `ollama/glm-5.3` | ✅ 5 passed | 15.446 | 1,40 · 4,40 | **0,024** |
| `ollama/kimi-k3` | ✅ 5 passed | 30.269 | 3,00 · 15,00 | 0,104 |
| `ollama/glm-5.3-flash` | ✅ 5 passed | 56.931 | 0,30 · 1,10 | 0,081 |
| `ollama/kimi-k2.7-code` | ✅ 5 passed | 15.070 | 0,60 · 2,50 | 0,047 |
| `ollama/deepseek-v4-flash` | ❌ sunucu hatası | — | — | — |
| `ollama/gpt-oss:120b` | ❌ sunucu hatası | — | — | — |

Dördü de doğru kodu yazdı, fazladan dosya bırakmadı. Ayrışma **kalitede değil,
güvenilirlik ve verimlilikte** oldu. **`glm-5.3` seçildi:** aynı işi Kimi K3'ün yarısı
kadar sayaçla ve 4,3 kat ucuza yapıyor. Kalite kıyası için bağımsız sıralamaların
"agentic coding" sütunu bu oyuncak görevden daha iyi kanıttır (K3 62,2 · GLM 5.3 60,9 ·
GLM 5.3 Flash 56,8 · K2.7 Code 45,7 — yani ad değil ölçüm konuşur: "code" etiketli
K2.7 listenin altında).

Rol kombinasyonları:

| Uygulayıcı | İnceleyici | Durum | Not |
|---|---|---|---|
| `opencode` + `ollama/glm-5.3-flash:cloud` | `claude` + `opus` | ✅ çalışıyor | uygulayıcı $0,00 · inceleyici ~$0,48/küçük çağrı |
| `claude` + `sonnet` | `claude` + `sonnet` | ✅ çalışıyor | en pahalısı; ağır projelerde tur başına birkaç dolar |
| `claude-ssh` + `opus` | `claude` + `sonnet` | ✅ çalışıyor | köprü modu (kod uzak sunucuda) |
| `opencode` + `bailian-cli/qwen3.8-flash` | — | ❌ **erişim yok** | `AccessDenied.Unpurchased` · anahtar geçerli, plan modeli kapsamıyor |
| `opencode` + `bailian-cli/qwen3.8-max` | — | ❌ **erişim yok** | aynı hata |

> [!WARNING]
> Qwen 3.8 ailesi 10 Eyl 2026 itibarıyla hesabın Token Plan'ında **satın alınmamış**
> görünüyor; hata koda değil faturaya aittir. `bl auth login --console` sonrası
> `bl usage token-plan` ile bakılır. Plan yenilenince profildeki tek satır değişir.

> [!CAUTION]
> **İnceleyici kapıyı ÖLÇMELİ, okumakla yetinmemeli.** Kabul kapısı bir komut söylüyorsa
> inceleyici o komutu çalıştırabilmelidir. Adaptörün izin listesi test koşucusunu
> içermiyorsa inceleyici kaynak okumaya düşer, "bitti" mührü **ölçülmemiş** bir iddiaya
> dayanır ve bu 26 tur boyunca fark edilmeyebilir (ölçüldü: PROJED, 11 Eyl 2026).
> Claude adaptöründe `TUR_INCELEYICI_OLCUM` ile projeye özgü komut eklenir.
> Sağlık denetimi bu durumu "inceleyici-ölçemedi(N.ardışık)" diye sayar.

> [!NOTE]
> **Düz `ollama` ve `openclaw.sh`'ın metin yolu inceleyici OLAMAZ.** İnceleyicinin asıl
> çıktısı metin değil DOSYADIR — sonraki turun promptunu `prompts/ACTIVE_TURN.md`'ye
> yazmazsa döngü ilerleyemez. Metin döndüren arayüzler yalnız uygulayıcı ya da
> elle-inceleme (`bekle-inceleyici.sh`) rolünde kullanılır. Bkz. §0b.
> OpenClaw için iki adaptör vardır: `openclaw-uygulayici.sh` (uygulayıcı; ajan `write`+`exec`
> taşır, ölçüldü 18 Eyl 2026) ve `openclaw-inceleyici.sh` (inceleyici; dosyayı ADAPTÖR yazar,
> yalnız köprü dosyalarına).

---

## 1g. Kapı Kiti — Ezilme · Bağsız Modül · Beyan · Kilit (5.29.0)

**Niçin.** 10–17 Eyl 2026'da gözetimsiz döngüde testler YEŞİLKEN şunlar ölçüldü: bayat kopyanın
üstüne yazılan başka fazın kodu (ezilme), hiçbir uca bağlanmayan onlarca "kütüphane" modülü
(bağsız), göç dosyası olmadan canlı veritabanına elle DDL, elle yazılmış kanıt/damga dosyası.
Kapılar kurulduktan sonra kullanıcı bir açık daha gösterdi: kapıya takılan ajan kodu düzeltmek
yerine commit'e `Bilincli-Silme: kod temizliği` yazıp geçebiliyordu. Kural yazmak kapı kurmak
değildir; bu kit her projeye aynı kapıları kurar.

Kanonik dosya `kapilar/tur_kapilari.py` (tek dosya, standart kütüphane, Python ≥ 3.8). Projeye
`tools/tur_kapilari.py` olarak **kopyalanır** (CI ve kanca beceri dizinini görmez); sürüm kayması
`tur tani`da görünür, `tur kapi guncelle PROJE` yükseltir.

```bash
tur kapi kur PROJE        # kit + .githooks (pre-commit · commit-msg · pre-push) + .tur-kapilar.json
tur kapi olc PROJE        # bağsız taban ölçümü → süreli borç listesi (faz BELIRSIZ, +45 gün)
tur kapi durum            # bütün projeler: kit sürümü · kanca · borç · süresi geçen borç
tur kapi beyanlar PROJE   # ⚑ beyan defteri (Bilincli-Silme / Kapi-Degisikligi / Cekirdek-Degisiklik)
tur kapi bagsiz PROJE --liste
tur kapi devam PROJE      # kapı durdurmasını incele ve kaldır (.tur-KAPI-DUR)
tur kapi sina             # kit kendini geçici depoda kasten bozar (46 denetim)
```

| Hüküm | Kırmızı olur | Geçer |
|---|---|---|
| **Ezilme** | commit başka commit'in eklediği ≥8 anlamlı kod satırını (ya da bir CI adımını) siliyor ve satırlar hedef ağaçta hiçbir yerde yok | satır taşınmışsa; konu TEK faz taşıyor ve ekleyenin tek fazıyla aynıysa; insan beyanı dosyayı adlandırıyorsa |
| **Beyan** | dosyayı adıyla (yol / uzantılı ad / ≥2 parçalı modül yolu) söylemiyor · dayanağı yok (F12 · K3 · sha · ADR-7 · #12 · YYYY-AA-GG) · **gözetimsiz koşuda HER beyan** | insan yazdı, dosya + dayanak var — yine de `⚑` basılır |
| **Bağsız** | erişilemeyen yeni aday modül · listede olup artık bağlı olan satır · fazsız/tarihsiz borç | borç listesindeki modül. **Süresi geçen borç 5.30.0'dan beri UYARIDIR** (`⏰`): gündelik commit'i durdurmaz; `tur tani` · CI · `--kati-borc` kırmızı yakar |
| **Kapı ayarı** | `.tur-kapilar.json` / kit / `.githooks/` / `korunan_yollar` değişti ve geçerli `Kapi-Degisikligi:` yok · gözetimsizde her değişiklik | borç satırı SİLMEK her zaman serbest |
| **Kapsam** (kit 1.2.0, UYARI) | tur diff'inde fazın `dosyalar:` listesi + `kapsam.izinli` dışında dosya var | listede/dizin altında/izinli desende · defter ya da faz bulunamazsa `ℹ ölçülemedi`, sayılmaz. `kapsam.kati=true` kırmızı yapar; `etkin`/`kati` gevşetmek ve `izinli` genişletmek beyan ister |
| **Ezilme kabul defteri** (kit 1.3.0) | — | `.tur-ezilme-kabul.json`: insan imzalı, gerekçeli (≥20 kr) `{commit,dosya,gerekce,karar_veren,tarih}`; bulguyu kırmızıdan `✓ kabul defteri`ne çevirir. Gözetimsizde defter turun TABANINDAN okunur (ajan kendini aklayamaz); defter bir kapı dosyasıdır (`Kapi-Degisikligi:` ister). `kabul liste` · `kabul oner --aralik A..B` (iskelet, yazmaz) |
| **Kilit** | `kilitli` dosyanın özeti değişti | — |
| **Çekirdek** | `cekirdek` desenine uyan dosya `Cekirdek-Degisiklik:` beyansız değişti; gözetimsizde beyan etkin fazı (`TUR_FAZ_ID`) göstermiyor | beyan + dayanak |

**Katmanlar — biri atlanırsa öbürü tutar.**
1. **Kanca** (`core.hooksPath=.githooks`). `--no-verify` atlar; bu yüzden tek başına kapı değildir.
2. **Tur sonu kapısı.** Sürücü her turdan sonra `tur_kapilari.py tur-sonu --aralik <tur öncesi>..HEAD`
   koşturur (gözetimsiz hükümle). Kırmızıysa inceleyici KOŞMAZ, `.tur-KAPI-DUR` yazılır, döngü
   **kalıcı** durur (`--zorla` atlatmaz). İnsan bulguları okuyup `tur kapi devam PROJE` der
   (komut dosyayı gösterir, onay ister, kaldırır).
3. **Başlatma kapısı (5.30.0'da yumuşadı).** `tur baslat` kitsiz projede döngüyü REDDETMEZ:
   kiti **asgari kipte kendisi kurar** (ezilme + beyan + kapı ayarı + kilit; bağsız ölçümü
   kapalı, sebebi yazılı) ve kurulum commit'ini beyanıyla atar. Ürün köklerini insan
   doldurup `tur kapi olc PROJE` deyince bağsız kapısı da açılır. Sağlıksız kit
   (`durum --kati`) yine durdurur. Kendi EŞDEĞER kapısı olan proje kit yerine iki komut verir: `TUR_KAPI_DURUM`
   (sağlık; çıkış 0) ve `TUR_KAPI_TUR_SONU` (sürücü her turdan sonra `TUR_ARALIK=<önce>..HEAD`
   ve `TUR_GOZETIMSIZ=1` ile koşturur; çıkış ≠ 0 döngüyü durdurur). İkisi birlikte zorunludur;
   eşdeğerlik iddiası beyan kurallarını (dosya + dayanak, gözetimsizde geçersiz, kapı ayarı
   beyanı) kapsamalıdır. Bilinçli muafiyet yalnız kod içermeyen proje için:
   `TUR_KAPI_ZORUNLU=0` + `TUR_KAPI_NOT`.
4. **CI** (varsa): `ezilme --aralik`, `bagsiz`, `beyanlar --aralik`. Proje testi `durum --kati`
   çağırır; kancasız klonda paket kırmızıdır (CI ortamında kanca denetimi atlanır).
5. **Sürücü commit'i kancada reddedilirse** değişiklik sahnede kalıp sonraki turda ezilmez:
   döngü `COMMIT KAPIDA DURDU` diye durur.

**Beyan kuralı — pazarlıksız.** `Bilincli-Silme:` ve `Kapi-Degisikligi:` **insan kararıdır**.
Uygulayıcı ajan (Gemini, Sonnet, Codex…) bunları yazmaz; `TUR_GOZETIMSIZ=1` (sürücü dışa aktarır)
ya da `Tur<N>:` konusu altında beyan geçersizdir ve kendisi bulgudur. Dayanak da yazılabilir bir
metindir — asıl güvence gözetimsiz yasağı ve `⚑` defterinin insan tarafından okunmasıdır.
`~/.gemini/GEMINI.md` 1.9b ve `tur gemini` MUTLAK KURALLAR 8–10 aynı şeyi söyler.

**Yeni proje.** `tur kur PROJE` → `tur kapi kur PROJE` → `.tur-kapilar.json`'da `urun_kokleri`,
`arac_kokleri` (glob değil, açık liste), `kilitli`, `cekirdek`, `hizli_test`, `tam_test` →
`tur kapi olc PROJE` → kurulum commit'i (`Kapi-Degisikligi: … — <tarih>`). Dil desteklenmiyorsa
`bagsiz.kapali_sebebi` yazılır; sebepsiz kapalı kapı `durum --kati`da kırmızıdır.

## 1h. GitHub Kipi — Döngü Mac'te Koşar, İşini GitHub Düzeninde Yapar (5.36.0)

**Niçin:** PROJEH projeleri GitHub merkezli (kullanıcı + the assistant + bulut Claude/Codex, `main` onaysız,
PROJEG'te `main` = 5 dk içinde canlı). Tek uzun dalda biriken tur işi hem ekipten görünmüyordu hem
de birleşince hepsi birden canlıya çıkıyordu. Döngünün kendisi Mac'te kalır (DeepSeek/Codex/OpenClaw
orada); değişen, işin GitHub'a nasıl aktığıdır. **Kip kapalıyken (varsayılan) hiçbir davranış değişmez.**

| Adım | Ne olur | Nerede |
|---|---|---|
| Tur başı | Güncel `main`'den faz dalı: `tur/<issue-no>-<faz>` (başlığında faz geçen Issue yoksa `tur/<faz>`). Aynı faz sürüyorsa aynı dal; `main` ilerlediyse içeri alınır, çakışırsa **durur**. Önceki faz dalı birleşmemişse **durur** (yeni faz onun işini göremez). | `tur-github.sh dal` |
| Mühür ölçümü | Dal GitHub'a itilir, PR açılır (`Closes #N`), PR'daki GitHub test koşusu beklenir; günlükten pytest özeti okunup mühür kapısına verilir. Kırmızı iş (izin listesinde değilse) = hata. Kabul dosyası ağaçta yoksa = hata. Aynı commit ikinci kez beklenmez (`.tur-github-olcum`). | `TUR_MUHUR_OLCUM_KOMUTU="… tur-github.sh olc"` |
| Faz mühürlendi | `TUR_GITHUB_BIRLESTIR=otomatik`: PR birleştirilir, Issue kapanır, sonraki tur yeni `main`'den yeni dal açar. `=bekle`: PR'a not düşer, döngü durur. **Birleştirme ancak bu dalın kodunu içeren YEŞİL bir ölçümle olur**; yoksa yeniden ölçer, kırmızıysa birleştirmez. | `tur-github.sh birlestir` |
| Tur sonu | Tur özeti "Tur günlüğü — PROJE" Issue'suna ve faz Issue'suna yorum olarak düşer. | `tur-github.sh ozet` |
| Her tur başı | "Tur kontrol — PROJE" Issue'sundaki yeni `/tur` komutları okunur (yalnız `TUR_GITHUB_YETKILI`). | `tur-github.sh komut` |

**GitHub'dan yönetim** ("Tur kontrol — PROJE" Issue'suna yorum):
`/tur durum` · `/tur dur` (bu turun sonunda temiz durur) · `/tur sonraki` · `/tur baslat [N]` (N fazlık paket;
**yalnız Mac'te bekçi açıkken**: `tur github PROJE bekci --arka`, 5 dk'da bir okur).

**Kurulum:** `tur github PROJE kur` → etiket + iki Issue açar, profile eklenecek satırları basar:
```bash
TUR_GITHUB=1
TUR_GITHUB_UZAK=github                 # GitHub'ı gösteren git uzağı
TUR_GITHUB_BIRLESTIR=otomatik          # otomatik | bekle
TUR_GITHUB_IZINLI_KIRMIZI="Ön yüz — kalite (copy:check + eslint)"   # birleştirmeyi durdurmayan iş adları (| ile)
TUR_MUHUR_OLCUM_KOMUTU="bash $HOME/.agents/skills/tur/scripts/tur-github.sh olc"
TUR_MUHUR_TAM_PAKET_DOSYASI="reports/olcum_github.md"
```

**Ölçülmüş tuzaklar (24 Eyl 2026 sınav deposunda):**
- GitHub **arama dizini** yeni Issue'yu dakikalarca görmez: `gh issue list --search/--label` ile arayan
  kod her çağrıda "yok" sanıp **aynı Issue'yu tekrar açtı** (#4 #5 #6). Issue araması REST listesiyle,
  özel Issue'lar yerel önbellekle (`.tur-github-issue-*`) yapılır.
- Önbellekte `" 0 "` aramak kırmızı satırdaki `0 error`'u yeşil sandı ve **kırmızı PR birleşti**. Durum
  alanı konumuyla okunur; birleştirme yalnız bu dalın kodunu içeren yeşil ölçümle olur.
- macOS'ta GNU `timeout` yok → `perl alarm`.
- Kabul yolları pytest köküne göredir (`tests/x.py` aslında `backend/tests/x.py`): varlık denetimi
  önce olduğu gibi, sonra `TUR_GITHUB_TEST_KOK` (varsayılan `backend`) altında arar. Kökte arayan ilk
  sürüm gerçek projelerde her fazı "kabul dosyası yok" diye kırmızıya düşürürdü.
- Projenin tur sonu kapısı sunucuda tam paket koşuyorsa GitHub kipinde gereksizdir: PROJEF'te
  `TUR_KAPI_TUR_SONU='TUR_OLCUM_SUNUCU=0 bash tools/tur_olcum_paketi.sh'` (yerel kapılar kalır).
- Paket sonu kontrolünde koşunun GENEL sonucuna bakma: izin verilen kırmızı iş (eslint) onu "failure"
  yapar. İşleri tek tek değerlendir (PROJEG profili `TUR_PAKET_KONTROL`).

**Sınanan yollar:** dal açma (Issue'lu/Issue'suz) · ölçüm + PR + `Closes #N` · mühür ✓ (önbellekten) ·
otomatik birleştirme + Issue kapanması · özet · `/tur durum|dur|<bilinmeyen>` + tekrar işlememe ·
kırmızıda mühür `devam` · kırmızıda birleştirme reddi · düzeltince yeniden ölçüp birleştirme.

**GitHub sohbetinde (claude.ai/code):** proje depolarında `.claude/skills/tur-github/SKILL.md` bulunur;
bulut oturumu tur durumunu okur, `/tur` komutlarını Issue'ya yazar ve elle kipte sıradaki tur promptunu
üretir (döngüyü kendisi koşturamaz — ajan CLI'leri Mac'te). Kaynak: `resources/tur-github-SKILL.md`.

## 2. Kademeli Yükleme (Progressive Disclosure) Mimarisi

1. **Katman 1 (İndeksleme):** Yalnızca YAML frontmatter (`name`, `description`) bellektedir (~50 token).
2. **Katman 2 (Orkestrasyon):** Bu ana kılavuz (`SKILL.md`) yalnızca kullanıcı tur raporu verdiğinde veya prompt istediğinde açılır.
3. **Katman 3 (Kaynaklar & Şablonlar):** İhtiyaca göre, ayrı ayrı açılır — hepsi birden değil:
   - `resources/prompt_template.md` — yalnızca yeni prompt üretilirken.
   - `resources/state_manifest_template.md` — yalnızca `CURRENT_STATE.md` kurulurken/sıkıştırılırken.
   - `resources/otomatik_dongu.md` — **yalnızca** gözetimsiz döngü kurulurken/koşarken. Elle biçimde açılmaz.
   - `resources/inceleyici_talimat.md` — yalnızca inceleyici adaptörü çağrılırken.
   - `resources/yol_haritasi_sablon.md` — yalnızca yeni bir yol haritası kurulurken (§1b).
   - `resources/yol_haritasi_uretim_promptu.md` — yalnızca bir projeye sıfırdan
     yol haritası kurdururken; plancı ajana verilecek promptu içerir.
4. **Katman 4 (Yardımcı Araçlar):** `scripts/sanitize_log.py` gibi betikler doğrudan kabukta çalıştırılır; ham loglar sohbete dökülmez.

---

## 3. Proje Profili & Bağlam Bütçesi

İskelet evrenseldir; projeye özgü tüm kurallar **PROFİLDEN** gelir. Sırayla ara:
Proje kökündeki hafıza dosyaları (`CLAUDE.md` / `MEMORY.md` / `CURRENT_STATE.md` / proje notları) → konuşma geçmişi → yoksa kullanıcıya BİR KEZ sor ve profil oluşturmayı öner.

Profilde olması gerekenler:
- **Çalışma dizini ve dal:** (Repo yolu, branch, worktree izinleri)
- **Token & Bağlam Tavanı:** Türkçe metinde ~2,5 karakter = 1 token. Tavan **Blok B için ≤ 6 KB
  (~2.400 token)**; Blok A bunun dışındadır çünkü dondurulduğunda faturalanmaz. Toplam prompt
  (A+B) **9 KB'ı aşamaz**. Eski "3.500 token / ~15 KB" ifadesi kendi içinde tutarsızdı (15 KB
  Türkçe ≈ 6.000 token) ve gevşekliğe yol açıyordu; ölçülen gerçek 11 KB'lık promptlardı.
- **State vs. Log Ayrımı:** Yaşayan sistem durumu (`CURRENT_STATE.md`) ile geçmiş turların detayları (`ARCHIVE_LOG.md`) profilde ayrı tanımlanır.
- **Mutlak Yasaklar:** (Deploy yok, doğrudan main'e push yok, şu dosyalara dokunma, mimari sabitleri koru vb.)
- **Gizlilik & Sır Kuralları:** Parolalar, tokenlar argv veya loglarda geçemez; gerçek müşteri verisi redakte edilir.
- **Mimari Sınırlar:** Hangi katman neyi bilmez ve bunlar `git diff` ile nasıl taranır?
- **Test ve CI Kuralları:** Tam test komutu, CI nöbetçi kuralları, bilinen kırılgan testler.
- **Kaynak Sınırları:** Hız sınırları, eşzamanlılık kapasitesi, paylaşılan veritabanı.
- **Paylaşılan Durum Sahipliği:** Paralel koşan testlerin çakışmaması için veri anahtarı sahiplikleri.
- **Commit Formatı:** Projeye özgü commit kuralı.

---

## 4. Rapor İncelemesi & Durum Sıkıştırma (Compaction)

Rapor geldiğinde sırayla şu 7 adımı işlet:

1. **Bağımsız doğrula.** Erişimin varsa raporun kritik iddialarını KENDİN ölç: dosyaları oku, taramaları tekrarla, hesapları yap, canlıyı yokla. Ajanın "0 eşleşme" demesi ölçüm değildir. Erişimin yoksa hangi iddiaları doğrulayamadığını açıkça söyle. Kod taşındı/değişmedi iddiaları için fonksiyon gövdelerini eski commit'ten çıkarıp string olarak karşılaştır.
2. **İddia ve ölçümü ayır.** "Ölçüldü" yazan her satırın ham verisi var mı? Çıkarımı PASS sayan raporu geri çevir.
3. **Gömülü bulguyu çıkar.** En kritik bulgu çoğu zaman raporun ortasında bir yan cümledir (sapmalar ve "beklenen—ölçülmedi" bölümlerini özellikle tara). Manşete taşı.
4. **Sapmaları değerlendir.** İyi sapma (plansız ama gerekçeli ölçüm, hatayı dürüstçe bildirme) övülür; kötü sapma (kapsam kayması, kural esnetme, sessiz değişiklik) sonraki prompta kural olarak eklenir.
5. **Kullanıcı kararlarını ayıkla.** Mimari, bütçe, bağımlılık kararları kullanıcınındır. 3-4 seçenek, her birinin bedeli/riski birer cümleyle sunulur; önerilen ilk sıraya konur ama kararı kullanıcı verir.
6. **Skoru dürüst ver.** Onay, düzeltme turu veya red — ölçümlü gerekçeyle.
7. **Durumu sıkıştır (State Compaction):** Gelen raporu geçmişin üzerine ekleyip dev metinler üretme.
   - Yaşayan sistem durumunu, şemayı ve iddiaların güncel durum tablosunu en fazla 20 KB'lık `CURRENT_STATE.md` dosyasına işle.
   - Ham CI loglarını ve eski tur detaylarını `ARCHIVE_LOG.md`'ye devret (diskte kalır, prompta girmez).

---

## 5. Prompt Anatomisi (Prompt Caching & Prefix Freeze Sırası)

> [!CRITICAL]
> **PROMPT CACHING (PREFIX FREEZE) İLKESİ:**
> LLM API'lerinde (Alibaba, Anthropic, DeepSeek) KV-Cache girdi metninin **başından (prefix)** eşleştiği sürece %80-90 kota indirimi sağlar.
> Bu nedenle **Sabit Kısıtlar ve Anayasa en başta (Blok A)**, **Dinamik Değişen Görevler en sonda (Blok B)** yer almak ZORUNDADIR.

Prompt TEK bir kod bloğu olarak üretilir ve doğrudan semantik adıyla `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md` (ve otomasyon kolaylığı için `prompts/ACTIVE_TURN.md`) dosyasına yazılır:

### BLOK A: DONDURULMUŞ PREFIX (Statik — Turlar Arasında Harfi Harfine Aynı)

> [!IMPORTANT]
> **5.34.0 — Blok A'yı model değil sürücü yerleştirir.** Profil dizininde `<PROJE>.blok-a.md`
> varsa (ya da `TUR_BLOKA_DOSYASI` verilmişse) döngü ve `tur devral`, inceleyici promptu yazdıktan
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

## 6. Kalıcı Kurallar (Gerçek Hatalardan ve Kota Patlamalarından Kazanıldı)

### A. Token Ekonomisi ve IPC Kuralları
- **Dosya üzerinden el sıkışma zorunludur:** Raporlar ve promptlar sohbete yapıştırılmaz; `reports/` ve `prompts/` dizinleri üzerinden taşınır.
- **Her turda taze sohbet (Fresh Session):** Canlı hafıza `CURRENT_STATE.md` dosyasında tutulduğu için inceleyici oturumu saatlerce açık bırakılmaz; her turda taze sohbet açılır.
- **Prompt Caching ihlal edilemez (Prefix Freeze):** Sabit kuralların sırasını veya başlığını turlar arasında milimetrik bile değiştirme. Dinamik içerik (SHA, işler) daima en altta kalır.
- **Push değil Pull mimarisi:** Prompt içine kod blokları veya ham grep kesitleri yapıştırma. Ajana dosya yolunu, sembolü ve beklenen arayüzü ver; gövdeyi kendisinin okumasını (`read_file` / tool) şart koş.
- **State (Durum) ve Log (Kayıt) birbirine karışamaz:** 512 KB'lık rapor birikmesi tasarım hatasıdır. Canlı durum `CURRENT_STATE.md` (max 20 KB), tarihçe `ARCHIVE_LOG.md`'de tutulur.
- **Log Sanitization (Ham log taşkını yasağı):** CI veya test hatası incelenirken ajana binlerce satırlık log boca edilmez. `scripts/sanitize_log.py` ile yalnızca ilgili `FAILURES:` / `AssertionError` bloğu (en fazla 50-100 satır) filtrelenerek verilir.
> 🔬 **Prefix'i kıran tek karakter (ölçülmüş vaka, 7 Eyl 2026 · Tur58–62).** Beş turun Blok A'sı da
> tam 2689 bayttı ama beş md5 de farklıydı; tek fark rapor yolundaki `Tur58`→`Tur62` idi. Beş turun
> tamamı cache'siz faturalandı. Aynı promptların Blok B'sinde ise "Sert Kabul Kriterleri" =
> "Kapsam Kilitleri" kopyası (492 B), "Bozma Özeti" = atomik işlerin özeti (183 B), "Hedef Dosyalar" =
> topoloji tekrarı (228 B), ondalıklı hipotezler (~1 KB) ve gömülü Python (~0,7 KB) vardı.
> Tur62 promptu düzeltilmiş şablonla yeniden yazıldığında Blok B **8.375 → 4.495 B (%46)** düştü ve
> hiçbir olgu kaybolmadı. Aşağıdaki dört kural bu ölçümden çıktı.

- **Tekrar yasağı (Zero-Duplication):** Blok B'de hiçbir olgu iki bölümde geçmez — dosya listesi,
  sayaçlar, bozma adımları, kabul kriterleri tek bölümde durur. Prompt üretmeden önce kendine sor:
  *bu cümle yukarıda başka bir başlık altında zaten var mı?*
- **Hipotezi formülle ver, sonuçla değil (Anti-Anchoring):** `~67.838,45 TL` yerine
  `Tur56 tabanı 65.544 + 1.810/gün × geçen gün`. Metin kısalır **ve** ajan kendi ölçümünü senin
  sayına demirlemez. Ölçüm saparsa sapma raporlanır, hipotez düzeltilmez. Ayrıca **değişmemesi
  beklenen** büyüklükleri ayrıca listele — değişirlerse turun manşeti odur.
- **Ölçüm betiği prompta gömülmez, depoda yaşar:** Prompt içine çok satırlı Python/SQL yapıştırmak
  Pull ilkesinin ihlalidir ve her tur yeniden faturalanır. Betik `tools/` altında kalıcı bir araç
  olur, prompt onu tek satırla çağırır (`tools/tur_olcum.py --kuyruk gm,sla`). Araç henüz yoksa,
  onu yazmak turun **birinci işidir** — ikinci turdan itibaren bedava gelir.
- **Aynı sayı dört belgeye elle yazılmaz:** Bir ölçüm kılavuz + CLAUDE.md + tur raporu + hafıza +
  dış raporlara kopyalanıyorsa, kopya sayısı kadar çıktı token ödenir. Sayı TEK makine-okunur
  kaynakta tutulur (`.olcum/*.json`); belgeler ya oradan üretilir ya da atıf verir. Nesir metin
  ölçümün **anlamını** taşır (*"doğrusal model üçüncü kez tuttu"*), rakamı değil.
- **Adım ufku granülaritesi (eski adı: "flash model granülaritesi"):** Sınır modelin adından değil,
  turdaki **ardışık adım sayısından** gelir. Uzun bağlamlı ajan çalışmalarında başarı oranı ~5. adımdan
  itibaren tekdüze düşüyor; kısa ufukta %40-50 olan oran uzun etkileşim geçmişine gömüldüğünde %10'un
  altına inebiliyor. Bu eğri her modelde var, ucuz modellerde daha dik. Bu yüzden atomik iş sayısı
  **§5'teki 2-3 sınırıyla zaten kapalıdır**; ayrıca bir "flash modeller için" istisnası tanımlanmaz.
  Ölçülen karşı örnek (8 Eyl 2026): `bailian-cli/qwen3.8-flash` üç işli bir turda (dosya yaz · komut
  çalıştır · rapor üret) üçünü de doğru yaptı, `wc -c`=34 ve çıktı=5 iddialarının ikisi de bağımsız
  doğrulandı, maliyet $0,0040. Model etiketine bakıp iş sayısı kısmak ölçümle desteklenmiyor.
- **Dosya Çekişmesi ve İcra Topolojisi (File Contention Anti-Pattern):** Bir turdaki atomik işler AYNI dosyalara (özellikle monolitik frontend veya çekirdek dosyalara) dokunuyorsa, uygulayıcı ajan bu işleri paralel alt-ajanlara salamaz (merge conflict, kod ezmesi ve churn üretir). Böyle durumlarda icra SERİ (sequential / single-thread) yürütülür; paralel alt-ajanlar yalnızca tamamlanan diff'i bağımsız boyutlardan sınamak için (Adversarial Verification) devreye sokulur. Promptta 'İcra Topolojisi' açıkça beyan edilmelidir.
- **Tek Dosyada Durum Yığılması (Single-File Blast Radius):** Tek bir monolitik dosyada (örn. `app.js`) birden fazla derin durum (state) yönetimi gerektiren özellik tek bir tura yığılamaz. Ya işler ayrık dosya sınırlarına göre dilimlenmeli (Backend vs Frontend vs YAML) ya da aynı dosyada çalışılıyorsa iş sayısı 1-2 ile sınırlandırılmalı ve sırayla yürütüleceği şart koşulmalıdır.

### B. Doğrulama ve Kanıt Kuralları
- **Ölçülmeden "doğrulandı" denmez.** Çıkarım ≠ ölçüm. Ölçülemeyen "ölçülmedi" diye raporlanır.
- **Tek koşu ölçüm değildir.** Paylaşılan duruma veya zamanlamaya dokunan paketler **3 ARDIŞIK KOŞUYLA** ölçülür.
- **Kararsızlığı kör avlama; veriyi yakala.** ~1/20 düşen testi aramak yerine tam çıktıyı dosyaya kaydetme (`> log 2>&1`) kuralı koy.
- **Yeni testin düşebildiği kanıtlanır (Kasten Bozma).** Kırmızıya dönmeyen koruma testi hiçbir şey kanıtlamaz. Yeni koruma eklendiğinde kasten bir ihlal üretilip testin yakaladığı ham logla rapora girer.
- **Kanıt kanalı çift yönlü olmalı.** Negatif kontrol daima ölçülür.
- **Davranış değişmeyen refactor'da ALTIN ÇIKTI (golden) kullan.** Değişiklikten önce çıktı sabit girdiyle yakalanır, dosyaya yazılır, commit'lenir; sonra bayt bayt karşılaştırılır.
- **Devralınan ihlaller mandal (ratchet) listesinde tutulur.** Düzeltilmeyen ihlaller kalıcı bir testte adlandırılmış katı listede toplanır (liste uzayamaz).
- **Paylaşılan durumda sahiplik yazılır.** Paralel koşan testler hangi kayda dokunacağını kod içinde ilan eder.
- **Kaynak sınırları test tasarımından ÖNCE ölçülür.** Hız sınırı, oturum kapasitesi baştan prompta yazılır.
- **Sayım değiştiren değişiklikte tüm iddialar taranır.** Öğe eklendiğinde sayaçlar (`toHaveLength` vb.) aynı adımda güncellenir.
- **Ölçüm ortamının kendisi ölçülür.** Test toplayıcının dosya sayısı ve servislerin ayakta oluşu doğrulanır.
- **Çürütülen teşhis silinmez** — "ilk teşhis şuydu, ölçüm şunu gösterdi" biçiminde kayıtta kalır.
- **Metin taramaları büyük/küçük harf duyarsız (-i) + bağımsız ikinci araçla.**
- **Zaman bütçesi her promptta; tam test paketi turda en fazla bir kez.**
- **Commit mesajı dosyadan (`git commit -F`); mesaj düzeltmek için ASLA `git stash`.**
- **Devralınan sayılara güvenme.** Test sayıları her turun başında yeniden ölçülür.
- **Ham çıktı rapora girer** (redakte edilerek ve filtrelenerek).
- **Sırlar asla argv/ortam değişkenine girmez.**
- **Mimari sınırlar her turda taranır.**
- **Kullanıcı kararı ajana devredilmez.** Ajan seçenek üretir, kullanıcı seçer, karar prompta bağlayıcı girer.
- **Geri alınabilirlik:** Sistem durumunu değiştiren her ölçüm aynı turda geri alınır ve doğrulanır.
- **Sapma gizlenmez.** Ajanın kendi hatasını bildirmesi ödüllendirilir; gizlenen hata turu reddettirir.

### C. Proje İzolasyonu & Çapraz Sızıntı Önleme (Anti-Leakage)
- **Mutlak Proje Sınırı (Zero Cross-Project Leakage):** İnceleyici ve uygulayıcı ajanlar, üzerinde çalışılan AKTİF proje dışındaki hiçbir projenin adını, dizinini, veritabanını veya mimari terimlerini aktif projenin bağlamına dahil edemez.
- **`profiller/` Dizin İzolasyonu:** `profiller/` dizininde kayıtlı diğer projelere ait `.env` dosyaları genel taramalarla veya toplu listelemeyle belleğe ALINMAZ. Her turda yalnızca çalıştırılan projenin kendi profili okunur.
- **Kılavuz ve Şablon Temizliği:** Kılavuzlarda, örnek dosyalarda ve şablonlarda ASLA gerçek kullanıcı projelerinin adları kullanılamaz; daima evrensel yer tutucular (`ORNEK_PROJE`, `PROJE_A`, `PROJE_B`, `{PROJE}`) kullanılır.
- **Çapraz Sızıntı Taraması (Leakage Guard Check):** İnceleyici ajan her tur promptu (`prompts/`) veya durum raporu (`CURRENT_STATE.md`) oluşturduktan sonra metni kontrol eder. Eğer metinde aktif proje harici yabancı bir proje ismi veya dosya yolu tespit edilirse, dosya diske yazılmadan önce derhal temizlenir.

### D. Gözetimsiz Koşum Kuralları (9 Eyl 2026 gecesi · 3 proje · 30 tur · ölçüldü)

Bir gecede üç plan gözetimsiz koştu (PROJED Faz75-84 · PROJEC P01-P10 · PROJEF 68-77).
Aşağıdaki kuralların HEPSİ o gecede fiilen kırılan bir şeyden çıktı; hiçbiri tahmin değildir.

**D1 — Talimat, inceleyicinin OKUDUĞU yere sabitlenir; atıf verilen dosyaya değil.**
Yol haritası ayrı bir dosyadaysa inceleyici onu bağlayıcı saymaz; `ACIK_SORUNLAR.md`'nin EN
BAŞINA ⚑ başlıklı kalıcı talimat bloğu konur (sıra, bağımlılık, yasaklar, Blok A md5'i).
*Ölçüm:* PROJEF'te talimat yalnız yol haritası dosyasının içindeydi → inceleyici iki turu
plan dışı işe harcadı (biri yasaklı push/deploy istedi ve uygulayıcı haklı olarak reddetti).
PROJEC ve PROJED'da aynı talimat `ACIK_SORUNLAR.md` başındaydı → 20 turda sıfır sapma.

**D2 — Blok A kendiliğinden bozulur; md5'i talimata YAZ.**
Talimata hem doğru md5 hem de üretme komutu konur:
`awk '/^=== BLOK B/{exit} {print}' prompts/<referans_tur>.md` — "bayt bayt kopyala, yeniden yazma".
*Ölçüm:* PROJEF'te md5 sabitlenmemişti; dört ardışık turun Blok A'sı dört farklı md5 üretti,
önbellek her turda kırıldı.

**D3 — Gözetimsiz döngüde hiçbir izin "sor" (ask) durumunda bırakılamaz.**
Onaylayacak insan yoktur; süreç sonsuza kadar askıda kalır.
*Ölçüm:* OpenCode'da izin nesnesi eksik tanımlanınca koşum 1,5 saat sessizce bekledi.

**D4 — Çalışan betik `mv` ile değiştirilir, üzerine yazılarak DEĞİL.**
Bash betiği bayt konumundan tembel okur; yerinde yazma koşan döngüyü bozar. `mv` yeni inode
üretir, çalışan süreçler eskisini okumaya devam eder. (Aynı kural symlink'li skill dizini için de geçerli.)

**D5 — DUR dosyası İNCELEYİCİ KOŞARKEN konur.**
Sürücü DUR'u iki yerde denetler: turun başında ve inceleyiciden ÖNCE. Uygulayıcı çalışırken
koyarsan inceleyici atlanır → sonraki tur promptu üretilmez → pointer bayat kalır ve döngü
bir daha başlatılamaz. İnceleyici başladıktan sonra koyarsan tur tam biter, pointer bağlanır,
yeni tur başlamaz. Doğrusu budur.

**D6 — Bilinmeyen `--seçenek` HATA verir, sessizce yutulmaz.**
*Ölçüm:* `tur-baslat PROJE --kontrol` (4.x) yazımında bayrak proje adından sonra geldiği için hiç
okunmadı; kuru çalıştırma sanılan komut profil tavanıyla 12 turluk gerçek döngü başlattı.
Bayraklar sıradan bağımsız ayrıştırılır ve tanınmayan `--*` argüman hatayla durur.

**D7 — Tavan doldu ≠ arıza; kontrol noktasıdır.**
Token/süre/tur tavanı dolduğunda döngü temiz durur ve sonraki tur promptu hazır kalır. Doğru
davranış: harcamayı ölç, gerekiyorsa tavanı **açıkça ve gerekçesiyle** yükselt, kalan slotla
devam et. Sessizce yükseltmek koruma kavramını yok eder. *Ölçüm:* bir gecede üç kez doldu, üçü de
temiz duruş + devam noktasıydı.

**D8 — Deploy/push yasaksa KAPILAR KOD DÜZEYİNDE ölçülür, canlıda değil.**
Kod sunucuda commit'lense bile deploy yasağı yüzünden canlı eski sürümü çalıştırır; canlı ölçüm
"iş yapılmamış" gibi görünür. İnceleyici bunu eksik iş sanıp deploy isteyen tur yazarsa uygulayıcı
haklı olarak reddeder ve slot boşa gider. Kapı kaynak kodda doğrulanır; deploy borcu insan kararıdır,
tek satır not düşülüp sıradaki maddeye geçilir.

**D9 — Uygulayıcı, döngünün kendi defterine (`reports/DONGU_GUNLUGU.md`) YAZMAZ.**
Orası sürücünün kaydıdır. *Ölçüm:* bir uygulayıcı oraya kendi kapanış özetini yanlış zaman
damgasıyla yazdı ve izleme zincirini kirletti. Prompta açık kısıt olarak konur.

**D10 — Günlük satırlarına TARİH yazılır, yalnız saat değil.**
Günlük geceler boyunca birikir; tarihsiz saat damgaları eski satırların yeni olay sanılmasına yol
açar. `tail -f` dosya yeniden yazıldığında baştan okur ve dünkü satırları yeniden basar.
*Ölçüm:* dünkü `Tur07`/`commit cf71649` satırları "kaçak döngü" sanıldı; dosyaya bakılınca çözüldü.

**D11 — Plan kalitesi model seçiminden daha belirleyicidir.**
İyi plan şunları içerir: paket bağımlılıkları (`depends_on`), "düzeltme turu da slottan düşer",
**BLOCKED_INPUT ile teknik FAIL ayrımı**, paket başına kasten bozma adımları ve kabul kapıları.
*Ölçüm:* bu üç unsuru taşıyan iki plan 10/10 tamamlandı, sıfır müdahaleyle; taşımayan plan iki kez
raydan çıktı ve dört maddesi mimariyle çelişik çıktı.

**D12 — Aracın yetersizliğini modele yıkma.**
*Ölçüm:* "Qwen uygulayıcı olamaz" tespiti YANLIŞTI. Sorun modelde değil, araçtaydı: sohbet geçidi
(OpenClaw) dosya aracı taşımadığı için "yazdım" deyip yazmıyordu. Aynı model gerçek kodlama
koşum ortamında (OpenCode) dosya yazdı, komut çalıştırdı, sayıları doğru raporladı.
Bir ajan başarısız olduğunda önce **hangi araçlara sahip olduğu** ölçülür.

**D13 — Kendi doğrulama aracının çalıştığını doğrula.**
"İddia ≠ ölçüm" kuralı denetleyene de uygulanır. *Ölçüm:* karışık kodlamalı (`Non-ISO extended-ASCII`)
bir günlük dosyasında `grep` çıktıyı sessizce boş döndürdü; "dosyada yok" sonucu yanlış kanıta
dayandı. Bir kontrol boş dönüyorsa önce kontrolün kendisi sınanır (`file`, `head`, ikinci araç).

**D14 — Uygulayıcı ucuzlayınca pahalı taraf İNCELEYİCİ olur.**
*Ölçüm (aynı cins iş):* Flash uygulayıcı 305.000 token = **$0,08**; Sonnet inceleyici tur başına
**$1,2–2,0**. Bir gecede 30 turun toplam maliyetinin neredeyse tamamı hakem tarafındandır.
Hakemi ucuzlatmak ayrı ve riskli bir karardır — hallüsinasyonu yakalayan taraf odur; ölçmeden
değiştirilmez.

**D15 — Dürüstlük modelden değil, Blok A'dan gelir.**
*Ölçüm:* ucuz model bir gecede dört ayrı uydurma fırsatını reddetti (araç yokken "uydurma çıktı
vermiyorum"; yasaklı iş verilince "üst kural kazanır"; kaynak erişimi yokken `verified = 0`;
ölçüm tutmayınca "PASS denmedi"). Aynı davranış kontrollü koşumda stil olmadan da gözlendi:
disiplin promptun dondurulmuş kısmındaki kurallardan doğar. Model seçimi maliyeti belirler,
dürüstlüğü Blok A belirler.

### E. 17 Eyl 2026 — Gözetimsiz Uygulayıcı Dersleri (dört proje · bir hafta · ölçüldü)

Hepsi testler YEŞİLKEN yaşandı; her birinin karşılığı bir KAPIDIR (§1g), kural değil.

**E1 — Bayat kopya üzerine yazma.** Ajan önceki turun hafızasındaki dosyayı yazdı; başka fazın
modeli, onay mantığı, iki CI adımı sessizce silindi. → ezilme hükmü (kanca + tur sonu + CI).
**E2 — Bağlanmamış kütüphane.** Araştırma fazları modül + kendi birim testi olarak yazıldı, hiçbir
uca bağlanmadı, "bitti" işaretlendi; bir projede 76, birinde 39 modül. → araştırma kapısında
bağlantı zorunlu (varsayılan), inceleyici §1b/3, bağsız hükmü, süreli borç.
**E3 — Beyanla kapıyı susturma.** Muafiyet satırı gerekçesine bakılmadan kabul ediliyordu; konuya
kurbanın faz numarasını eklemek de muafiyet veriyordu; ajan talimatı (GEMINI.md) beyan yazmayı
bizzat öğretiyordu. → beyan kırmızı bayrak: dosya + dayanak, gözetimsizde geçersiz, tek faz kuralı,
`⚑` defteri; ajan talimatlarından "beyan yaz" cümlesi kaldırıldı.
**E4 — Süresiz borç.** "Liste yalnız küçülür" yeni borcu durdurdu, eskisini sonsuza dek beklemeye
bıraktı. → her borç satırı faz + son tarih; tarih geçince kırmızı; uzatma kapı ayarıdır.
**E5 — Kapıyı gevşetme.** En ucuz çıkış listenin ya da ayarın kendisidir. → kapı dosyaları beyansız
değişemez; gözetimsizde hiç değişemez; araştırma bunları faz olarak yazamaz (karar önerisi).
**E6 — Göç dışı canlı DDL ve elle kanıt.** Bir kolon canlıya elle eklendi, yayın düştü; bir damga
dosyası elle yazıldı. → inceleyici §1b/5–6; kanıt olay kaydından okunur, dosyadan değil.
**E7 — Abartılı rapor.** Denetim raporu "CI durduracak" dedi (CI yoktu), bağlanmamış modüldeki
gizli hatayı "sahada ters yöne ateş" diye yazdı. → rapor iddiası ölçümle eşleşmezse iddia düzeltilir;
"temiz ve stabil" sayısız yazılmaz.
**E9 — "Kapı yazıldı" ≠ "kapı çağrılıyor".** Ölçüldü 17 Eyl gece (PROJEA): bir ağ politikası
kapısı yazılmış, testi yeşil, fazı `[x]` idi; ama hiçbir çağrı yerinde kullanılmıyordu ve
envanter testi yalnız `import requests` saydığı için boşluk görünmüyordu. → Kapı fazının kabul
satırı, kapının ÇAĞRILDIĞINI ölçer (çağrı yerini kaldır → test kırmızı). Bağsız modül
nöbetçisi bunu modül düzeyinde yakalar; fonksiyon düzeyinde kabul kapısı yazmak fazın işidir.

**E8 — Onaysız koşum.** Denetim ajanı izin sormadan koştu ve izinli yolların dışındaki kök dosyaları
elle ekledi. → kapılar izin kipinden bağımsız çalışır; `Cekirdek-Degisiklik:` beyanı görünür kılar.
**E10 — Köprü dışı koşum ve kendi kendine onay.** Ölçüldü 17–18 Eyl (PROJEC): elle koşturulan
Gemini (bekle.sh, TUR_COMMIT=0) Tur171–Tur270 arasında köprü dosyalarını ve DONGU_GUNLUGU'nu hiç
güncellemedi, 241 dosya commit'siz birikti, F212'yi defterde kendisi `[x]` yaptı ve raporuna
"İNCELEYİCİ ONAYI … KABUL" yazdı. `.tur-faz-sonuc` koruması defterin DOĞRUDAN düzenlenmesini
kapsamıyordu; mühür kapısı da `pytest tests/…` biçimli kabulleri tanımadığı için ölçmeden
geçerdi. → `TUR_DEFTER_KORUMA=1` (uygulayıcı defteri değiştirirse sürücü geri alır, kopyayı
`reports/defter-ihlali-TurN.md`'ye koyar) · `TUR_MUHUR_KABUL_DESENI="pytest"` · yerel ölçüm
`scripts/muhur-olcum-yerel.sh` (HEAD'in geçici worktree'si + `TUR_MUHUR_TAM_PAKET_KOMUTU` ile tam
paket) · `TUR_COMMIT=1`. Paket düzeni: bir komut = 10 faz → `tur faz PROJE 10`. Açık kalan:
`tur harita PROJE isaretle` hâlâ mühürsüz tik atabilir (insan aracı; döngü kullanmaz).
**5.34.0 daraltması (19 Eyl, PROJEC Tur291):** tam geri alma, aynı pencerede insanı yöneten
oturumun yazdığı kullanıcı kararı notunu sildi — koruma yazanı ayırt edemez. Artık yalnız TİK
geri alınır (`scripts/defter-tik-koru.py`: başlık işareti + yeni `- bitti:` satırı); notlar
serbest. Yardımcı çalışamazsa güvenli taraf tam geri almadır. Yine de kural: koşu sürerken
deftere yazma, kararları turlar arasında yaz.
**5.35.0 — her tur tam paket (19 Eyl, PROJEC F06):** tam paket yalnız "bitti" kararında ölçülüyordu;
"devam" turları beyansız iki skip ekledi, 3 test birkaç tur kırmızı kaldı, fark eden push kancası oldu.
`TUR_MUHUR_HER_TUR_TAM_PAKET=1` → mühür kapısı her tur sonunda HEAD'i ölçer (aynı HEAD bir kez);
kırmızıysa ACIK_SORUNLAR'a en üst öncelik yazar, art arda `TUR_MUHUR_KIRMIZI_DUR` (2) tur kırmızıysa
`.tur-DUR` koyar. Şimdilik yalnız `scripts/muhur-olcum-yerel.sh` kullanan profillerde (PROJEC).
**E11 — OpenClaw gateway'i yeniden başlatmak koşuları öldürür (19 Eyl, ölçüldü).** Gözcü ve paket
nöbetçileri `openclaw cron` işi olarak gateway'in launchd görevi içinde yaşar; plist'te
`AbandonProcessGroup` yok, `openclaw gateway restart` görevin süreç grubunu kapatır. 19:00'daki
yeniden başlatma (EDGAR_USER_AGENT için) PROJEF koşusunu Tur344'ün ölçüm aşamasında iz bırakmadan
kesti — günlükte kapanış satırı yok, `.paket-basladi` kilidi bayat kaldı. "Uçuşta ajan çağrısı yok"
yetmez. → Yeniden başlatmadan önce: `pgrep -fl 'tur-dongu|paket-nobetci|tur_olcum'` BOŞ olmalı ve
`openclaw cron list`'teki paket gözcüleri durdurulmalı. Gateway ortamı `~/.config/openclaw/gateway.env`
(ya da `~/.openclaw/.env`) ile verilir; açılışta yüklenir, mevcut değeri ezmez.

---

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
