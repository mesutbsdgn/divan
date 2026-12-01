# Görev–model tablosu

> `divan hedefler --md` ile ÜRETİLİR; elle düzenleme. Kaynak: `yonlendirme-kurallari.json` (yönlendirme) + `modeller.json` (model gerçekleri).
> Fiyat işaretleri: boş = üretici belgesi · ᵃ = abonelik/kota (API eşdeğeri, marjinal ücret yok) · ? = üçüncü taraf, doğrulanmadı · ~ = tahmin · — = bilinmiyor.
> Askeri/mevzuat içerik yalnız ✅ ailelerde (Claude, GPT, Gemini) işlenir; ⛔ olanlara gönderilmez (rc=67).

## Modeller

| Model | Aile | Fiyat $/1M (girdi / çıktı) | Askeri içerik | dagit hedefi | Güçlü yönler | Sınır |
|---|---|---|---|---|---|---|
| Claude Fable 5.2 | claude | 8 / 40 | ✅ | — | en zor ajan kodlama; uzun terminal/araştırma; bilgisayar kullanımı; grafik/tablo okuma | — |
| Claude Opus 5.5 | claude | 4 / 20 | ✅ | `opus` | mimari yargı; depo genelinde göç/denetim; gözetimsiz uzun iş; bilgi işi (Elo 1800) | — |
| Claude Sonnet 5.5 | claude | 2 / 10 | ✅ | `sonnet` | çok dosyalı kod; ön yüz/React; belge-slayt-tablo; Terminal-Bench %70,6 | — |
| Claude Haiku 5.5 | claude | 0.1 / 0.5 | ✅ | `haiku` | özet/sınıflandırma/SQL; hızlı web taraması; tarayıcı/bilgisayar kullanımı; alt-ajan keşfi | zor çok adımlı kod, mimari, ince hata ayıklama için YETERSİZ (Terminal-Bench %39,2); siber güvenlik işini reddeder; 100 bin jetonu aşan istemde fiyat 5 kat |
| Claude Opus 4.8 | claude | 5 / 25 | ✅ | — | yetkili siber güvenlik analizi (yeni modeller reddederse) | — |
| Claude Sonnet 5 (eski) | claude | 2 / 10 | ✅ | — | Sonnet 5.5 reddederse yedek | — |
| GPT-6.1 Terra | gpt | 1 / 5 ᵃ | ✅ | — | orta kod, Codex ara katman | — |
| GPT-6 Sol (6.0, eski) | gpt | — | ✅ | — | `sol` hedefi artık 6.1 | — |
| GPT-6.2 Astra | gpt | — | ✅ | — | bilinmiyor | — |
| GPT-6 Luna | gpt | 0.1 / 0.5 ᵃ | ✅ | `codex` | net tanımlı zor kod; modül hatası, refaktör; çok dosya okuyup özet; ikinci görüş | uzun terminal/ajan işinde zayıf (Terminal-Bench 4.0 %16,4) |
| GPT-6.1 Sol | gpt | 2 / 10 ᵃ | ✅ | `sol` | en zor kod parçası; kritik inceleme; mimari/çok dosyalı mantık | saatlik kota dar; dolunca Luna'ya düşer |
| GPT-6.2 Sol | gpt | — | ✅ | — | hata/güvenlik incelemesi (bu depoda Sol 6.2 25 bulgu verdi) | — |
| GPT-6 Astra | gpt | 10 / 50 | ✅ | — | Fable 5.2 çizelgesinde karşılaştırıldı; Luna/Sol ile ilişkisi belirsiz | — |
| Gemini 4 Neon | gemini | 3 / 15 ? | ✅ | `neon` | Antigravity varsayılanı (kullanıcı tercihi: 'en çok Neon'); dengeli kod/inceleme | ayrı Google kotası; ölçülmüş kıyas çizelgesi yok |
| Gemini 4 Carbon | gemini | 4 / 20 ? | ✅ | `carbon` | iş akışı otomasyonu (AutomationBench 53,9, çizelgede ilk); grafik okuma 72,5; bilgisayar kullanımı 81,5; FrontierCode 41,1 (medium) | xhigh yok |
| Gemini 4 Argon | gemini | 4 / 20 ? | ✅ | `argon` | bilinmiyor | bu makinede agy model listesinde YOK; dagit Neon'a düşer |
| Gemini 4 Hydrogen | gemini | 1.5 / 7.5 ? | ✅ | `hidrojen` | ailenin en ucuzu: hacimli/orta iş | ölçülmüş kıyas çizelgesi yok |
| DeepSeek V4.1 Flash | alibaba | 0.283 / 1.131 ᵃ | ⛔ | `ara`, `kod` | basit/orta kod, betik, test; mekanik düzenleme; ucuz salt okunur denetim | askeri içeriğe GİTMEZ; salt okunur iddiaya güvenme (davranış denetimi 1 Kas 2026) |
| DeepSeek V4.1 Flash 1017 | alibaba | 0.283 / 1.131 ~ | ⛔ | `kod17` | daha hızlı, daha kısa çıktı; ikinci görüş/ucuz denetim | askeri içeriğe GİTMEZ |
| Qwen3.8 Max | alibaba | 2 / 6 ? | ⛔ | `qmax` | Alibaba amiral modeli; uzun bağlam | askeri içeriğe GİTMEZ |
| Qwen3.8 Flash | alibaba | 0.15 / ? ? | ⛔ | — | düşük riskli metin, özet, çeviri, tek olgu araması | askeri içeriğe GİTMEZ; kodda ilk tercih değil |
| GLM 5.3 Flash (Ollama Cloud) | ollama | — | ⛔ | `glm` | ön yüz/görsel döngü | ikincil; Ollama kotası düşük; askeri içeriğe GİTMEZ |
| Kimi K2.7 Code (Ollama Cloud) | ollama | — | ⛔ | `kimi` | araç/MCP ağırlıklı kod | ikincil; askeri içeriğe GİTMEZ |
| Kimi K3 (Ollama Cloud) | ollama | — | ⛔ | `k3` | büyük depo/uzun bağlam | ikincil; askeri içeriğe GİTMEZ |

