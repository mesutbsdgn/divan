# tur-arastir — Yol Haritasını Araştırmayla Genişletme

> **Bu belge kendi başına yeter.** `SKILL.md`'yi okumana gerek yok. Hangi ajanda
> olursan ol (Claude, ChatGPT/Codex, Antigravity/Gemini, OpenClaw, OpenCode) bu
> dosyayı okuyup işi yapabilirsin. Sistem dosya tabanlı bir köprüdür; hiçbir YZ
> sağlayıcısına bağlı değildir.

Kanonik ve fiziksel kopya: `~/.agents/skills/divan/modlar/dongu/ARASTIRMA.md`.
Claude Code, Codex/GPT, Antigravity/Gemini, OpenCode ve OpenClaw dizinleri bu tek
kaynağa sembolik bağlıdır. Bir uygulama üzerinden dosyanın içini güncellediğinde
diğerlerine ayrıca kopyalama yapılmaz. Bağları `divan dongu kayit` ile doğrula.

---

## Ne işe yarar

Her projenin bir **yol haritası** defteri vardır (`YOL_HARITASI.md`). Defter
fazlardan oluşur; her faz bir oturumluk iştir ve ölçülebilir bir kabul kapısı taşır.
Defter tükendiğinde ya da kalan fazların hepsi engellendiğinde geliştirme döngüsü
koşacak iş bulamaz.

`tur-arastir` bu boşluğu kapatır: projeyi okur, **dışarıda araştırma yapar**,
adayları eler ve yeni fazları deftere ekler. Kod YAZMAZ.

---

## BİÇİM 1 — OTOMATİK (tek komut)

Kabuk erişimi olan her yerden çalışır:

```bash
divan dongu arastir PROJEC                  # profildeki deftere +40 faza kadar
divan dongu arastir PROJEA --hedef 25
divan dongu arastir PROJED --eksen guvenlik,islemsel
divan dongu arastir PROJEF --kuru        # ajan çağırmadan ne yapacağını göster
divan dongu arastir PROJEC --sur 20260912-0839   # araştırmayı yakmadan süzgeci tekrarla
divan dongu arastir --liste                  # tanımlı projeler
```

> ⚠️ Bunu bir ajanın **sohbetine yazmak** ile **kabuğunda çalıştırmak** farklıdır.
> Sohbete yazarsan ajan komutu çalıştırmak yerine işi kendisi yapmaya kalkabilir;
> o zaman kilitler, kapılar ve bütünlük denetimleri devrede olmaz.
> Komutu kabukta çalıştır.

Dört aşama koşar:

### Kaynak niteliği (5.31.0)

Kapı yalnız "kaynak satırı var mı" diye bakıyordu; tek bir öğretici bağlantısı yeterliydi.
Artık her faz bir KATMAN taşır:

| katman | ne sayılır | hüküm |
|---|---|---|
| **K1** birincil | standart/spec (RFC · W3C · ISO · NIST), resmi belge ve API referansı, kaynak kod, sürüm notu, mevzuat, hakemli yayın (DOI) / arXiv, güvenlik danışması (CVE · OSV · CISA) | kabul |
| **K2** nitelikli ikincil | satıcı/kurum mühendislik blogu, olay raporu, konferans konuşması, kitap (ISBN + bölüm), bakımcı yanıtı, yöntemi yazılı ölçüm | kabul |
| **K3** zayıf | tarihsiz blog, öğretici çiftliği (w3schools · geeksforgeeks …), SEO listesi, tek soru-cevap, sürümsüz nasıl-yapılır, YZ üretimi özet | **tek dayanak olamaz → red** |

- Katmanı ajanın beyanı değil **alan adı** belirler: zayıf alan K1 yazsa da K3'tür.
- Bağlantı (URL · DOI · ISBN) yoksa faz reddedilir; yayın tarihi yoksa uyarı basılır.
- URL'ler Scrapling doğrulayıcıyla canlı, ölü ve yumuşak 404 olarak sınıflanır; sayfa tarihi
  de çıkarılır. 401/403/429, sunucu hataları ve CAPTCHA/challenge sayfaları doğrulanamaz sayılır.
