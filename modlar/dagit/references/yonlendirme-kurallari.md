# Yönlendirme kuralları (makine okunur) — şema 1.0

`yonlendirme-kurallari.json`, CockpitLLM'in "Tüm Ajanlarla Operasyon" planlayıcısının sözleşmesidir: iş türü → sıralı aday hedefler. İçerik yalnız [SKILL.md](../SKILL.md), [targets.md](targets.md), [operations.md](operations.md) ve `~/.claude/CLAUDE.md` "Görev dağıtımı" merdiveninden türetilmiştir. Kaynaklar arasındaki çelişkiler `celiskiler` alanında açıkça yazılıdır. Bir kaynak değişirse önce o kaynağı, sonra bu dosyayı güncelle.

Denetim (yalnız standart kütüphane; ağ yok):

```bash
python3 -I ~/.agents/skills/divan/modlar/dagit/references/yonlendirme_denetle.py          # 0 geçerli · 1 ihlal · 2 okunamadı
python3 -I ~/.agents/skills/divan/modlar/dagit/references/yonlendirme_denetle.py --json   # {"gecerli", "hatalar", "uyarilar"}
```

Denetleyici, hedef adlarını `dagit.sh` içindeki gerçek `case "$HEDEF" in` etiketleriyle karşılaştırır. `dagit.sh`'a yeni bir hedef eklenip burada tanımlanmazsa uyarı verir.

## Kök alanlar

| Alan | Tür | Anlam |
|---|---|---|
| `sema_surumu` | `"ANA.ALT"` | Ana sürüm 1 olmalı. Alan eklemek alt sürümü, alan anlamını değiştirmek ana sürümü artırır. Uygulama tanımadığı ana sürümü reddeder. |
| `guncelleme` | `YYYY-AA-GG` | Son elle gözden geçirme tarihi. |
| `kaynaklar` | dize[] | Kuralların türetildiği belgeler. |
| `genel_kurallar` | dize[] | Her atamada geçerli kurallar: kullanıcı model seçimi, merdiven, doğrulama ve Ollama sınırı. Planlayıcı bunları kullanıcıya gösterir, kendisi uygular. |
| `devredilmez` | dize[] | Hiçbir modele verilmeyen, merkez ajanda (Claude) kalan işler. Bunlar iş türü kimliği olamaz. |
| `hedefler` | nesne | Hedef kimliği → hedef tanımı. |
| `is_turleri` | dizi | İş türü tanımları. |
| `celiskiler` | dizi | Kaynaklar arası çelişki ve bu dosyada verilen karar. |

## Hedef (`hedefler.<kimlik>`)

| Alan | Zorunlu | Anlam |
|---|---|---|
| `tur` | evet | `dagit` (divan dagit hedefi) ya da `harici` (ayrı skill, `bl`, Claude `Agent`, doğrudan `claude -p`). |
| `dagit_hedefi` | dagit için | `dagit.sh`'a verilen gerçek hedef adı. Harici hedefte `null`. |
| `model` | evet | Varsayılan model kimliği. |
| `yol` | evet | `api`: uygulama doğrudan HTTP ile çağırabilir · `cli`: yerel komut (`dagit.sh`, `claude -p`, `codex exec`, `bl`) · `agent`: Claude `Agent` aracı. |
| `komut` | evet | Çağrı biçimi. `PROJE` yer tutucusu mutlak proje köküdür. |
| `salt_okunur` | evet | `true` ise hedef proje dosyasına yazmaz. |
| `yazma_kapsami` | evet | Yazma sınırı (`-d proje kökü`, `yok`, ...). |
| `faturalama` | evet | Kota kaynağı: `alibaba-token-plan`, `alibaba-api`, `chatgpt-codex`, `claude`, `ollama`. |
| `kota_maliyet` | evet | Fiyat/kota notu (kaynak belgelerden). |
| `yasakli_is_turleri` | evet | Bu hedefe hiçbir koşulda verilmeyen iş türü kimlikleri. Örnek: `haiku` → `saldiri-teknigi`. |
| `dagit_yedek_zinciri` | dagit için | `dagit.sh`'ın altyapı hatasında (rc 2/5/6) kendiliğinden denediği `arka|model` sırası. Boş olamaz. |
| `son_care` | hayır | `true`: Ollama hedefi; ilk aday olamaz (iş türü `otomatik_secilmez` değilse). |
| `genel_yonlendirmede_kullanma` | hayır | `true`: aday ya da yedek olarak kullanılamaz (`oto-kod`). |
| `uyari` | hayır | Kullanıcıya gösterilecek kısa sınır notu. |

