# dagit (Divan modu: `divan dagit` · EN: `diwan route`)

Bir görevi iş türüne göre doğru modele devreder: ucuz metin/kodu DeepSeek-Qwen'e, zor kodu GPT Luna/Sol'a, orta-zor çok dosyalı işi Claude Sonnet/Opus'a, hızlı web taramasını Haiku'ya, ayrı kotalı işi Gemini 4'e (Neon, Carbon, Hydrogen). Çıktıyı çağıran ajan doğrular.

- Ajanlar için tek talimat: [MOD.md](MOD.md) (karar tabloları, efor, hata kodları). Hedef/model ayrıntısı: [references/targets.md](references/targets.md).
- Tüm hedefler ve modeller (fiyat, askeri içerik izni, güçlü yönler): `divan hedefler` · [references/gorev-model-tablosu.md](references/gorev-model-tablosu.md).
- Maliyet: `divan maliyet [--gun N]` (kayit.tsv'den API eşdeğeri), `divan maliyet --tahmin GİRDİ ÇIKTI`.
- Kaynak dosyalar: `references/yonlendirme-kurallari.json` (yönlendirme; CockpitLLM kopyasıyla bayt bayt aynı), `references/modeller.json` (model gerçekleri).
- Güvenlik: askeri/mevzuat içerik yalnız Claude, GPT ya da Gemini; sır içeren istem modele gitmez (bkz. MOD.md ve ../../SKILL.md).
