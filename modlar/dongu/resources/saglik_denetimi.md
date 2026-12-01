## 1c. Sağlık Denetimi — Koşmadan Önce Bak

> **Doktor kipleri (5.39 · 17 Eki 2026):** `divan dongu doktor` (tam) · `--ozet` (proje tablosu + HATA) · `--hata` · `--json` (makine okunur) · `--kurulum` (PATH kısayolları, ajan bağlantıları, profillerdeki ölü yollar). Aynı depoda aynı dal çakışması artık depo kimliğine bakar; `:(glob)` yol desenleri sahte uyarı vermez.

`divan dongu tani` tanımlı bütün profilleri tarar, hiçbir şeyi değiştirmez, her bulgunun
düzeltme komutunu yazar. `divan dongu baslat` bunu **kendisi de çağırır**: hata varsa döngü
başlamaz. Kapatmak için `TUR_TANI=0`, hataya rağmen koşmak için `--zorla`.

```bash
divan dongu tani                    # hepsi
divan dongu tani PROJEA PROJEF    # seçili
divan dongu kart PROJE --uygula     # projeye kullanım kartı yaz (§1d)
divan dongu brief PROJE             # yeni sohbete yapıştırılacak açılış metni (§1d)
divan dongu onar PROJE              # geçmiş ikiz raporları listele (kuru çalışma)
divan dongu onar PROJE --uygula     # onar; yedekler reports/.ikiz-yedek/ altına
```

### Koşarken: tur sağlık kontrolü

Denetim koşumdan **önce** bakar; bir de koşum **sırasında** bakan bir kapı var.
Sebebi şu: adaptör sözleşmesi yalnız *"süreç hatasız bitti"* der, *"iş yapıldı"*
demez. Bir tur `rc=0` dönüp hiçbir şey üretmemiş olabilir — model işi anlamamıştır,
prompt boştur, ya da ajan raporu yazıp kodu değiştirmemiştir. Döngü bunu bilmez ve
sıradaki tura geçer; sabah bakarsın ki on tur koşmuş, ortada iş yok.

Her turun sonunda beş şey ölçülür ve biri bile tutmazsa günlüğe `⚠` düşer, macOS
bildirimi çıkar (döngü **durmaz** — durmak da yanlış olurdu, tek boş tur koşuyu
iptal ettirmez):

| Uyarı | Ne demek |
|---|---|
| `rapor-çok-kısa` | rapor `TUR_RAPOR_ASGARI` (800 B) altında — muhtemelen özet, kanıt yok |
| `kod-değişmedi` | izinli yollarda tek satır değişmemiş |
| `blokA-değişti` | prefix donmadı, bu turun girdisi önbelleksiz faturalandı |
| `blokB-ayracı-yok` | prompt Blok A/B yapısında değil |
| `faz-kararı-yazılmadı` | yol haritası var, faz atanmış, `.tur-faz-sonuc` boş kalmış |

Kapatmak için `TUR_SAGLIK=0`; eşikler `TUR_RAPOR_ASGARI` ve `TUR_BLOKB_TAVAN`.

Proje başına baktıkları: dal (main/master ve detached HEAD reddedilir) · köprü dizinleri ·
`ACTIVE_TURN.md` var mı ve **işaretçi hizalı mı** · artık `.tur-DUR` · adaptörler var ve
çalıştırılabilir mi · inceleyici dosya yazabiliyor mu · `TUR_IZINLI_YOLLAR` gerçekten var mı ·
yol haritası biçimi · aynı tur için **ikiz rapor**.

Projeler arası baktıkları — bunlar tek projeye bakarken görünmez:

| Çakışma | Niçin önemli |
|---|---|
| Aynı `TUR_KOK` | iki döngü aynı köprüye yazar, turlar birbirini ezer |
| İç içe `TUR_KOK` | dıştaki döngü içtekinin dosyalarını kendi işi sanar |
| Aynı dal | iki döngü aynı dala commit atar |
| Aynı `TUR_PROJE` | rapor ve prompt adları birebir aynı olur |

> 🔬 **İkiz rapor (ölçülmüş, 9 Eyl 2026).** Prompt ajana raporu konulu bir adla yazdırır
> (`PROJEA_FazB_Tur25_..._raporu.md`), sürücü ise adaptöre kanonik adı verir
> (`PROJEA_FazB_Tur25_raporu.md`). Adaptör sohbet metnini kanonik dosyaya yazınca ortaya iki
> dosya çıkar ve inceleyici **kısa olanı** doğrular. Ölçüm: PROJEA Tur23'te 1574 B'lık özete
> karşı 13910 B'lık asıl rapor; PROJED Tur76'da 1320 B'a karşı 9823 B. Yani o turlarda
> "bağımsız doğrulama" fiilen yapılmadı. Adaptörler artık turun başından beri değişmiş
> `reports/*_raporu.md` dosyalarını tarayıp **en dolgun olanı** kanonik dosyaya yazıyor.

---

