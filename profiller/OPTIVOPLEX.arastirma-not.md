Bu not 17 Eyl 2026 denetiminden sonra yazıldı. O gün döngünün F150–F232 arasında yazdığı
76 modülün hiçbiri ürüne bağlı değildi; 59'u silindi, 5'i bağlandı, 8'i yeniden faz oldu.
Aşağıdakiler bu projede kilittir.

- **Kod Mac'te** (`~/Documents/projects/PROJEF/Kaynak-Kod`, dal `tur/deepseek-15faz`).
  18 Eyl 2026 kullanıcı kararı: bu koşu boyunca Mac TEK YAZARDIR, sunucuya (`/opt/projef`)
  dokunulmaz, koşu sonunda ileri-sarma ile hizalanır. `dosyalar:` yolları depo köküne göredir:
  `backend/kernel/...`, `backend/packs/...`, `frontend/...`, `tools/...`.
- **Tüketici = var olan dosya.** Yeni kod şunlardan birine AYNI fazda bağlanır ve o dosya
  `(değiştirilir)` diye yazılır:
  - uç: `backend/kernel/<alan>/routes.py` (ai, audit, bildirim, decision, depo, eposta, gorev,
    identity, pilot, platform, saha, tenant);
  - ara katman: `backend/main.py`;
  - gece işi / ölçüm aracı: `tools/*.py` ya da `tools/*.sh`;
  - ekran: `frontend/app/(dashboard)/<sayfa>/page.tsx` ya da `frontend/components/...`.
- **Yeni uç dosyası ya da yeni ekran sayfası açılmaz.** Yeni ürün yüzeyi yazılı onay
  ister (CLAUDE.md §4); öyle bir aday faz değil, `## Karar önerisi` maddesidir.
- **Kabul biçimi:** `bash tools/test_kos.sh tests/test_<ad>.py` → ≥N passed, 0 failed.
  Yol `tests/...` olur (koşucu `backend`'i kök yapar). Yeni modül açan faz kabule şunu da
  ekler: `python3 tools/bagsiz_modul_olc.py` → yeni bağsız 0. Kabul testi tüketici yoldan
  geçer: uç için `TestClient` isteği, iş için işin kendisi, araç için aracın çıktısı.
- **Borç önce gelir.** Kanıt §3b'deki bağsız modül listesi yol haritası borcudur. Oradaki bir
  modülü bağlayan aday, yeni modül açan adaydan önce yazılır. Listedeki bir modülün işini
  yeni bir modülle yeniden yazma — çakışmadır.
- **Kullanıcı kararları (EK C, K-kararları) değişmez:**
  - K3: kimse başkası adına imza atamaz. Vekâlet yalnız yokluk kaydı ve görünürlüktür (F114
    böyle kapandı); vekaleten imza yolu açan aday kilit ihlalidir.
  - K3-d: NS2 konsantrasyon eşikleri `plex_policy`'dedir (uyarı %60, blok %70).
  - K13: sır halkası `SECRET_KEY` + `SECRET_KEY_ONCEKI`'dir, rotasyonu `tools/sir_rotasyonu.py`
    yapar; ikinci bir anahtar düzeni önerme.
  - Finans/GM onayı, GPU alımı, sözleşme ve dış anahtar isteyen iş ajanın kararı değildir.
- **Eşik koda gömülmez** (Kilit 4): yeni eşik `backend/kernel/config/policy.py` kataloğuna
  girer ve `tests/test_politika_kapsami.py` ile okuyucusu kanıtlanır.
- **Yeni sayaç tablosu yok** (Kilit 5), **canlı DB'ye elle DDL yok** (Kilit 17): şema
  yalnız alembic göçüyle değişir.
