# yonlendir (eski ad: dagit)

**Ne işe yarar:** Bir görevi iş türüne göre doğru modele/yola yönlendirir: ucuz metin ve araştırma işini DeepSeek/Qwen'e, kodu kolaydan zora DeepSeek → Codex (GPT-6 Luna) → Claude Sonnet/Opus API'ye, hızlı web taramasını Claude Haiku API'ye verir. API çağrısında `anthropic-api-key` Keychain kaydını tek çağrılık ortam değişkeniyle aktar; ayrıntı ve komut `MOD.md` içindedir. Çıktıyı yine çağıran ajan doğrular.

**Hangi dosyayı oku:** Ajanlar için tek talimat kaynağı `MOD.md` (karar tabloları, efor, hata kodları). Model/kota ayrıntısı `references/targets.md`, çalıştırma `references/operations.md`, ölçüm kanıtları `references/evidence.md`.

## Komut
```bash
~/.agents/skills/divan/modlar/dagit/dagit.sh HEDEF [-d DİZİN] [-e dusuk|orta|yuksek|xhigh|max] [-t SANİYE] [-o ÇIKTI] (PROMPT_DOSYASI | "metin")
```
Hedefler: `ara` · `kod` · `codex` / `codex-oku` (Luna) · `sol` / `sol-oku` · `sonnet` / `sonnet-oku` · `haiku` · `opus` / `opus-oku` · `oto-kod` · `glm|kimi|k3` (ikincil). `-oku` ile biten hedefler **salt okunurdur**. Yardımcılar: `divan dagit saglik`, `durum`, `rapor`, `harita`, `sir-tara`.

Claude API çağrıları için `MOD.md` içindeki Keychain komut önekini kullan; bu, aynı çağrıda API anahtarını geçirir ve sessiz model yedeğini kapatır. `divan dagit rapor`, Keychain anahtarıyla yapılan Claude çağrılarının tahmini dolar kullanımını ve 98,00 $ başlangıç değerinden hesaplanan yerel kalan tutarı gösterir. Bu, Anthropic Console bakiyesi değildir ve dagit dışı API çağrılarını kapsamaz.

## Önemli sınırlar
- `ara` aramasızdır (OpenClaw web araması bu kurulumda çalışmıyor). Web araması için `bl text chat … --tool '{"type":"web_search"}'` ya da `quoteproof`.
- Sol saatlik kota ile sınırlı (varsayılan 4/saat), dolunca Luna'ya düşer.
- Çıktı iddiadır: `git diff` ve testle doğrula; "dagit doğrulama ⚠" satırları kabul edilmez.

## Doğrulama
```bash
bash ~/.agents/skills/divan/modlar/dagit/sir_test.sh      # sır/PII tarayıcı testi
~/.agents/skills/divan/modlar/dagit/divan dagit saglik       # arka uçları yoklar (token harcamaz)
```

## Hangi ajanda kayıtlı
Claude · Codex (GPT) · OpenCode · OpenClaw · Antigravity (`~/.gemini/antigravity/skills`, `~/.gemini/config/skills`) — hepsi `~/.agents/skills/divan/modlar/dagit`'e symlink. Eski yol `~/.agents/skills/divan/modlar/dagit` uyumluluk linki olarak duruyor.

_Son gözden geçirme: 27 Eki 2026. Yeniden adlandırma: dagit → yonlendir (17 Eki 2026); komut adı `dagit.sh` korundu._
