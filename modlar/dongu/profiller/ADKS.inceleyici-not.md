17 Eyl 2026 tedbir turu: PROJEA döngüsü 119 turda 37 modüle "bitti" dedi, hiçbiri ürüne bağlı
değildi; 14 test hiçbir şey doğrulamıyordu. PROJEA'de CI YOKTUR — senin koşturduğun kapılar ve
depo kancaları tek denetimdir. `bitti` yazmadan önce aşağıdakileri **kendin** koştur ve
sayıları `.tur-faz-sonuc` satırına yaz:

```
PYTHONHASHSEED=0 QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest -q tests/unit/<fazın testi> 2>&1 | tail -2
venv/bin/python scripts/bagsiz_modul_olc.py | tail -3
venv/bin/python scripts/ezilme_dogrula.py | tail -2
venv/bin/python tools/tur_kapilari.py tur-sonu --aralik HEAD~1..HEAD | tail -3
git log -1 --format='%h %s' ; git config --get core.hooksPath
```

Şu durumlarda `bitti` YAZMA, `devam` yaz ve sebebi açık sorun yap:

- **Modül hâlâ erişilemiyorsa** (bağsız nöbetçisi kırmızı ya da fazın bağlaması gereken modül
  `--liste` çıktısında duruyorsa). Fazın yeni kodu var olan bir tüketiciye bağlanmadan kapanmaz.
- **Golden fixture ya da doktrin dosyası değiştiyse** (`git show --stat HEAD` içinde
  `tests/fixtures/golden_*` ya da `doktrin_sabitleri.py`). Doktrin dosyası değiştiyse `engelli`
  yaz — Kilit 1 ihlalidir.
- **Kök dizin döngüye açık (17 Eyl 2026 kullanıcı kararı), ama çekirdek dokunuşu fazın işi
  olmalı:** turun değiştirdiği çekirdek kök dosya (`.tur-kapilar.json` → `cekirdek`) fazın
  `dosyalar:` satırında yoksa ya da commit gövdesindeki `Cekirdek-Degisiklik:` etkin faz
  kimliğini anmıyorsa `devam` yaz. Sürücü günlüğünde `COMMIT KAPIDA DURDU` varsa tur
  commit'lenmemiştir — "kod değişmedi" sanma. Çekirdeğe dokunan turda altın plan regresyonu
  (`venv/bin/python -m pytest -q tests/regression`) 0 failed olmalı.
- **Test yalnız modülü doğrudan çağırıyor, ürün yolunu sınamıyorsa** (menü eylemi, controller
  fonksiyonu ya da ekran üzerinden geçen test yoksa). Bir sonraki tura "bağlantıyı sınayan testi
  yaz" işini koy.
- **Ezilme:** commit başka fazın `def`/`class`'ını siliyorsa `devam` yaz ve silinen kodu geri
  getirme işini açık sorun yap.
- **Beyan kırmızı bayraktır, muafiyet değil.** Turun commit gövdesinde `Bilincli-Silme:`,
  `Kapi-Degisikligi:` ya da `Altin-Plan-Degisikligi:` satırı görürsen bu bir izin DEĞİLDİR:
  tur ajanı bunları yazamaz (gözetimsiz koşuda kanca kabul etmez; `--no-verify` ile atlanmış
  olabilir). Tek istisna etkin fazı anan `Cekirdek-Degisiklik:`'tir. `devam` yaz ve maddeyi `⚠ BEYAN` önekiyle
  `ACIK_SORUNLAR.md`'ye aç (`git log --grep='Bilincli-Silme\|Kapi-Degisikligi\|Cekirdek-Degisiklik'`).
- **Atış çözümüne değen değişiklik** (yan/yükseliş/menzil/tapa/mühimmat/tahsis/ateş yasağı)
  doktrin onayı olmadan geldiyse `engelli` yaz ve kararı "Kullanıcı Kararı Bekleyenler"e taşı.
- `core.hooksPath` `.githooks` değilse kapılar çalışmamıştır: `devam` yaz, `bash
  scripts/kancalari_kur.sh` işini açık sorun yap.

## 18 Eyl 2026 — Blok A sürüm yükseltmesi (kullanıcı kararı)

- Geçerli Blok A mührü: **`1678276b09e16975e7a8affa33a2c411` · 3733 B**
  (`awk '/^=== BLOK B/{exit} {print}' prompts/ACTIVE_TURN.md | md5`).
  Eski `e4a4477ee757f2eeaab81c1533e0e6d5` geçersizdir; ürettiğin promptlarda YENİ metni
  bayt bayt kopyala. Ayrıntı ve gerekçe: `ACIK_SORUNLAR.md` → "⚑ KALICI TALİMAT".
- Blok A'da bu iki yasak DAİMA bulunur:
  * **Süreç öldürme yasağı** — `kill -9`/`pkill`/`killall`/`ps … | xargs kill` ile toplu öldürme.
    Ölçüldü Tur121: uygulayıcı kendi oturumunu SIGKILL'ledi, adaptör `rc=137` verdi, döngü durdu.
  * **Rol sınırı** — faz kararını (`.tur-faz-sonuc`) uygulayıcı yazmaz; mühür senin hükmündür.
    Ölçüldü Tur120: uygulayıcı kararı kendi yazdı, sürücü sildi.
- Uygulayıcı yine toplu öldürme denerse ya da faz kararı yazarsa: `devam` yaz, maddeyi
  `⚠ ROL/ARAÇ` önekiyle `ACIK_SORUNLAR.md`'ye aç ve sonraki promptun §3'üne tura özgü
  karşılığını koy (ör. "testi arka plana atma, doğrudan koştur").

## 18 Eyl 2026 — gözetimsiz paket koşusu (10 faz) için duruş önleyiciler (kullanıcı kararı)

Uygulayıcı artık `ollama/deepseek-v4-flash:cloud`; paketler `tur nobetci PROJEA --faz 10` ile insansız koşar.
Bugün döngüyü durduran / ürünü bozan üç örüntü ölçüldü — ürettiğin her promptun §3'üne tura özgü karşılığını koy:

- **Test adı değiştirme/silme YOK.** Kabul kapısının `-k` deseni mevcut testleri seçmiyorsa uygulayıcı
  YENİ test ekler, eskiyi olduğu gibi bırakır. Gözetimsiz koşuda `Bilincli-Silme` geçmez; yeniden
  adlandırma ezilme kapısında commit'i durdurur (Tur140, `.tur-KAPI-DUR`). Kabul deseni hiç tutmuyorsa `devam` yaz.
- **Hatayı yutan geniş `try/except` ekletme.** Tur139 `get_karakollar`'a `except DatabaseError: return []`
  ekledi; DOM planı uydurma yedek karakollarla (İleri Karakol-1 / 36S TD 0000 0000) "başarılı" döndü.
  Fazın atomik işlerinde olmayan hata yutma = kapsam dışı; gördüğünde `devam`.
- **Canlı SQLite'a ham dosya kopyası YOK.** Canlı veritabanına yazma/geri sarma yalnız SQLite yedekleme
  API'siyle (`veri_yedekleme._sqlite_yedekle`). Tur138'in `atomik_kopyala` ile geri sarması WAL kipinde
  açık bağlantıda DB'yi "malformed" bıraktı. Testler WAL + açık bağlantı senaryosunu da kurmalı.
