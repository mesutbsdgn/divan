## 1g. Kapı Kiti — Ezilme · Bağsız Modül · Beyan · Kilit (5.29.0)

**Niçin.** 10–17 Eyl 2026'da gözetimsiz döngüde testler YEŞİLKEN şunlar ölçüldü: bayat kopyanın
üstüne yazılan başka fazın kodu (ezilme), hiçbir uca bağlanmayan onlarca "kütüphane" modülü
(bağsız), göç dosyası olmadan canlı veritabanına elle DDL, elle yazılmış kanıt/damga dosyası.
Kapılar kurulduktan sonra kullanıcı bir açık daha gösterdi: kapıya takılan ajan kodu düzeltmek
yerine commit'e `Bilincli-Silme: kod temizliği` yazıp geçebiliyordu. Kural yazmak kapı kurmak
değildir; bu kit her projeye aynı kapıları kurar.

Kanonik dosya `kapilar/tur_kapilari.py` (tek dosya, standart kütüphane, Python ≥ 3.8). Projeye
`tools/tur_kapilari.py` olarak **kopyalanır** (CI ve kanca beceri dizinini görmez); sürüm kayması
`divan dongu tani`da görünür, `divan dongu kapi guncelle PROJE` yükseltir.

```bash
divan dongu kapi kur PROJE        # kit + .githooks (pre-commit · commit-msg · pre-push) + .tur-kapilar.json
divan dongu kapi olc PROJE        # bağsız taban ölçümü → süreli borç listesi (faz BELIRSIZ, +45 gün)
divan dongu kapi durum            # bütün projeler: kit sürümü · kanca · borç · süresi geçen borç
divan dongu kapi beyanlar PROJE   # ⚑ beyan defteri (Bilincli-Silme / Kapi-Degisikligi / Cekirdek-Degisiklik)
divan dongu kapi bagsiz PROJE --liste
divan dongu kapi devam PROJE      # kapı durdurmasını incele ve kaldır (.tur-KAPI-DUR)
divan dongu kapi sina             # kit kendini geçici depoda kasten bozar (46 denetim)
```

