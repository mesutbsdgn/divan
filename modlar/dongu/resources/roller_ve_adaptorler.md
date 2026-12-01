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
TUR_UYGULAYICI_RUNNER="$HOME/.agents/skills/divan/modlar/dongu/runners/bekle.sh"
TUR_INCELEYICI_RUNNER="$HOME/.agents/skills/divan/modlar/dongu/runners/bekle-inceleyici.sh"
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

