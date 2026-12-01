# Tur Promptu — İnceleyici/Yönlendirici Döngüsü (Evrensel, IPC & Token Optimize)

Hızlı bakış: [README.md](README.md)

Sürüm: **5.43.1**. İnceleyici kendi inceleme çıktısını yalnız
`reports/INCELEME_TurNN.md` dosyasına yazar; NN incelenen uygulayıcı turudur.
`reports/*_raporu.md` ve `reports/ACTIVE_REPORT.md` uygulayıcıya ayrılır.
Görev modunda Blok A'nın proje/değişmez yer tutucuları dondurmadan önce bir kez
doldurulur; Blok B mutasyon manifestini ayrı atomik iş olarak ister.
`divan dongu gorev` varsayılan `--izin sinirli` kullanır: CLI `dontAsk` ve sabit açık araç
listesi (Read/Edit/Write/Glob/Grep, tam kabul çağrısı ve sınırlı salt-okur git).
Görev/kabul metni listeye gömülmez; liste ve kip `--kuru`/banner çıktısındadır.
`--izin bypassPermissions` bütün komutları açan açık tercihtir; dal/commit kapsamı
komut sınırı değildir. Liste OS sandbox'ı sağlamaz; kabul/test kodu yerel yetki taşır.
Eski `baslat/faz/devral` profil varsayılanları değişmez; ayrıntı ve JSON örneği README'de.
Görevde uygulayıcı `.tur-gorev/mutasyon.json` yazar: `surum:1`, en az iki farklı
`davranis`, izinli ürün `dosya`, tek eşleşen tam `bul`, `degistir`, `beklenen:kirmizi`.
Sürücü inceleyiciden önce temiz HEAD üzerinde yeşil kabulü ve ayrı HEAD kopyalarında
kırmızı mutantları ölçer. `reports/gorev-muhur-son.json` ham kanıta yönlendirir;
HEAD ve geri-alma kanıtı uyuşuyorsa inceleyici bu ölçümü kabul eder, elle tekrarlamaz.
Nihai mühür aynı HEAD/ürün/sözleşme/kanıt hash'lerini denetler. Eksik/geçersiz manifest
veya canlı kalan mutant `devam` demektir. Uygulayıcı commit durumu beyan etmez;
commit sürücü tarafından atılır. Gerçek model/CLI eşleşmesi bu sürümde denenmedi.

> [!IMPORTANT]
> **Bu skill iki ayrı amaçla kullanılır. Hangisinde olduğunu önce belirle.**
>
> | | BİÇİM 1 — ELLE | BİÇİM 2 — OTOMATİK |
> |---|---|---|
> | Ne zaman | Kullanıcı rapor yapıştırır ya da "sıradaki promptu yaz" der | Kullanıcı `divan dongu baslat <PROJE>` çalıştırır |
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

