# Otomatik Döngü (Unattended Loop) — `tur-promptu` Katman 3

> Bu dosya YALNIZCA gözetimsiz otomatik döngü kurulurken/koşarken okunur.
> Elle çalışma (kullanıcı raporu yapıştırır → prompt üretilir) bu dosyayı HİÇ açmaz.
> Ana kılavuz: `SKILL.md`. Şablon: `resources/prompt_template.md`.

---

# ÖZELLİK 2 — Gözetimsiz Otomatik Döngü (Unattended Loop)

Özellik 1 elle işletilir: raporu sen iletirsin, inceleyici promptu üretir, sen uygulayıcıya verirsin.
Özellik 2 aynı köprüyü **kendisi çevirir** — sen ekran başında beklemezsin.

Köprü, dosya formatı, adlandırma ve token tavanı **birebir aynıdır**. Değişen tek şey turu kimin
tetiklediği. Bu yüzden Özellik 2 istediğin an bırakılıp Özellik 1'e dönülebilir; iki mod aynı
`prompts/` ve `reports/` dizinlerini paylaşır.

## O.1 Roller ve adaptörler

Döngü **hiçbir YZ aracını tanımaz**. İki adaptör çağırır; adaptörler `runners/` altındadır ve
değiştirilebilir (Bölüm 1C, satıcıdan bağımsızlık):

```
$TUR_UYGULAYICI_RUNNER  <girdi_promptu>   <yazılacak_rapor>
$TUR_INCELEYICI_RUNNER  <girdi_talimatı>  <yazılacak_özet>
```

Çıkış kodu sözleşmesi: `0` tamam · `2` kota doldu · `4` DUR · `5` bekleme aşıldı · `6` zaman aşımı ·
diğer hata. Yeni bir araç eklemek ~15 satırlık bir dosyadır; sürücüye dokunulmaz.

### Hazır adaptörler

| Dosya | Rol | Ne yapar |
| :--- | :--- | :--- |
| `claude.sh` | uygulayıcı | `claude -p` yerelde kodlar |
| `claude-ssh.sh` | uygulayıcı | `claude -p` yerelde koşar, işi `ssh` ile uzak sunucuda yapar; deploy yasağı sistem promptuna bindirilir |
| `claude-inceleyici.sh` | inceleyici | `claude -p` doğrular ve sonraki promptu yazar; yalnız köprü dosyalarına yazma yetkisi |
| `openclaw.sh` | inceleyici | `openclaw agent` üzerinden başka sağlayıcı (Alibaba/DashScope vb.) |
| `bekle.sh` | uygulayıcı | CLI'si olmayan araçlar ve insan için: promptu bırakır, rapor dosyasını bekler |

### İki model kuralı

> [!IMPORTANT]
> Uygulayıcı ile inceleyici **aynı model olmamalıdır**. Kendi raporunu doğrulayan model,
> kasten bozma denetimini anlamsız kılar. Farklı model yeterlidir; farklı sağlayıcı şart değil.

Ölçülmüş iki kurulum:

- **Tek araç (önerilen):** uygulayıcı Opus, inceleyici Sonnet. Tek hata yüzeyi, tek sayaç,
  tek bütçe. Kurulum karmaşıklığı en düşük.
- **Çift sağlayıcı:** uygulayıcı Claude, inceleyici OpenClaw üzerinden başka model. Kotayı
  ikiye böler ama gateway, secret-ref ve zaman aşımı gibi ek kırılma noktaları getirir.

## O.2 Çalıştırma — proje profilleri

Döngü **hiçbir projeye çakılı değildir**. Her proje `profiller/<PROJE>.env` altında kendi
profilini taşır; başlatıcı profili yükler.

```bash
divan dongu baslat --liste              # tanımlı projeler ve worktree durumları
divan dongu baslat ORNEK_PROJE 2        # adıyla, 2 tur
tur-baslat 2                    # bulunduğun dizinden projeyi tespit eder
divan dongu baslat --kontrol ORNEK_PROJE # profili doğrula, döngüyü BAŞLATMA
```

Yeni proje eklemek:

```bash
cd ~/.agents/skills/divan/modlar/dongu/profiller
cp ORNEK.env.sablon YENI_PROJE.env && $EDITOR YENI_PROJE.env
```

Profilde zorunlu alanlar: `TUR_PROJE` (rapor/prompt adlandırmasında geçen ad), `TUR_KOK`
(döngünün koşacağı worktree) ve `TUR_IZINLI_YOLLAR` (`git add -A` yasağının karşılığı —
varsayılanı yoktur, bilerek). Worktree yoksa başlatıcı reddeder ve oluşturma komutunu yazar.