| Hüküm | Kırmızı olur | Geçer |
|---|---|---|
| **Ezilme** | commit başka commit'in eklediği ≥8 anlamlı kod satırını (ya da bir CI adımını) siliyor ve satırlar hedef ağaçta hiçbir yerde yok | satır taşınmışsa; konu TEK faz taşıyor ve ekleyenin tek fazıyla aynıysa; insan beyanı dosyayı adlandırıyorsa |
| **Beyan** | dosyayı adıyla (yol / uzantılı ad / ≥2 parçalı modül yolu) söylemiyor · dayanağı yok (F12 · K3 · sha · ADR-7 · #12 · YYYY-AA-GG) · **gözetimsiz koşuda HER beyan** | insan yazdı, dosya + dayanak var — yine de `⚑` basılır |
| **Bağsız** | erişilemeyen yeni aday modül · listede olup artık bağlı olan satır · fazsız/tarihsiz borç | borç listesindeki modül. **Süresi geçen borç 5.30.0'dan beri UYARIDIR** (`⏰`): gündelik commit'i durdurmaz; `divan dongu tani` · CI · `--kati-borc` kırmızı yakar |
| **Kapı ayarı** | `.tur-kapilar.json` / kit / `.githooks/` / `korunan_yollar` değişti ve geçerli `Kapi-Degisikligi:` yok · gözetimsizde her değişiklik | borç satırı SİLMEK her zaman serbest |
| **Kapsam** (kit 1.2.0, UYARI) | tur diff'inde fazın `dosyalar:` listesi + `kapsam.izinli` dışında dosya var | listede/dizin altında/izinli desende · defter ya da faz bulunamazsa `ℹ ölçülemedi`, sayılmaz. `kapsam.kati=true` kırmızı yapar; `etkin`/`kati` gevşetmek ve `izinli` genişletmek beyan ister |
| **Ezilme kabul defteri** (kit 1.3.0) | — | `.tur-ezilme-kabul.json`: insan imzalı, gerekçeli (≥20 kr) `{commit,dosya,gerekce,karar_veren,tarih}`; bulguyu kırmızıdan `✓ kabul defteri`ne çevirir. Gözetimsizde defter turun TABANINDAN okunur (ajan kendini aklayamaz); defter bir kapı dosyasıdır (`Kapi-Degisikligi:` ister). `kabul liste` · `kabul oner --aralik A..B` (iskelet, yazmaz) |
| **Kilit** | `kilitli` dosyanın özeti değişti | — |
| **Çekirdek** | `cekirdek` desenine uyan dosya `Cekirdek-Degisiklik:` beyansız değişti; gözetimsizde beyan etkin fazı (`TUR_FAZ_ID`) göstermiyor | beyan + dayanak |

**Katmanlar — biri atlanırsa öbürü tutar.**
1. **Kanca** (`core.hooksPath=.githooks`). `--no-verify` atlar; bu yüzden tek başına kapı değildir.
2. **Tur sonu kapısı.** Sürücü her turdan sonra `tur_kapilari.py tur-sonu --aralik <tur öncesi>..HEAD`
   koşturur (gözetimsiz hükümle). Kırmızıysa inceleyici KOŞMAZ, `.tur-KAPI-DUR` yazılır, döngü
   **kalıcı** durur (`--zorla` atlatmaz). İnsan bulguları okuyup `divan dongu kapi devam PROJE` der
   (komut dosyayı gösterir, onay ister, kaldırır).
3. **Başlatma kapısı (5.30.0'da yumuşadı).** `divan dongu baslat` kitsiz projede döngüyü REDDETMEZ:
   kiti **asgari kipte kendisi kurar** (ezilme + beyan + kapı ayarı + kilit; bağsız ölçümü
   kapalı, sebebi yazılı) ve kurulum commit'ini beyanıyla atar. Ürün köklerini insan
   doldurup `divan dongu kapi olc PROJE` deyince bağsız kapısı da açılır. Sağlıksız kit
   (`durum --kati`) yine durdurur. Kendi EŞDEĞER kapısı olan proje kit yerine iki komut verir: `TUR_KAPI_DURUM`
   (sağlık; çıkış 0) ve `TUR_KAPI_TUR_SONU` (sürücü her turdan sonra `TUR_ARALIK=<önce>..HEAD`
   ve `TUR_GOZETIMSIZ=1` ile koşturur; çıkış ≠ 0 döngüyü durdurur). İkisi birlikte zorunludur;
   eşdeğerlik iddiası beyan kurallarını (dosya + dayanak, gözetimsizde geçersiz, kapı ayarı
   beyanı) kapsamalıdır. Bilinçli muafiyet yalnız kod içermeyen proje için:
   `TUR_KAPI_ZORUNLU=0` + `TUR_KAPI_NOT`.
4. **CI** (varsa): `ezilme --aralik`, `bagsiz`, `beyanlar --aralik`. Proje testi `durum --kati`
   çağırır; kancasız klonda paket kırmızıdır (CI ortamında kanca denetimi atlanır).
5. **Sürücü commit'i kancada reddedilirse** değişiklik sahnede kalıp sonraki turda ezilmez:
   döngü `COMMIT KAPIDA DURDU` diye durur.

**Beyan kuralı — pazarlıksız.** `Bilincli-Silme:` ve `Kapi-Degisikligi:` **insan kararıdır**.
Uygulayıcı ajan (Gemini, Sonnet, Codex…) bunları yazmaz; `TUR_GOZETIMSIZ=1` (sürücü dışa aktarır)
ya da `Tur<N>:` konusu altında beyan geçersizdir ve kendisi bulgudur. Dayanak da yazılabilir bir
metindir — asıl güvence gözetimsiz yasağı ve `⚑` defterinin insan tarafından okunmasıdır.
`~/.gemini/GEMINI.md` 1.9b ve `divan dongu gemini` MUTLAK KURALLAR 8–10 aynı şeyi söyler.

**Yeni proje.** `divan dongu kur PROJE` → `divan dongu kapi kur PROJE` → `.tur-kapilar.json`'da `urun_kokleri`,
`arac_kokleri` (glob değil, açık liste), `kilitli`, `cekirdek`, `hizli_test`, `tam_test` →
`divan dongu kapi olc PROJE` → kurulum commit'i (`Kapi-Degisikligi: … — <tarih>`). Dil desteklenmiyorsa
`bagsiz.kapali_sebebi` yazılır; sebepsiz kapalı kapı `durum --kati`da kırmızıdır.