1. **Dosyayı göster:** ajana `~/.agents/skills/divan/modlar/dongu/MOD.md` yolunu ver, "bu kılavuza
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
divan dongu liste                   # tanımlı projeler
divan dongu baslat ORNEK_PROJE 1    # tek tur dene
divan dongu baslat PROJE_B          # profildeki varsayılan tavanla
divan dongu yol PROJE               # yol haritası durumu (§1b)
divan dongu faz PROJE 4             # yol haritasından 4 faz kapat, sonra dur
divan dongu tani                    # bütün projelerin sağlık denetimi (§1c)
divan dongu dur PROJE               # koşan döngüyü temiz durdur
divan dongu nobetci PROJE --tur 15  # gözetimsiz: durursa sebebine bakıp sürdürür (§1e)
```

### Tek giriş noktası: `tur`

Kılavuz, sürücü, adaptörler, profiller, yol haritası defteri ve sağlık denetimi **tek bir
skill dizininde** yaşar; `tur` komutu onların önündeki kapıdır. Ayrı kurulan, ayrı güncellenen
bir betik yoktur — skill'i güncellemek komutu da günceller.

| Komut | Ne yapar |
|---|---|
| `divan dongu liste` | tanımlı projeler ve hazır olup olmadıkları |
| `divan dongu kur PROJE` | worktree açar, köprüyü tohumlar |
| `divan dongu baslat PROJE [tur]` | döngüyü koşturur |
| `divan dongu gorev PROJE\|--dizin DİZİN "görev" [--kabul "KOMUT"] [--kuru]` | tek cümleden geçici profil, tek fazlı görev defteri ve bağımsız HEAD kabul mührü hazırlar; ayrıntı README.md |
| `divan dongu faz PROJE 4` | yol haritasından 4 faz kapatır, sonra durur (§1b) |
| `divan dongu devral PROJE` | elle yapılan işi devralır, işaretçiyi hizalar — `baslat`/`faz` gerekirse bunu **kendi** koşturur (5.7.0) |
| `divan dongu dur PROJE` | koşan döngüyü temiz durdurur |
| `divan dongu yol PROJE` | yol haritası durumu |
| `divan dongu harita PROJE isaretle F03 --kanit "…"` | deftere elle yazar (§1b) |
| `divan dongu nobetci PROJE --tur 15` | döngüyü hedefe kadar ayakta tutar; durunca **sebebine bakar** (§1e) |
| `divan dongu paket PROJE` | **tek komut = tek paket**: sıradaki 10 fazı (`TUR_PAKET_BOYUT`) nöbetçiyle arka planda (`nohup` + `caffeinate`, **kendi oturumunda** — başlatan süreç/geçit yeniden başlasa da ölmez, 5.34.0) koşturur; bitince **ajansız** kontrol (`TUR_PAKET_KONTROL` + tani + defter + ağaç; ölçüm komutları paketin başlangıç commit'ini `$TUR_PAKET_ONCE` olarak görür → `TUR_ARALIK="${TUR_PAKET_ONCE:-HEAD~60}..HEAD"`) yazar → `~/.tur-paket/PROJE/SON/KONTROL.md`, macOS bildirimi. `--goster` · `--durum` · `--kontrol` |
| `divan dongu dogrula PROJE [--ornek N]` | kapanmış fazların kapılarını YENİDEN ölçer — sonraki faz bozmuş olabilir |
| `divan dongu sinav` | kritik yolları sahte projede koşturur — kod değiştikten sonra ÇALIŞTIR |
| `divan dongu tani [PROJE…]` | sağlık denetimi (§1c) |
| `divan dongu ikili [PROJE [UYG INC] [--uygula]]` | uygulayıcı/inceleyici kombinasyonunu gösterir, seçer, **modelin o motorda var olduğunu** denetler (5.35.0) · `--envanter` |
| `divan dongu github PROJE kur\|durum\|komut\|bekci [--arka\|--durdur]` | **GitHub kipi** (5.36.0): faz başına dal · PR · GitHub testleri · otomatik birleştirme · Issue'dan izleme/yönetim (§1h) |

### Kurulum kökü ve profil güveni

Kod yolları `TUR_BECERI_KOK` ile çözülür; verilmezse betik kendi dosyasının üst dizinini
kullanır ve kökü alt süreçlere aktarır. `TUR_SKILL`, onu destekleyen eski girişlerde uyumluluk
seçeneğidir. Yeni kartlar ve profil blokları bu kurulum kökünü kullanır; mevcut
`profiller/*.env` değerleri kendiliğinden değiştirilmez. `~/.agents/skills/divan/modlar/dongu` uyumluluk
symlink'i eski profiller ve dış kancalar için **kalır**.

Profiller `.` ile yüklenen **güvenilir yerel kabuk kodudur**. Yükleyiciler farklı sahip,
gruba veya dünyaya yazılabilir dosyada stderr'e uyarı verir; içerik biçimi ve yükleme
davranışı değişmez. Uyarı bir engel veya güvenlik yalıtımı değildir; profil izinlerini
sahibi yönetir.

### Uygulayıcı / inceleyici kombinasyonu (5.35.0)

Profil dosyasını elle düzenleme. Her adaptör modeli **başka değişkenden** okur (Claude
inceleyici `TUR_INCELEYICI_MODEL_CLAUDE`, Codex inceleyici `TUR_INCELEYICI_MODEL_CODEX`,
OpenClaw/OpenCode düz `TUR_*_MODEL`); elle yazılınca model yanlış değişkene gider ve
sessizce varsayılan koşar. `divan dongu ikili` doğru değişkene yazar, envanterde olmayan modeli
reddeder, mühür kapısını korur, profili yedekler, bloğu profilin sonuna koyar.

```bash
divan dongu ikili                                   # bütün profiller + uyum denetimi
divan dongu ikili --envanter                        # motor başına kullanılabilir modeller
divan dongu ikili PROJEA codex:gpt-5.6-luna ollama:glm-5.3:cloud --uygula          # GPT uygulayıcı · Ollama inceleyici
divan dongu ikili PROJEA openclaw:qwen-token-plan/deepseek-v4.1-flash sonnet --uygula  # DeepSeek (Alibaba) · Sonnet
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
Eski adlar (`tur`, `tur-baslat`, `tur-doktor`) KALDIRILDI; tek giriş `divan dongu …`.

> [!WARNING]
> Bir ajanın **sohbetine** `divan dongu baslat` yazmak ile o ajanın **kabuğunda** çalıştırmak farklıdır.
> Sohbete yazarsan ajan komutu çalıştırmak yerine niyeti yorumlayıp işi kendisi yapmaya
> kalkabilir — döngünün tavanları ve DUR dosyası o zaman devrede olmaz.
> Komutu kabukta çalıştırdığından emin ol.

