## 1e. Nöbetçi — Gözetimsiz Koşuda Döngüyü Ayakta Tutar

Döngü kendi tavanına, süre sınırına ya da geçici bir aksaklığa çarpınca **temiz durur**.
İnsan başında değilse iş orada kalır. Nöbetçi durmayı görür, **sebebine bakar** ve yalnız
kurtarılabilir sebeplerde yeniden başlatır.

```bash
divan dongu nobetci PROJEF --tur 15            # 15 tur tamamlanana kadar
divan dongu nobetci PROJEC --faz 5 --taban 0      # 5 faz kapanana kadar
divan dongu nobetci PROJEA --tur 15 --deneme 10      # yeniden başlatma tavanı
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
> **`~/.gemini/config/skills/divan/modlar/dongu` bir SEMBOLİK BAĞDIR**, ayrı kopya değil —
> `~/.agents/skills/divan/modlar/dongu`'u gösterir, inode'lar aynıdır. PROJEF o yoldan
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

