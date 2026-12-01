## 1f. Model Kombinasyonu — Hangi Rol Hangi Modelde

İki rol ayrı seçilir. Uygulayıcı kod yazar; **inceleyicinin işi yargıdır** — raporu
doğrular, durumu sıkıştırır ve sonraki promptu yazar. Ucuzlatılacak yer uygulayıcıdır;
inceleyicide tasarruf, döngünün gözünü kör eder.

Profilde iki satır çifti bunu belirler:

```bash
TUR_UYGULAYICI_RUNNER="$HOME/.agents/skills/divan/modlar/dongu/runners/opencode.sh"
TUR_UYGULAYICI_MODEL="ollama/glm-5.3-flash:cloud"
TUR_INCELEYICI_RUNNER="$HOME/.agents/skills/divan/modlar/dongu/runners/claude-inceleyici.sh"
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
| `opencode` + `bailian-cli/qwen3.8-flash` | — | ✅ erişim açıldı (12 Kas 2026 yeniden sınandı) | eski `AccessDenied.Unpurchased` hatası artık yok |
| `opencode` + `bailian-cli/qwen3.8-max` (ya da `qwen-token-plan/qwen3.8-max`) | `opencode` + aynı model | ✅ çalışıyor (12 Kas 2026) | Token Plan; OpenClaw'da da tanımlı |
| `opencode` + `qwen-token-plan/qwen4-max-preview` | `opencode` + aynı model | ✅ çalışıyor (12 Kas 2026) | **önizleme**: 25 Kas 2026 24:00 (UTC+8) sonra emekli → profilde qwen3.8-max'e dön. Metin+görsel+araç, 1M bağlam |

> [!NOTE]
> 12 Kas 2026: aşağıdaki uyarı eskidi; Qwen 3.8 Max ve Qwen4 Max Preview OpenCode ile koşuldu (HTTP 200).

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