- Hiçbir canlı bağı olmayan (bağları ölü ya da yumuşak 404) faz reddedilir; 3 yıldan eski
  sayfa tarihi ve kaynak satırında olmayan tarih uyarı olarak basılır.
- Doğrulayıcı CAPTCHA veya bot korumasını aşmaz. Scrapling yoksa, çökerse ya da 120 saniyeyi
  aşarsa mevcut curl örneklemesi devreye girer; ağ hatası araştırma koşusunu durdurmaz.
- Scrapling yorumlayıcısı `TUR_SCRAPLING_PY` ile seçilebilir; varsayılanı
  `/Users/USER/.venvs/scrapling/bin/python` yoludur.
- Kapatmak: `TUR_KAYNAK_NITELIGI=0` (yalnız bilinçli).
- Eksen promptunda **arama sırası** yazılıdır: standart → resmi belge/sürüm notu → sürüm
  doğrulama → ikincil kaynağın kaynağına inme → tarih → çelişkiyi saklama.
- Kanıt dosyasında **sürüm listesi** bulunur; projenin sürümünde olmayan API önerilemez.
- Yeni eksen **`sahadan`**: olay raporları, bakımcı issue/PR yanıtları, CVE/OSV kayıtları ve
  sürüm notlarındaki kırılan davranışlar — gerçek arıza sınıflarını kapıya çevirir.

- Sayfa, PDF ve dinamik içerik okumada tek yol `scripts/kaynak_oku.py` (`kaynak_oku.oku`)
  ve MCP aracı `kaynak_oku`'dur; okuyucu CAPTCHA/bot korumasını aşmaz.
- Uzun belgede `ara` ver (MCP: `ara="Excalibur|hit rate"`, CLI: `--ara`): yalnız isabet
  çevreleri döner. Ölçüldü: 94 KB'lık RUSI PDF'i → 2,7 KB. Aynı URL 30 dk önbellekte.
- `- alinti:` satırı kaynak sayfasından 8–40 kelimelik, çevrilmemiş birebir alıntı taşır;
  birleştirme kapısı varsa bunu ilk kaynak URL'sinin metninde doğrular.
- Alıntı yoksa varsayılan uyarı basılır; `TUR_ALINTI_ZORUNLU=1` alıntı satırını zorunlu
  kılar. `TUR_ARASTIRMA_AGSIZ=1` veya `--kaynak-ornek 0` alıntı denetimini ağsız atlar.

| aşama | kim yapar | ne üretir |
|---|---|---|
| 1 · kanıt | betik (ajansız, bedava) | `kanit.md` |
| 2 · eksenler | 7 paralel ajan, web açık | `eksen-<slug>.md` |
| 3 · süzgeç | tek ajan, web kapalı | `yeni-fazlar.md` |
| 4 · kapı | betik (ajansız) | deftere ekler + `RAPOR.md` |

Çalışma dizini depo dışındadır: `~/.tur-arastirma/<PROJE>/<damga>/`.

Uygulayıcı ajan `TUR_ARASTIRMA_RUNNER` ile değiştirilir; sözleşme aşağıda.
Değiştirilmezse ana ve varsayılan araştırma çalıştırıcısı Claude Code'dur
(`claude-arastirmaci.sh`).

---

## BİÇİM 2 — ELLE (herhangi bir ajanda, tek tur)

Otomatik döngüyü kullanamıyorsan (masaüstü uygulaması, kabuk yok, kota yok) aynı işi
elle yaparsın. Dosya düzeni değişmez, ikisi arasında istediğin an geçebilirsin.

### Rol A — ARAŞTIRMACI (bir eksen)

Sana bir eksen adı ve bir kanıt dosyası verilir.

1. `kanit.md` dosyasını **baştan sona** oku. İçinde projenin dosya listesi,
   teknoloji tabanı, değişmez kilitleri, mevcut faz envanteri, kodda duran
   işaretler ve gerçek test sayıları vardır.
2. Kanıt dosyasının 1. bölümündeki proje belgelerini de **kendin aç ve oku**.
3. **Dışarı çık**: web araması yap. En az 6 farklı kaynağa bak.
4. Adayları `eksen-<slug>.md` dosyasına yaz. Her aday tam olarak altı satır:

