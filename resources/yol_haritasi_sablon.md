# Yol haritası nasıl yazılır (biçim v1)

Bu dosya `YOL_HARITASI.md` üretmek için okunur. Şablon en altta; önce kurallar.

Yol haritası **planlama belgesi değil, süreklilik defteridir**. Tek işi vardır: yarın
oturduğunda nerede kaldığını tartışmasız söylemek. Bu yüzden hem insan hem betik okur,
ikisi de aynı satırlara yazar.

## Beş kural

**1. Faz kimliği asla değişmez.** `F01` bir kez verildi mi, konusu değişse bile kimliği
sabit kalır. Raporlar, promptlar ve tik kayıtları bu kimliğe bağlanır. Faz iptal edilirse
`[-]` işaretlenir, silinmez — silinen faz numarası geçmişi kırar.

**2. `kabul` ölçülebilir olmak zorundadır.** Fazı kapatan şey iddia değil ölçümdür.

| ✗ kapatılamaz | ✓ kapatılabilir |
|---|---|
| `kabul: sertifika ayrıştırma çalışıyor` | `kabul: pytest tests/test_tls_cert.py -q ≥9 passed` |
| `kabul: performans iyileşti` | `kabul: p95 gecikme < 200ms, ölçüm tools/olc.py --p95` |
| `kabul: kod temizlendi` | `kabul: ruff check → 0 bulgu, kapsam ≥ %85` |

Ölçemeyeceğin bir kapı yazarsan o faz sonsuza kadar açık kalır ya da yalanla kapanır.

**3. Bir faz bir oturumdur.** 20-30 dakika, en fazla 1-2 dosya, en fazla 3 atomik iş.
Daha büyükse ikiye böl. İki küçük faz bir büyük fazdan hem ucuz hem güvenilirdir.

**4. Bağımlılığı yalnız gerçekten varsa yaz.** `bagimli: F01` demek "F01 bitmeden F02
başlayamaz" demektir. Gereksiz zincir kurma: bağımsız fazlar paralel planlanabilir ve
biri engellenirse diğeri ilerler. Gerçek bağımlılık varsa mutlaka yaz — döngü sırayı
buradan bilir.

**5. Dış bağımlılığı faza gömme, ayrı satıra yaz.** API anahtarı, sunucu erişimi, üçüncü
taraf onayı gibi şeyler `- kabul:` içine değil, fazın metnine "ÖN KOŞUL" olarak yazılır.
Yoksa faz `engelli` işaretlenir ve sıradakine geçilir; koşu durmaz.

## Durum imleri

| İm | Anlam | Kim koyar |
|---|---|---|
| `[ ]` | bekliyor | plan yazarken |
| `[~]` | devam ediyor — iş başladı, kapı sağlanmadı | döngü ya da sen |
| `[x]` | bitti — kapı ölçüldü | `yol-haritasi.py isaretle` |
| `[!]` | engelli — dış bir eksik yüzünden ilerlemiyor | `yol-haritasi.py engelle` |
| `[-]` | iptal — artık yapılmayacak | elle |

İmi elle de değiştirebilirsin ama `isaretle` komutu kanıt satırını da yazar; tarihi,
turu ve ölçümü kaydeden tek yol budur.

## Sık yapılan üç hata

- **Tur numarasını faz kimliği sanmak.** Bir faz iki tur sürebilir. `F03`'ün Tur12 ve
  Tur13'te işlenmesi normaldir; ikisinde de `FAZ_ID: F03` yazar.
- **Bitmiş fazın metnini silmek.** Kapanan faz dosyada kalır; kanıt satırı onun mezar
  taşıdır. Dosya şişerse eski fazları `ARCHIVE_LOG.md`'ye taşı, ama kimlikleri koru.
- **Kapıyı fazın kendi çıktısına bağlamak.** `kabul: rapor "başarılı" diyor` bir kapı
  değildir. Kapı, fazın dışından ölçülebilen bir şey olmalı.

---

## Şablon

```markdown
# {PROJE} — Yol Haritası
<!-- tur-promptu:yol-haritasi v1 -->

> Durum imleri: `[ ]` bekliyor · `[x]` bitti · `[~]` devam · `[!]` engelli · `[-]` iptal
> Tikleri `yol-haritasi.py` atar; bu dosyayı ajan elle düzenlemez.

## Değişmez Kilitler
(Tüm fazlarda geçerli kurallar: dış bağımlılık yasağı, mimari sabitler, güvenlik
çekirdeği, sıfır regresyon. Bu bölüm faz değildir, parser atlar.)

## [ ] F01 · tek cümlelik başlık
- amac: bu faz bittiğinde sistemde NE değişmiş olacak
- dosyalar: src/modul.py (değiştirilir), tests/test_modul.py (yeni)
- kabul: pytest -q ≥120 passed, 0 failed, 0 skipped
- bagimli: —
- sure: 25dk

ÖN KOŞUL: (varsa dış bağımlılık — yoksa bu satırı yazma)

Atomik işler:
1. …
2. …

Kasten bozma: hangi satırı bozunca hangi test kırmızı olmalı, sonra geri al.

Commit: `feat(f01): …`

## [ ] F02 · ikinci fazın başlığı
- amac: …
- dosyalar: …
- kabul: …
- bagimli: F01
- sure: 25dk
```

## Kurma ve denetim

```bash
yol-haritasi.py kur --proje PROJEADI    # boş defter oluştur
yol-haritasi.py dogrula                 # biçim denetimi — plan yazınca MUTLAKA çalıştır
yol-haritasi.py durum                   # nerede kaldım
```

`dogrula` şunları yakalar: eksik `amac`/`kabul` satırı, tekrarlanan faz kimliği,
tanımsız faza bağımlılık, imi unutulmuş başlık, kanıtsız `[x]`.
