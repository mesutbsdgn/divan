# Yol haritası üretim promptu

Bir projeye **sıfırdan** yol haritası kurdurmak için kullanılır. Aşağıdaki metni kopyala,
köşeli parantezleri doldur, proje dizinindeki herhangi bir ajana (Claude Code, Codex,
OpenCode, Gemini) ver. Ajan projeyi okur ve `YOL_HARITASI.md` dosyasını yazar.

Bu bir **planlama** işidir, kodlama değil. Ayrı ve taze bir oturumda çalıştır.
Bir kez yapılır; sonrasında döngü defteri kendi günceller.

Model seçimi: bu iş projenin tamamını okumayı ve gerçek işi uydurma işten ayırmayı
gerektirir. Güçlü bir model kullan (Opus, Sonnet, GPT sınıfı). Ucuz model burada değil,
fazları **uygularken** kazandırır.

---

## KOPYALANACAK PROMPT

```
Sen bu turda PLANCISIN. Kod YAZMAYACAKSIN, dosya DEĞİŞTİRMEYECEKSİN, commit ATMAYACAKSIN.
Tek çıktın bir dosyadır: YOL_HARITASI.md

## Görev

[PROJE ADI] projesini oku ve önümüzdeki [15-20] fazı içeren bir yol haritası yaz.
Dosyayı şuraya yaz: [DİZİN]/YOL_HARITASI.md

## 1. Önce kanıt topla — plan uydurmadan önce projeyi öğren

Şu kaynakları oku ve neyin gerçekten yapılmayı beklediğini çıkar:

- Proje hafızası: CLAUDE.md, MEMORY.md, CURRENT_STATE.md, README
- Açık borçlar: ACIK_SORUNLAR.md, docs/ altındaki borç/roadmap belgeleri
- Kodda duran işaretler: TODO, FIXME, "şimdilik", "geçici", skip edilmiş testler
- Testlerin ve nöbetçilerin şu anki durumu (komutu çalıştırıp gerçek sayıyı gör)
- Son 30 commit: git log --oneline -30
- Yarım kalmış dosyalar, kullanılmayan modüller, kapatılmamış kapılar

Her fazın bir kanıta dayanması gerekir. Kanıtı olmayan fazı YAZMA.

## 2. Sonra fazları yaz

Biçim tam olarak şu (tur-promptu yol haritası v1). Dosyanın ilk iki satırı aynen böyle:

# [PROJE ADI] — Yol Haritası
<!-- tur-promptu:yol-haritasi v1 -->

Ardından, tüm fazlarda geçerli olan değişmez kuralları tek bir "## Değişmez Kilitler"
bölümünde topla (bu bölüm faz değildir). Sonra her faz için:

## [ ] F01 · tek cümlelik başlık
- amac: bu faz bittiğinde sistemde NE değişmiş olacak (tek cümle)
- dosyalar: src/modul.py (değiştirilir), tests/test_modul.py (yeni)
- kabul: ölçülebilir kapı
- bagimli: —
- sure: 25dk
- kaynak: bu fazın nereden çıktığı (hangi borç maddesi, hangi TODO, hangi düşen test)

ÖN KOŞUL: (yalnız dış bir bağımlılık varsa — API anahtarı, sunucu erişimi, onay)

Atomik işler:
1. …
2. …

Kasten bozma: hangi satırı bozunca hangi test kırmızı olmalı, sonra geri al.

Commit: feat(f01): …

## 3. Uyulacak kurallar

1. **Faz = tek oturum.** 20-30 dakika, en fazla 1-2 dosya, en fazla 3 atomik iş.
   Daha büyük görünen işi ikiye böl ve iki faz yap.

2. **`kabul` ölçülebilir olmak zorunda.** Fazı kapatan şey iddia değil ölçümdür.
   ✗ "sertifika ayrıştırma çalışıyor"     ✓ "pytest tests/test_tls.py -q ≥9 passed"
   ✗ "performans iyileşti"                ✓ "p95 < 200ms, ölçüm tools/olc.py --p95"
   Ölçemeyeceğin bir kapı yazarsan o faz sonsuza kadar açık kalır.

3. **Kapı fazın dışından ölçülebilmeli.** "Rapor başarılı diyor" bir kapı değildir.

4. **Bağımlılığı yalnız gerçekten varsa yaz.** `bagimli: F01` demek "F01 bitmeden F02
   başlayamaz" demektir. Gereksiz zincir kurma — bağımsız fazlar biri engellense de
   ilerler. Gerçek bağımlılığı ise mutlaka yaz.

5. **Dış bağımlılığı kabul kapısına gömme.** API anahtarı, erişim, üçüncü taraf onayı
   "ÖN KOŞUL" satırına yazılır. Böyle bir faz engellenirse koşu durmaz, sıradakine geçer.

6. **Kimlikler F01'den başlar ve boşluksuz gider.** Kimlik sonradan değişmez.

7. **Mevcut mimariye aykırı iş yazma.** Bir faz var olan bir kararı bozuyorsa
   (örneğin "yeni tablo YOK, audit_log'dan türetilir" gibi bir kilit varsa),
   o fazı yazma; bunun yerine dosyanın sonuna "## Kullanıcı Kararı Bekleyenler"
   başlığı açıp seçeneği oraya yaz.

8. **Sayıyı doldurmak için iş uydurma.** [15-20] faz istendi ama kanıtlı iş daha azsa,
   daha az yaz ve kaç faz yazdığını, niçin daha fazlasını yazmadığını söyle.
   Uydurma faz, gözetimsiz koşan bir döngüde gerçek kod olarak yazılır.

9. **Sırala.** Önce riski/borcu kapatanlar, sonra yeni yetenek. Bir faz bir başkasının
   üstüne inşa ediliyorsa sıralaması ve `bagimli` satırı bunu göstersin.

## 4. Bitirince

Şu komutu çalıştır ve çıktısını rapor et:

    ~/.agents/skills/divan/modlar/dongu/scripts/yol-haritasi.py --dosya [DİZİN]/YOL_HARITASI.md dogrula

Denetim hata verirse düzelt ve tekrar çalıştır. Temiz çıkana kadar bitirme.

## 5. Sohbete yazacağın rapor (kısa)

- Kaç faz yazdın, kaçı borç kapatıyor kaçı yeni yetenek
- Her fazın kanıtı nereden geldi (tek satırlık liste)
- ÖN KOŞUL taşıyan fazlar hangileri
- Kullanıcı kararı bekleyen madde var mı
- Yazamadığın faz varsa niçin

Uzun metin dökme; yol haritası zaten dosyada.
```

