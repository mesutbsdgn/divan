# Tarihli ölçüm ve kaynak notları

Bu dosya geçmiş deneyleri ve üretici bildirimlerini saklar. Rakamları canlı kota, hız veya model erişimi kanıtı olarak kullanma; karar için [SKILL.md](../SKILL.md) tablosu ve mevcut komut çıktısı önceliklidir.

## Model karşılaştırması (9 Eki 2026 notu)

Skorlar farklı üreticilerin bildirimlerinden derlenmiştir; ortak bağımsız ölçüm değildir. DeepSeek v4.1 Flash için aynı ölçekte veri bulunmamıştı. Fiyat ve kota değerleri değişebilir.

| Hedef | Model | Terminal-Bench 4.0 | FrontierCode | CursorBench | SWE-bench Pro | Not |
|---|---|---|---|---|---|---|
| `kod` | DeepSeek v4.1 Flash | — | — | — | — | Alibaba planı |
| `codex` | GPT-6 Luna | %16,4 | %42,4 | — | — | ChatGPT aboneliği |
| `sonnet` | Sonnet 5.5 | %70,6 | %46,2 Max / %52,1 Xhigh | %55,5 | %81,3 | O tarihte bildirilen $2/$10, 1M gir/çık |
| `sol` | GPT-6.1 Sol | — | %49,3 | — | — | ChatGPT saatlik tavan |
| `opus` | Opus 5.5 | %66,4 Xhigh | %54,4 | %57,8 | %89,9 | O tarihte bildirilen $4/$20, 1M gir/çık |

Bu tablo tek başına model sırası kurmaz. Kullanıcının 9 Eki kod merdiveni kararı: mekanik kodda DeepSeek, zor kapsamlı kodda Luna, ön yüz/çok dosyalı düzenlemede Sonnet, en zor parçada Sol, uzun belirsiz mimari yargıda Opus. Sonnet ile Opus'un sonuçları test türüne göre yer değiştirir. Qwen 3.8 Flash'ın kod kalitesine ilişkin “Sonnet 4 düzeyi” notu kullanıcının değerlendirmesidir, bağımsız ölçüm değildir.

Ollama modelleri için 30 Eyl notlarında GLM 5.3 Flash ön yüz/oyun/görsel döngü, Kimi K2.7 Code araç/MCP kodu, Kimi K3 büyük depo/uzun bağlam alanlarına yerleştirildi. Üretici skorları ve 1M/256K bağlam bildirimleri Ollama Cloud'daki fiili sınırı veya Türkçe başarımı doğrulamaz. Kaynak izleri: `ollama.com/library/glm-5.3-flash`, `ollama.com/library/kimi-k2.7-code`, `ollama.com/library/kimi-k3`, `github.com/MoonshotAI/Kimi-K3`, `docs.z.ai`.

## Yerel çalışma gözlemleri

- **25 Eyl, OpenCode bekçisi:** OpenCode kimi koşulda `init` adımında ilk olayı üretmeden takıldı. Aynı dakikalarda başka oturumlar da asılı kaldı; kök neden kanıtlanmadı. Betik ilk olay ve sessizlik sınırlarıyla süreci durdurur. Bu, belirtiye dayalı korumadır.
- **25 Eyl, kod doğrulaması:** Codex bir sabit değerini 0,15 diye raporladı; kodda değer 0,08 idi. `dagit_yardim.py dogrula` artık dosya:satır ve `SABİT_ADI = değer` iddialarını tarar; yine de çağıran ajan kabul ölçütünü doğrular.
- **8 Eki, aramasız `ara` sınırı:** Yaklaşık 80 KB girdide bir koşu 258 saniye takıldı; yedek hesap çıktı sınırında kesilip rc=0 verdi. `Reply truncated…` işaretinde betik kesik uyarısı ekler ve önbelleğe yazmaz. Uzun işi parçalara ayır.
- **8 Eki, askeri İHA araştırma karşılaştırması:** Luna canlı aramayla 134 saniyede 30 URL (14 resmî) ve 8/8 başlık üretti; bir büyük gelişmeyi atladı. Çok çalışanlı DeepSeek hattı 98 URL ve daha fazla sayı buldu; iki çalışan çöktü, sentez tek çağrıda kesildi. Birbirini tamamlayan notlar olarak kullan; kaynakları yeniden aç.
- **9 Eki, Haiku tek deneme:** NIST/IETF post kuantum TLS brief'i 129 saniye, 17 araç çağrısı, yaklaşık 112 bin jeton sürdü; nottaki 9 alıntıdan 9'u kaynakta bulundu. Tek örnek güvenilirlik kanıtı değildir.
- **9 Eki, Claude CLI durumu:** Bu makinede `claude -p` OAuth oturumu süresi dolmuş çıktı; tam `claude-haiku-5-5` kimliği Claude Code 2.1.291'de tanınmadı. `dagit.sh` kimlik başarısızlığında `haiku` takma adını dener ve gerçek modeli stderr'e yazar. Bu durum tekrar doğrulanmadan güncel kabul edilmez.
- **25 Eyl, görsel kalite:** Codex iki denemede kullanılabilir teknik çizim üretmedi; koordinatlı SVG elle tamamlandı. Görsel kalite isteyen işte taslağı görsel olarak denetle.

## Efor kaynakları ve yorum sınırı

GPT-6 Sol'un [resmi model sayfası](https://developers.openai.com/api/docs/models/gpt-6-sol) daha yeni GPT-6.1 Sol'a işaret eder. [GPT-6.1 Sol model sayfası](https://developers.openai.com/api/docs/models/gpt-6.1-sol) `low`, `medium`, `high`, `xhigh`, `max` eforlarını desteklediğini ve karmaşık kod işlerine yönelik olduğunu belirtir. High/Xhigh/Max görev eşleştirmesi, teknik destek ile [GPT-6 Sol kullanıcı deneyimleri](https://www.reddit.com/r/codex/comments/1wpasz8/anybody_not_having_a_bad_time_with_gpt_6_sol/) ve [GPT-6.1 Sol tartışması](https://www.reddit.com/r/codex/comments/1wwnx0l/what_effort_do_you_use_sol_61_on_and_is_max_worth/) birlikte değerlendirilerek önerildi. Reddit yorumları anekdottur; Max'in her işte daha iyi olduğunu göstermez.