Her tur sırayla: uygulayıcı `prompts/ACTIVE_TURN.md`'yi okur → raporu
`reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md`'ye yazar → betik commit atar → inceleyici raporu
doğrular, `CURRENT_STATE.md`'yi günceller ve sıradaki promptu yazar.

## O.3 Durdurma kapıları

Döngü şu koşullardan **herhangi biri** oluşunca temiz durur:

1. `TUR_MAX` tur tavanı doldu (varsayılan 12)
2. `TUR_SURE_DK` süre bütçesi doldu (varsayılan 240 dk)
3. `TUR_TOKEN_TAVANI` doldu (varsayılan 500.000 · 0 = sınırsız)
4. `TUR_MALIYET_TAVANI` doldu (varsayılan kapalı · örn. `5.00`)
5. Kök dizine `.tur-DUR` dosyası bırakıldı — `touch $TUR_KOK/.tur-DUR`
6. Uygulayıcı kotası doldu (adaptör çıkış kodu 2)
7. İnceleyici `DONGU_BITTI` dedi — yapılacak iş kalmadı
8. `ACTIVE_TURN.md` değişmedi — kısır döngü koruması
9. **Bayat pointer** — `ACTIVE_TURN.md` beklenen turdan geride (aşağıya bakınız)
10. İki taraftan biri hata verdi — köprü yarım kalmasın diye durur

### Bayat pointer kapısı

Döngü her turdan **önce** `prompts/ACTIVE_TURN.md`'nin hangi adlandırılmış promptun kopyası
olduğunu bulur. Bu numara koşulacak turdan küçükse durur ve düzeltmeyi yazar.

Niçin gerekli: Özellik 1'i elle işletirken prompt doğrudan kendi dosya adından okunabilir ve
pointer güncellenmeden kalır. 5 Eyl 2026'da tam bu oldu — `ACTIVE_TURN.md` Tur51'de kalmışken
son rapor Tur53'tü; kapı olmasaydı döngü Tur51'in bitmiş işini tekrar koşup **Tur54 raporu**
diye kaydedecekti.

### Kullanım ölçümü — `/usage` değil, JSON

`/usage` etkileşimli bir paneldir; `claude -p` headless kipinde çalışmaz. Gerek de yoktur:
uygulayıcı adaptörü JSON zarfından gerçek sayıları okur (`usage`, `modelUsage`, `total_cost_usd`)
ve **her turun sonuna otomatik bir kullanım tablosu ekler**:

```
## Tur kullanımı (otomatik)
| Model | Girdi (önbellek dahil) | Çıktı | İç tur | Maliyet |
| claude-sonnet-5 | 50.892 | 11 | 1 | $0.0844 |
```

Sürücü bu sayıları turlar boyunca biriktirir ve tavanda durur. Ölçüm: boş bir prompt bile
~50k girdi token'ı harcar (sistem promptu + araç tanımları); gerçek bir tur promptuyla
60–80k beklenir. Yani **500k tavanı kabaca 6–8 tur** demektir.

### Bağlam neden şişmez

Her tur **yeni bir oturumdur**. Adaptör `--continue` / `--resume` kullanmaz, dolayısıyla
geçmiş taşınmaz; "sohbeti temizle" gibi bir adıma gerek yoktur. Taze Oturum kuralı
kurulum gereği sağlanır, ayrıca uygulanması gerekmez.

### Köprü modu (`TUR_MOD="kopru"`)

Kod başka bir makinede duruyorsa (örn. PROJEF sunucuda `/opt/projef`), yerelde
yalnız köprü çevrilir: commit adımı atlanır, dal kısıtı uygulanmaz, uygulayıcı olarak
`bekle.sh` kullanılır. İnceleme ve prompt üretimi otomatik ve ücretsiz kalır;
kodu yazan taraf uzakta olduğu için yerelde hiçbir dosya değişmez.

## O.4 Açık sorun defteri — döngünün asıl değeri

Zincirlemenin tek başına değeri yoktur; değer **çözülmemiş sorunun sonraki tura taşınmasındadır.**
Uygulayıcı bir turu "bitirdim" diye kapatsa bile içinde kırmızı test, atlanan kapı,
"şimdilik" ile geçiştirilmiş bir borç bırakabilir.

İnceleyici her turda `ACIK_SORUNLAR.md` defterini günceller:

- Bu turda **çözülenleri siler** (çözüldüğünü doğrulayarak)
- Yeni çıkanları ekler: `- [Tur{NO}] <sorun> — <niçin takıldı>`
- Üç turdur duran maddenin başına `⚠ SÜREGELEN:` koyar

