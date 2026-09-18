Bu not 17 Eyl 2026 tedbir turunda yazıldı. O gün PROJEA'de ürünün giriş noktalarından
(`main.py`, `main_qt.py`, `adk.py`, `cli_simulator.py`) erişilemeyen **37 modül** ölçüldü
(33 kök + 4 paket modülü); döngü 119 turda bunları "bitti" saydı ama ürüne bağlamadı.
Her modülün kanıtlı kararı `BAGSIZ_MODUL_KARARLARI.md` dosyasındadır (A bağla · B sil ·
C faz · D kullanıcı/doktrin kararı). Aşağıdakiler bu projede bağlayıcıdır.

- **Bu araştırmanın odağı bağsız modül borcudur.** Kanıt §3b'deki liste yol haritası
  borcudur. Oradaki bir modülü bağlayan aday, yeni iş açan adaydan önce yazılır. Listedeki
  bir modülün işini yeni bir modülle yeniden yazma — çakışmadır.
- **Her aday TEK bir modülü (ya da tutarlı küçük bir grubu) VAR OLAN bir tüketiciye
  bağlar** ve o tüketiciyi `dosyalar:` satırında `(değiştirilir)` diye yazar. Tercih edilen
  tüketiciler:
  - `dialogs/sistem_menusu.py` (`sistem_menusu_kur` — Sistem menüsü kayıt noktası),
  - `controllers/sistem_entegrasyon.py` ve `controllers/danisma_entegrasyon.py` (Qt'siz mantık),
  - var olan ekranlar: `dialogs/adestim_tools.py`, `dialogs/manual_fire_mission.py`,
    `dialogs/tactical_map_popup.py`, `dialogs/comparison.py`, `dialogs/prioritization.py`,
    `dialogs/offline_map_settings.py`, `dialogs/hedefleme_cevrimi.py`, `dialogs/danisma_hesaplari.py`.
  **Kök dizin döngüye AÇIKTIR (17 Eyl 2026 kullanıcı kararı):** `main_qt.py`, `adk.py` gibi kök
  dosyalar tüketici olabilir. Çekirdek kök modüle (`.tur-kapilar.json` → `cekirdek`) dokunan faz,
  işlerinde commit gövdesine `Cekirdek-Degisiklik: <FAZ_ID> — <gerekçe>` yazdırır ve kabulüne
  altın plan regresyonunu koyar. Mümkünse kayıt noktaları tercih edilir; çekirdek dokunuşu en
  küçük tutulur.
- **Kökte yeni modül açılmaz; `dialogs/` altında yeni ekran dosyası açılmaz.** Yeni ürün
  yüzeyi yazılı onay ister; öyle bir aday `## Karar önerisi` maddesidir.
- **Atış çözümüne dokunan faz "doktrin onayı gerekir" diye işaretlenir.** Atış elemanı,
  yan/yükseliş, menzil, tapa, mühimmat seçimi, tahsis önceliği, ateş yasağı/FSCM kararı
  üreten ya da değiştiren her aday — özellikle F06–F14 balistik/tanzim motorları,
  `nato_metcm_parser`, `wta_optimizasyon`, `carver_analiz_motoru`, `bda_hasar_degerlendirici`,
  `pgm_gudum_modeli`, `cnra_dispersiyon`, `karsi_batarya_radari`, `dinamik_fscm_motoru`,
  `maxord_hava_ayristirma`, `dialogs/btsb_rapor_dialog.py`, `domain_models`, `normalizer` —
  faz OLAMAZ; `## Karar önerisi` olur ve seçeneklerini yazar. Bu kararı insan verir.
- **Ağ ve YZ:** `haritalama.py` (uzak karo sunucusuna hedef konumu sızdırıyor),
  `taktik_brifing_ai.py` + `ollama_service.py` (askerî karar sisteminde YZ — "YZ önerir,
  insan onaylar") için faz yazılmaz; karar önerisi yazılır.
- **Kabul biçimi:** `PYTHONHASHSEED=0 QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest -q
  tests/unit/test_<ad>.py` → ≥N passed, 0 failed. Yeni kod açan ya da modül bağlayan faz
  kabule şunu da ekler: `venv/bin/python scripts/bagsiz_modul_olc.py` → çıkış 0 ve bağlanan
  modül listeden düşmüş. Kabul testi TÜKETİCİ YOLDAN geçer (menü eylemi tetiklenir,
  controller fonksiyonu çağrılır); yalnız modülü doğrudan çağıran test yetmez. Her faz bir
  "kasten bozma" adımı taşır: bağlantı satırı silinince hangi test kırmızı olur.
- **Kilitler eleme sebebidir:** Kilit 1 (`doktrin_sabitleri.py` MD5
  `cae2326fb3b024783946d118da29cc25`) ve Kilit 2 (`tests/fixtures/golden_excel_helpers.py` +
  7 `golden_plan_*.xlsx`) değiştiren aday elenir. Atış çözümüne değen her kabulde altın plan
  regresyonu koşar: `venv/bin/python -m pytest -q tests/regression` → 0 failed.
- **Bağlanmış modüller için faz yazma:** `doktrin_sozlugu`, `ssot_butunluk`, `denetim_izi`,
  `dialogs/engagement_results.py` ve D sınıfı 25 modül 17 Eyl 2026'da danışma katmanına bağlandı
  (`BAGSIZ_MODUL_KARARLARI.md`). Bağsız borç kaydı `.tur-kapilar.json` → `bagsiz.bilinen`'dedir;
  bağlanan modülün satırı SİLİNİR (serbest), satır eklemek insan kararıdır.
- **SSOT dosyaları** (`veritabani.xlsx`, `cnra.xlsx`, `dron_sistemi.db`) testlerde yalnız
  `tmp_path` kopyasıyla kullanılır; PROJEA'de CI yoktur, kapı katmanı kanca + pytest'tir.