## İş türüne göre aday sırası

| İş türü | Önce | Sonra | Yedek | Salt okunur |
|---|---|---|---|---|
| metin-kisa-ozet-ceviri | `bl-metin-deepseek` | `bl-metin-qwen` | `bl-metin-qwen` | evet |
| metin-uzun-aramasiz | `ara` | `bl-metin-qwen` | `bl-metin-qwen` | evet |
| web-arastirma-kaynakli | `quoteproof` | `quoteproof`, `quoteproof` | `bl-web-qwen` | evet |
| web-tek-olgu | `bl-web-qwen` | `haiku` | `haiku` | evet |
| web-hizli-tarama | `haiku` | `bl-web-qwen` | `bl-web-qwen` | evet |
| arastirma-ikinci-gorus | `codex-oku` | `quoteproof` | `quoteproof` | evet |
| kod-rutin | `kod` | `kod17`, `codex` | `kod17`, `codex` | hayır |
| kod-inceleme-ucuz | `kod17-oku` | `kod-oku`, `codex-oku`, `hidrojen-oku` | `kod-oku`, `codex-oku` | evet |
| cok-dosya-ozet | `codex-oku` | `kod17-oku`, `neon-oku` | `kod17-oku` | evet |
| kod-zor | `codex` | `sonnet`, `sol`, `neon` | `sonnet`, `sol` | hayır |
| depo-inceleme-zor | `codex-oku` | `sonnet-oku`, `sol-oku`, `neon-oku` | `sonnet-oku`, `sol-oku` | evet |
| on-yuz | `sonnet` | `codex`, `glm` | `codex` | hayır |
| kod-en-zor | `sol` | `opus` | `opus` | hayır |
| kritik-inceleme | `sol-oku` | `opus-oku` | `opus-oku` | evet |
| mimari-gecis-denetim | `opus-oku` | `agent-opus`, `opus` | — | hayır |
| siber-guvenlik-analizi | `cli-opus-4-8` | `opus-oku` | `opus-oku` | evet |
| saldiri-teknigi | `cli-opus-4-8` | — | — | evet |
| zor-durum-tersine-muhendislik | `agent-fable` | — | — | hayır |
| hizli-yuksek-hacim | `bl-metin-qwen` | `agent-haiku` | `agent-haiku` | evet |
| ozel-talimat-deepseek-pro | `kod` | — | — | hayır |
| arac-mcp-kod | `kimi` | — | `codex` | hayır |
| buyuk-depo-uzun-baglam | `k3` | — | `codex` | hayır |
| gorsel-uretme | `bl-gorsel` | — | — | evet |
| gorsel-anlama | `bl-gorsel-anlama` | — | — | evet |
| video-uretme | `bl-video` | — | — | evet |
| video-duzenleme | `bl-video-duzenle` | — | — | evet |
| is-akisi-otomasyonu | `carbon` | `neon`, `codex` | `neon`, `codex` | hayır |

## Karar kuralları
- Üst katmana yalnız alttaki yetmezse çık: hacimli/ucuz iş (DeepSeek, Qwen, Haiku) çizelgeyle değişmez.
- Haiku 5.5: kısa, yüksek hacimli iş (özet, sınıflandırma, SQL, hızlı web taraması, alt-ajan keşfi). Zor çok adımlı kod, mimari ve ince hata ayıklama için değil.
- Gemini 4: kota Google hesabındandır (Claude/GPT/Alibaba'dan ayrı). Carbon iş akışı otomasyonunda, Neon genel varsayılan, Hydrogen ucuz hacim; Argon bu makinede yok.
- Devredilen çıktı iddiadır: `git diff` ve testle doğrula.