```
- baslik: tek cümle, emir kipi, en fazla 90 karakter
  gerekce: bu projede BUGÜN ne eksik — kanıttaki hangi olguya dayanıyor
  kaynak: <URL> ya da <Kitap adı, bölüm/ilke>
  kapi: çalıştırılabilir tek komut ve sayısal eşik
  dosyalar: yol/dosya.py (değiştirilir), tests/test_x.py (yeni)
  sure: 25dk
```

**Sert kurallar:** kaynaksız aday yasak, URL uydurma yasak, kapı ölçülebilir olmak
zorunda, mevcut faz başlıklarını tekrarlama, Değişmez Kilitler'e aykırı aday yazma,
15 kelimeyi aşan alıntı yapma, sır DEĞERİ hiçbir çıktıya yazma.

### Rol B — SÜZGEÇ / PLANCI

Bütün `eksen-*.md` dosyalarını oku, ele, tekilleştir ve yeni fazları **ayrı bir
dosyaya** yaz. **Yol haritasına DOKUNMA** — birleştirmeyi betik yapar.

Eleme sırası: kilit ihlali → çakışma → kaynaksız → ölçülemez kapı → engelli zincir.

Yazacağın dosyanın biçimi (önsöz yok, kod çiti yok):

```
## Araştırma Genişlemesi — <tarih> (F48–F..)

## [ ] F48 · tek cümlelik başlık
- amac: bu faz bittiğinde sistemde NE değişmiş olacak
- dosyalar: src/modul.py (değiştirilir), tests/test_modul.py (yeni)
- kabul: çalıştırılabilir komut → sayısal eşik
- bagimli: —
- sure: 25dk
- kaynak: <eksen> · <URL ya da kitap+ilke> · kanıttaki dayanak

ÖN KOŞUL: (yalnız dış bağımlılık varsa)

Atomik işler:
1. …
2. …

Kasten bozma: hangi satırı bozunca hangi test kırmızı olmalı, sonra geri al.

Commit: `feat(f48): …`
```

`amac`, `kabul` ve `kaynak` satırları **zorunludur**; biri eksikse kapı reddeder.

### Rol C — BİRLEŞTİRME (elle yapılmaz)

Her zaman betik yapar:

```bash
~/.agents/skills/divan/modlar/dongu/scripts/arastirma-birlestir.py \
  --harita <YOL_HARITASI.md> --yeni <yeni-fazlar.md> \
  --yedek <yedek.md> --sonraki F48
```

Çıkış: `0` eklendi · `3` reddedildi (defter değişmedi).

---

## Kapı neyi ispat eder

Defter, yedi denetim birden geçmeden **değişmez**:

1. yeni kimlikler ardışık mı; canlı defterde ya da **arşivde** zaten var mı
2. yeni bir başlık, canlı ya da arşivdeki bir fazınkiyle birebir aynı mı (tekrar iş)
3. her fazda `amac`, `kabul`, `kaynak` var mı
4. kaynak bağlarından bir örneklem gerçekten açılıyor mu (yarısı ölüyse red)
5. eklenen satırlar geri çıkarılınca özgün metin bayt bayt geri geliyor mu
6. eski her fazın bloğu harfi harfine aynı mı
7. resmî biçim denetimi temiz mi

Biri tutmazsa aday dosya diskte kalır, defter değişmez.

### Sekizinci denetim — bağlantı zorunlu (5.29.0'dan beri VARSAYILAN)

Ölçüldü 17 Eyl 2026, PROJEF: döngü 76 modülü "kütüphane" fazı olarak yazdı, hiçbiri
bir uca, işe ya da araca bağlanmadı; kabul kapıları yalnız modülün kendi birim testine
baktığı için hepsi "bitti" aldı, 59'u sonradan silindi. Profil şu ayarları açabilir:

| Ayar | Ne ister |
|---|---|
| `TUR_BAGLANTI_ZORUNLU` (varsayılan 1; yalnız `=0` kapatır) | her yeni fazda projede var olan, test olmayan en az bir `(değiştirilir)` dosya (tüketici) |
| `TUR_BAGLANTI_KAPISI=<alt dize>` | yeni kod dosyası açan faz bu komutu kabulünde ya da işlerinde koşturur (kapı kiti varsa varsayılan `tur_kapilari.py bagsiz`) |
| `TUR_ONAYSIZ_YUZEY_DESENI=<regex>` | desene uyan **yeni** dosya (yeni uç, yeni ekran) faz olamaz, karar önerisidir |
| `TUR_KANIT_EK_KOMUTU=<komut>` | kanıta §3b olarak projenin kendi nöbetçi çıktısı girer |

