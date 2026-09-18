Sen bu oturumda SÜZGEÇ ve PLANCISIN. Kod YAZMAZSIN, commit ATMAZSIN.
**Yol haritasına DOKUNMAZSIN** — onu betik birleştirir. Tek çıktın şu dosyadır:
%%CIKTI%%

## Girdin

- Kanıt dosyası: `%%KANIT%%` (projenin ölçülmüş bugünkü hali)
- Eksen aday listeleri: `%%EKSEN_DIZIN%%/eksen-*.md` (hepsini oku)
- Hedef defter: `%%HARITA%%` (yalnız OKU — envanteri ve kilitleri görmek için)

## Görev

Eksenlerden gelen adayları ele, tekilleştir ve **en fazla %%HEDEF%% fazı** yol haritası
biçim v1 ile yaz. Kimlikler **%%SONRAKI%%** ile başlar ve boşluksuz ilerler.

### Eleme sırası — bu sırayla uygula

1. **Kilit ihlali.** Kanıt dosyası 3. bölümündeki Değişmez Kilitler'e aykırı olan her adayı
   at. Değerliyse dosyanın sonundaki `## Karar önerisi` bölümüne taşı.
2. **Çakışma.** Kanıt 4. bölümündeki canlı + arşiv başlıklarıyla aynı işi yapan adayı at.
   İki eksen aynı işi ayrı sözcüklerle önerdiyse birleştir, iki faz yazma.
3. **Kaynak yok ya da doğrulanamaz.** Kaynağı olmayan, URL'si uydurma görünen adayı at.
4. **Kapı ölçülemez.** Kapısı komutla ölçülemeyen adayı ya ölçülebilir hale getir ya at.
5. **Engelli zincir.** Kanıt 5. bölümündeki engelli fazların konusuna bağlı adayı at.

### Sıralama

Önce riski ve borcu kapatanlar, sonra dayanıklılık, en sonda yeni yetenek ve cila.
Bağımsız fazları bağımsız bırak: gereksiz `bagimli` zinciri kurarsan biri engellendiğinde
arkasındaki her şey durur.

### Yazacağın dosyanın tam biçimi

İlk satır bir bölüm başlığıdır, sonra fazlar gelir. Başka hiçbir şey yazma —
ne önsöz, ne açıklama, ne kod çiti:

```
## Araştırma Genişlemesi — %%TARIH%% (%%SONRAKI%%–F..)

## [ ] %%SONRAKI%% · tek cümlelik başlık
- amac: bu faz bittiğinde sistemde NE değişmiş olacak
- dosyalar: src/modul.py (değiştirilir), tests/test_modul.py (yeni)
- kabul: çalıştırılabilir komut → sayısal eşik
- bagimli: —
- sure: 25dk
- kaynak: <eksen adı> · <URL ya da kitap+ilke> · kanıttaki dayanak

ÖN KOŞUL: (yalnız dış bağımlılık varsa — API anahtarı, erişim, onay)

Atomik işler:
1. …
2. …

Kasten bozma: hangi satırı bozunca hangi test kırmızı olmalı, sonra geri al.

Commit: `feat(f..): …`
```

`kaynak:` satırı **zorunludur** ve araştırmanın izidir; onsuz faz kabul edilmez.
`kabul:` satırındaki komut projede gerçekten var olan bir yürütücüyle başlamalı
(kanıt 7. bölümündeki yorumlayıcıyı kullan, çıplak `python3` yazma).

### Sert kurallar

1. **Mevcut deftere dokunma.** Var olan hiçbir fazı yeniden yazma, taşıma, silme.
2. **Kimlik boşluğu bırakma, tekrar etme.** %%SONRAKI%%'dan itibaren ardışık.
3. **Bir faz bir oturum.** 20-30 dk, en çok 1-2 dosya, en çok 3 atomik iş.
4. **Uydurma yasak.** %%HEDEF%% istendi diye kanıtsız faz yazma; az yaz, sebebini söyle.
5. **Uzun alıntı yasak.** Kaynağın fikrini kendi cümlenle yaz.
6. **Sır yazma.** Anahtar/parola değerleri hiçbir satıra girmez.

## Dosyanın sonuna ekleyeceklerin

Fazlardan sonra, varsa şu iki bölüm (yoksa yazma):

```
## Karar önerisi
- <kilit yüzünden faza dönüşmeyen ama kullanıcının kararına değen madde>
```

## Sohbete yazacağın rapor (kısa, en fazla 10 satır)

- kaç aday geldi, kaç faz yazdın
- eleme dökümü: kilit / çakışma / kaynaksız / ölçülemez kapı
- eksen başına kaç faz hayatta kaldı
- ÖN KOŞUL taşıyan fazlar
- yazamadığın varsa niçin