Ürettiği promptun iş sırası **zorunludur**: önce açık sorunlar (`⚠ SÜREGELEN` en başta),
sonra yeni adım. Süregelen borç varsa yeni adım küçültülür — borç büyürken kapsam büyümez.

Talimat metni `resources/inceleyici_talimat.md` şablonundadır; sürücü değişkenleri
(`{KOK}`, `{RAPOR}`, `{SONRAKI}` …) doldurup adaptöre verir. Şablonu düzenleyerek
inceleyicinin davranışını sürücüye dokunmadan değiştirebilirsin.

### Ölçülmüş davranış (5 Eyl 2026, gerçek Tur53 raporu)

`qwen3.8-flash` ile bir inceleme turu **586 saniye** sürdü ve 9 araç çağrısı yaptı
(`read`, `exec` · 0 hata). Sonuç: commit/HEAD/CI/alembic durumunu bağımsız doğruladı,
doğrulayamadığı iki iddiayı tespit edip sonraki tura **ham log zorunluluğu** olarak yazdı,
4 açık sorun taşıdı (biri `⚠ SÜREGELEN`), 5.770 baytlık Tur54 promptunu üretti.

Ücretsiz modeller yavaştır: `TUR_INCELEYICI_TIMEOUT` varsayılanı **900 sn**'dir.
Adaptör zaman aşımını ayrı hata koduyla (6) bildirir, döngü sessizce yanlış devam etmez.

## O.4b Maliyet — adım sayısının karesi

Ajan döngüsünde model durumsuzdur: her araç çağrısında o ana kadarki bağlam yeniden gönderilir.
Maliyet adım sayısıyla **karesel** büyür.

Ölçülmüş iki tur, aynı köprü:

| | PROJE_A Tur15 | PROJE_B Tur54 |
| :--- | ---: | ---: |
| Model | Sonnet | Opus |
| İç tur | 15 | 74 |
| Önbellekten okuma | ~0,6M | 8,0M |
| Maliyet | $0,44 | $7,22 |

Adım sayısı 5 kat arttı, okuma 13 kat arttı. Fiyat farkının bir kısmı Opus, ama asıl çarpan
**bağlam birikimi**. Karşı önlemler `resources/inceleyici_talimat.md` içindeki "Bağlam Ekonomisi"
bloğuyla üretilen her prompta girer: çıktı filtreleme, SSH birleştirme, hedefli dosya okuma,
25 adımı aşacak işi ikiye bölme.

> [!TIP]
> Önbellekleme olmasaydı Tur54 ~$70 tutardı. Taze girdi yalnız 128 token; geri kalan her şey
> önbellekten okundu. Yani mimari zaten çalışıyor — kaldıraç adım sayısını ve çıktı boyunu
> küçültmekte.

## O.5 Mutlak güvenlik kuralları

Betik koşmadan önce reddeder:

- **`main` / `master` üzerinde çalışmaz.** Ayrı dal zorunlu.
- **git deposu olmayan dizinde çalışmaz.**
- **`prompts/ACTIVE_TURN.md` yoksa çalışmaz** — ilk tur Özellik 1 ile elle kurulur.
- **`git add -A` kullanmaz.** Yalnız `TUR_IZINLI_YOLLAR`daki yollar evrelenir; bu değişken
  zorunludur, varsayılanı yoktur. Profildeki "Mutlak Yasaklar" alanının uygulanmış hâlidir.
- **Her tur commit'lenir.** Yedeği olmayan makinede geri alınabilirliğin tek garantisi budur.

> [!WARNING]
> Gözetimsiz döngüyü **izole bir git worktree'de** koştur, ana çalışma ağacında değil.
> Uygulayıcı `acceptEdits` ile dosya yazar; yanlış giden bir tur ancak commit geçmişinden döner.

## O.6 Süreci yönetmek

Döngü çalışırken sen sadece iki dosyaya bakarsın:

- `reports/DONGU_GUNLUGU.md` — her turun zaman damgası ve inceleyici özeti
- `git log --oneline <dal>` — turların commit izi

Araya girmek istersen: `.tur-DUR` bırak, döngü o turu bitirip durur. Yönü değiştirmek istersen
`prompts/ACTIVE_TURN.md`'yi kendin yaz — bir sonraki tur onu okur. Skill veya prompt görevi vermek
istediğinde de aynı dosya: içine talimatı yazarsın, uygulayıcı onu yürütür.

## O.7 Biçim 1'e göre ne değişmez

Bağlam bütçesi (3.500 token / 15 KB), taze oturum kuralı, semantik adlandırma, State/Log ayrımı,
kasten bozma denetimi ve profil zorunluluğu **aynen geçerlidir**. Özellik 2 bunları gevşetmez;
yalnızca tetikleyiciyi otomatikleştirir.
