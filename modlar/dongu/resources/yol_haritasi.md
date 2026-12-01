## 1b. Yol Haritası — Sürecin Tek Gerçek Kaynağı (Süreklilik Defteri)

Köprü **bir turu** taşır. Yol haritası **bütün işi** taşır: hangi fazlar var, hangisi bitti,
hangisi neden takıldı. Amacı tek bir soruyu her zaman cevaplayabilmektir: *dün nerede kalmıştım?*

Dosya: proje kökünde `YOL_HARITASI.md`. Betik: `scripts/yol-haritasi.py`.
Yoksa döngü eskisi gibi çalışır — bu bölüm tamamen isteğe bağlıdır.

**Defteri ASLA `grep -A` / `sed -n` ile tarama.** Defter büyür (ölçüldü 23 Eyl 2026,
PROJEF: 522 KB · 211 faz); kimliğe göre okumanın tek doğru yolu şudur:

```bash
yol-haritasi.py --dosya docs/YOL_HARITASI.md goster F313 --bagimli   # tek blok + bağımlılık durumu
yol-haritasi.py --dosya docs/YOL_HARITASI.md sonraki                 # sıradaki uygun fazın bloğu
yol-haritasi.py --dosya docs/YOL_HARITASI.md sonraki -n 10 --liste   # plan: tek satırlık başlıklar
```

`goster` 2,8 KB basar; aynı bloğu kabuk komutlarıyla aramak ölçülen koşularda 5-8 tur
deneme-yanılma ediyordu (yanlış desen → `grep -n` → üst üste binen `sed` pencereleri) ve
her çağrı bütün konuşmayı yeniden gönderdiği için bedeli bloğun kat kat üstüne çıkıyordu.

**Defter büyüdükçe kapanmışları arşive taşı.** `arsivle` canlı defteri küçültür, hiçbir
satırı silmez; taşınan bloklar `YOL_HARITASI_ARSIV.md`ye bayt bayt aynı gider:

```bash
yol-haritasi.py --dosya docs/YOL_HARITASI.md arsivle                     # kuru koşum
yol-haritasi.py --dosya docs/YOL_HARITASI.md arsivle --iptalleri-de --uygula
```

Canlı defterde KALAN: açık/engelli her faz · son 10 kapanmış (`--son-bitti`) · açık bir
fazın `bagimli:` satırında adı geçen kapanmış fazlar. Beş güvence tutmazsa hiçbir dosya
yazılmaz: satır çoklu kümesi korunur · biçim denetimi temiz · kapanmış faz kümesi aynı ·
sıradaki faz listesi aynı · erişilmez faz kümesi aynı · taşınan her blok md5 eşit.
Arşivdeki faz "tanımsız" sayılmaz; `goster` onu arşivden okur, `dogrula` bağımlılığını
kabul eder. **Döngü koşarken uygulama** — mühür yazan turla yarışır; `--uygula`yı döngü
durduğunda çalıştır.

### Biçim (v1)

```markdown
# PROJE — Yol Haritası
<!-- tur-promptu:yol-haritasi v1 -->

## [ ] F01 · X.509 sertifika güven zinciri
- amac: TLS el sıkışmasındaki sertifikayı saf ASN.1 ile çözmek
- dosyalar: core/tls.py, tests/test_tls_cert.py
- kabul: pytest -q ≥1014 passed, 0 failed, 0 skipped
- bagimli: —
- sure: 25dk

Atomik işler, kasten bozma adımları, tuzaklar — serbest metin.
```

Durum imleri: `[ ]` bekliyor · `[x]` bitti · `[~]` devam · `[!]` engelli · `[-]` iptal.
`amac` ve `kabul` zorunludur; **`kabul` ölçülebilir bir kapı olmalıdır** — "çalışıyor" değil,
"pytest -q ≥1014 passed". Kapı ölçülemezse faz kapatılamaz, çünkü kapatan şey ölçümdür.

`bagimli: F01` sırayı belirler: F01 bitmeden F02 başlatılmaz. Zincir kurmak zorunlu değildir;
bağımsız fazlar `—` yazar ve sırayla koşar.

### İki yazar, tek defter

Aynı dosyaya hem insan hem döngü yazar. Kesintisizlik buradan gelir:

| Kim | Ne zaman | Komut |
|---|---|---|
| Sen, elle çalışırken | bir fazı kendi ajanınla bitirdiğinde | `yol-haritasi.py isaretle F03 --kanit "128 passed"` |
| Sen, ara not düşerken | yarım bıraktığında | `yol-haritasi.py not F03 "fixture hazır, ayrıştırıcı kaldı"` |
| Döngü | her turun sonunda | otomatik — aşağıdaki mühür |

Ertesi gün `divan dongu faz PROJE 4` dediğinde döngü defteri okur, **senin elle kapattığın
fazları da bitmiş sayar** ve sıradakinden devam eder. İki çalışma biçimi arasında geçiş
yaparken hiçbir şey kaybolmaz.

### Mühür — tiki betik atar, model değil

İnceleyici yol haritasını **elle düzenlemez**. Yaptığı tek şey `.tur-faz-sonuc` dosyasına
tek satır karar yazmaktır:

```
F03 bitti · 1014 passed, 0 failed · commit a1b2c3d
F03 devam · iş 2 yarım kaldı
F03 engelli · EDGAR_USER_AGENT tanımsız
```

Sürücü bu satırı `yol-haritasi.py uygula` ile işler; imi ve kanıt satırını betik yazar.
**Karar dosyası yoksa hiçbir tik atılmaz.** Tik atmamak güvenli varsayılandır: eksik kayıt
düzeltilebilir, uydurma kayıt sürecin tamamını yalanlar.

Hangi turun hangi fazı kapattığı, promptun §1 bölümündeki `FAZ_ID: F03` satırından okunur.
İnceleyici ürettiği her prompta bu satırı koyar.

### Kurulum ve koşum

Defter bir kez kurulur, sonra kendi kendini günceller. Kurmanın iki yolu var: fazları
elle yazmak (`resources/yol_haritasi_sablon.md`) ya da projeyi bir plancı ajana okutmak
(`resources/yol_haritasi_uretim_promptu.md` — hazır prompt). Plancı **ayrı ve taze bir
oturumda** koşar, kod yazmaz, tek çıktısı `YOL_HARITASI.md`'dir.

```bash
divan dongu yol PROJE                 # defteri göster, hiçbir şey başlatma
divan dongu faz PROJE 1               # ÖNCE tek faz dene, çıktıyı oku
divan dongu faz PROJE 4               # temizse: 4 faz kapanınca dur
```

Plan iyi görünüyor olabilir; `kabul` kapılarının gerçekten ölçülebilir olduğu ancak bir
tur koştuğunda anlaşılır. Çoklu faz başlatmadan önce tek faz koştur.

`--faz N` üç şey yapar: tur tavanını `N + 2` yapar (düzeltme turları da tur harcar, §6.D D11),
sıradaki N fazı `ACIK_SORUNLAR.md`'nin tepesine sabitler (§6.D D1) ve faz sayacını açar.
Döngü N faz kapandığında durur — tur tavanı dolmadan önce ya da sonra, hangisi önce gelirse.

> ⚠️ **Faz sayısı tur sayısı değildir.** Bir faz iki tur sürebilir (düzeltme), bir tur hiçbir
> fazı kapatmayabilir (açık sorun temizliği). `--faz 4` dört fazı garanti eder, dört turu değil.

---