Projeye özgü metin iki dosyadan gelir, varsa: `profiller/<PROJE>.arastirma-not.md`
(eksen ve plancı promptlarının sonuna) ve `profiller/<PROJE>.inceleyici-not.md`
(döngüde inceleyici talimatının sonuna). Projede kapı kiti varsa ve `TUR_KANIT_EK_KOMUTU`
verilmemişse kanıta bağsız borç listesi ve `⚑` beyan defteri kendiliğinden girer.

### Dokuzuncu denetim — karar gerektiren fazlar (5.29.0)

Kapıya takılan ajanın en ucuz çıkışı kapının ayarını gevşetmek ya da başka işin kodunu
"temizlik" diye silmektir; araştırma böyle bir işi faz olarak yazarsa döngü onu gözetimsiz
uygular. Bu yüzden `(silinir)` dosya taşıyan ya da kapı dosyasına (kit, `.tur-kapilar.json`,
`.githooks/`, bağsız/ezilme nöbetçisi, kilitli test envanteri) dokunan faz bir `- karar:`
satırı ister ve o satır insan kararının dayanağını gösterir (`K7 · 2026-09-17` · commit).
"kod temizliği", "gereksiz" dayanak değildir; dayanaksız aday faz değil **Karar önerisi**dir.
Kabulü "bilinen bağsız listesine ekle" ya da "borç süresini uzat" olan aday yazılmaz.

---

## Eşzamanlılık — iki yazıcı aynı deftere giremez

Koşu başlamadan iki kapı denetlenir:

- aynı proje için başka bir `divan dongu arastir` koşuyorsa reddedilir (kilit dosyası)
- o proje için geliştirme döngüsü koşuyorsa reddedilir (sürücü süreçlerinin
  çalışma dizini okunur, sembolik bağlar çözülerek)

---

## Adaptör sözleşmesi (yeni bir ajan bağlamak)

Adaptör iki argüman alan bir kabuk betiğidir:

```
$1 = okunacak prompt dosyası
$2 = yazılacak sohbet özeti dosyası
```

Ajan, **kendi çıktı dosyasını prompt içinde adı geçen yola kendisi yazar**
(`eksen-<slug>.md` ya da `yeni-fazlar.md`). Adaptör yalnız ajanı çağırır ve
özeti `$2`'ye koyar.

Çıkış kodları: `0` tamam · `2` kota doldu · `3` hata · `5` kimlik doğrulama.

Mevcut adaptörler `~/.agents/skills/divan/modlar/dongu/runners/` altında:

| dosya | ajan |
|---|---|
| `claude-arastirmaci.sh` | Claude Code |
| `opencode-arastirmaci.sh` | OpenCode (herhangi bir sağlayıcı) |
| `openclaw-arastirmaci.sh` | OpenClaw |

Kullanımı:

```bash
TUR_ARASTIRMA_RUNNER=~/.agents/skills/divan/modlar/dongu/runners/opencode-arastirmaci.sh \
TUR_ARASTIRMA_MODEL=<saglayici/model> divan dongu arastir PROJEC --eksen guvenlik
```

Araştırmacı rolünün **web erişimi** olması gerekir; olmayan bir ajanı araştırmacı
yapma, süzgeç rolünde kullan (o rol web istemez).

---

## Sınav

```bash
divan dongu sinav --arastir     # 22 denetim, sahte proje, ağ yok, model yok, ücret yok
divan dongu sinav               # döngü + araştırma birlikte
```

---

## Mutlak yasaklar

- Yol haritasını ajan **elle düzenlemez**; ekleme yalnız kapıdan geçer.
- Parola, anahtar, kimlik **değeri** hiçbir çıktıya yazılmaz; varlığı yazılabilir.
- Commit, push ve deploy bu aracın işi değildir; insan kararıdır.
- Kaynaksız aday yazılmaz; uydurma URL yasaktır.