## İş türü (`is_turleri[]`)

| Alan | Zorunlu | Anlam |
|---|---|---|
| `kimlik` | evet | Küçük harf, rakam, tire. Benzersiz. |
| `aciklama` | evet | Planlayıcının sınıflandırmada eşleştirdiği tanım. |
| `salt_okunur` | evet | `true` ise tüm aday ve yedekler salt okunur hedef olmalı. |
| `kaynak` | evet | Kuralın dayandığı belge ve bölüm. |
| `adaylar` | evet | Sıralı aday listesi. İlki ilk seçimdir. Her aday için `hedef` ve `kosul` zorunlu, `ek_bayraklar` (dize[]) ve `ortam` (dize değerli nesne) isteğe bağlı. |
| `yedek_zinciri` | evet | Planlayıcının yeniden atamada (kalite, iş niteliği) kullandığı hedef kimlikleri. İlk aday bu listede olamaz. Boşsa `yedek_yok_nedeni` zorunlu. |
| `yedek_yok_nedeni` | koşullu | Yedeğin neden olmadığı (ör. medya işi kod hedefine düşmez). |
| `dogrulama` | evet | `git_diff`, `test`, `kaynak_denetimi` (bool) ve `aciklama`. Yazan bir dagit hedefi içeren yazma işinde `git_diff` ve `test` `true` olmak zorundadır. |
| `otomatik_secilmez` | hayır | `true`: yalnız kullanıcı açıkça istediğinde atanır (DeepSeek v4 Pro, Ollama işleri). |

İki yedek katmanı birbirinden ayrıdır. `dagit_yedek_zinciri` betik içinde altyapı hatasında kendiliğinden çalışır. `yedek_zinciri` ise planlayıcının kararıdır. Kullanıcı belirli bir model seçtiyse ikisi de kapanır: `DAGIT_YEDEK=0` verilir ve hata kullanıcıya bildirilir.

## Denetleyicinin yakaladıkları

Şunlar hata sayılır: şema sürümü eksik ya da desteklenmiyor; zorunlu alan eksik ya da türü yanlış; geçersiz `yol`/`tur`; `dagit.sh`'ta olmayan `dagit_hedefi`; tanımsız hedefe aday ya da yedek; eksik ya da gerekçesiz boş yedek; boş `dagit_yedek_zinciri`; yasaklı iş türüne atama; salt okunur işe yazan hedef; yazan kod işinde `git_diff`+`test` eksik; `oto-kod` ataması; Ollama hedefinin ilk aday olması; ilk adayın kendi yedeği olması; yinelenen kimlik; `devredilmez` ile çakışan iş türü.

## Örnekler

Planlayıcı "şu modüldeki hatayı düzelt, testleri geçir" görevini `kod-zor` olarak sınıflandırır. İlk aday `codex` (`-e yuksek`) olur ve komut `divan dagit codex -d /mutlak/proje -e yuksek "…"` biçimini alır. Luna takılırsa `yedek_zinciri` sırasıyla `sonnet`, ardından `sol` önerilir. Kabul için `git diff` ve test zorunludur.

Haiku'ya sızma testi atanırsa denetleyici şu hatayı verir:

```text
HATA   is_turleri.saldiri-teknigi.adaylar: 'haiku' bu iş türü için yasaklı
```

Yedeği olmayan bir iş türü yazmak için gerekçe gerekir:

```json
{"kimlik": "gorsel-uretme", "yedek_zinciri": [], "yedek_yok_nedeni": "Medya işi kod hedefine düşmez.", "...": "..."}
```