---

## Prompt verildikten sonra

```bash
divan dongu baslat PROJE --yol        # defteri gözden geçir, gerekirse elle düzelt
divan dongu baslat PROJE --faz 1      # ÖNCE TEK FAZ dene, çıktıyı oku
divan dongu baslat PROJE --faz 5      # temizse gerçek koşu
```

İlk fazı tek başına koşturmadan çoklu faz başlatma. Plan iyi görünüyor olabilir ama
`kabul` kapılarının gerçekten ölçülebilir olduğu ancak bir tur koştuğunda anlaşılır.

**Gereklilik:** faz mührünü döngünün atabilmesi için inceleyici adaptörünün dosya yazabilmesi
gerekir (`claude-inceleyici.sh` yazar, `openclaw.sh` yazamaz). Profilinde `openclaw.sh`
kullanıyorsan fazlar otomatik kapanmaz; tikleri elle atarsın.

## 🔴 "Kullanıcı Kararı Bekleyenler" dokunulmazdır

O başlıktaki maddeleri faza ÇEVİRME, karara bağlama, "netleşti" deyip kapatma. Madde orada
durduğu sürece insan henüz karar vermemiştir. Yeni bir karar gerekiyorsa o başlığa madde
EKLE, oradan çıkarma. (Ölçüldü 11 Eyl 2026, PROJEF: döngü on maddenin onunu da kendi
karara bağlayıp faza çevirdi — GPU alımı, hesap kilidi, OCR, yedek anahtarı saklama dahil.)
