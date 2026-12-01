Bu not 22 Eyl 2026'da, PROJEG için ilk yol haritası defteri kurulurken yazıldı. O gün ekibin
canlı ürün denetimi (B01–B31) ve kod doğrulaması, ürünün en büyük sorununun yeni özellik eksikliği
değil **ekrandaki paraların yanlış türde ve yanlış tabanda gösterilmesi** olduğunu ölçtü. Defter bu
yüzden bir "güven sürümü" defteridir. Aşağıdakiler bu projede kilittir.

- **Defter:** `docs/YOL_HARITASI.md` (PROJEG deposu). PROJEF defterinden ayrıdır; F numaraları
  çakışsa da aynı iş değildir. `docs/YOL_HARITASI.TASINDI*.md` PROJEF'in eski defteridir, okuma.
- **Kod:** koşu boyunca Mac tek yazar, dal `tur/optivoapp-guven`; sunucudaki `/opt/optivo` ve canlı
  sistem dokunulmaz. `dosyalar:` yolları depo köküne göredir: `backend/services/...`,
  `backend/api/v1/...`, `backend/core/...`, `frontend/app/(dashboard)/<sayfa>/page.tsx`,
  `frontend/components/...`, `frontend/lib/...`, `tools/...`.
- **Tüketici = var olan dosya.** Yeni kod aynı fazda şunlardan birine bağlanır ve o dosya
  `(değiştirilir)` diye yazılır: uç `backend/api/v1/<alan>.py` · servis `backend/services/<alan>.py` ·
  ekran `frontend/app/(dashboard)/<sayfa>/page.tsx` · araç `tools/*.py|*.sh`.
- **Yeni uç dosyası, yeni ekran sayfası, yeni dış servis açılmaz.** Böyle bir aday faz değil
  `## Karar önerisi` maddesidir (Kilit 17).
- **Kabul biçimi:** `bash tools/test_kos.sh tests/test_<ad>.py` → ≥N passed, 0 failed. Yol `tests/...`
  olur (kök `backend`; koşucu CI `eval.yml`deki `docker run --rm ... optivo-backend -m pytest` çağrısının
  aynısıdır: bellek içi SQLite, `APP_ENV=test`). Ön yüz: `cd frontend && npm run test:unit -- <ad>`;
  uçtan uca: `cd frontend && npx playwright test e2e/<ad>.spec.ts`. Ekranda görünen bir şeyi değiştiren
  fazın kabulü ayrıca yayın sonrası canlı tarayıcı ölçümü içerir (Kilit 13).
- **Güven sürümü süresince eksen önceliği:** `guvenlik` · `islemsel` (stok, olay tekrarı, aksiyon
  durumu) · `islevsellik` yalnız doğruluk için (para türü, vergi tabanı, ölçüm) · `sahadan` (Trendyol,
  Shopify, Stripe sürüm notları ve olay raporları). Yeni kullanıcı özelliği öneren `islevsellik` adayı
  pilot engelini kaldırdığını kanıtta göstermiyorsa yazılmaz.
- **Para kilitleri (Kilit 4–6):** tahmin "doğrulanmış/ölçülmüş" olamaz; bilinmeyen 0 değildir; KDV dahil
  ve hariç aynı hesapta karışmaz. Bunlardan birini gevşeten aday kilit ihlalidir.
- **Dış sisteme yazma:** POS'a yazma kapalı; kanala yazma `allow_live_write` ile ve sunucuda zorunlu.
  Canlı yazmayı açan, genişleten ya da varsayılanını değiştiren aday faz değildir (KÖ6).
- **Yapay zekâ veri akışı (Kilit 7):** dış model sağlayıcısını varsayılan ya da ilk tercih yapan,
  ticari veriyi maskesiz dışarı gönderen aday kilit ihlalidir. Model çıktısı güvenilmeyen girdidir.
- **Eşik koda gömülmez (Kilit 18):** yeni eşik/süre firma ayarına (`backend/services/runtime_service.py`,
  izinli anahtar listesi F07) girer ve testle okunur.
- **Şema yalnız alembic göçüyle** (Kilit 8); göç içeren aday `- not:` satırında bunu yazar. Göçsüz
  çözüm varsa (firma ayarı, mevcut kolon) önce o önerilir.
- **İzinli yollar dışındaki dosyalar** (`docker-compose.prod.yml`, `deploy/`, `.gitea/`) yalnız
  `- not: şerit G` ile ve gözetimli oturumda değişir. Kapı dosyasına dokunan aday `- karar:` satırı taşır.
- **Ortak dosyalar (Kilit 16):** `deploy/caddy/Caddyfile` ve `deploy/backup/optivo_backup_all.sh`
  PROJEF ile ortaktır; aday yalnız PROJEG bloğunu değiştirir ve bunu `not:` satırında yazar.
- **Kanıt dili:** test işletmesinin adı, ürün adları, kişi adları, müşteri verisi ve sır değerleri hiçbir
  çıktıya yazılmaz; yalnız sayım/toplam ve dosya:satır. Ortam değişkenleri için yalnız `VAR/YOK`.
- **Bilinen, karara bağlı işler faz yapılmaz:** perakende dışı YZ ekranlarının kaldırılması (KÖ2),
  git geçmişinin yeniden yazılması (KÖ3), fiyat ve tahsilat (KÖ4), ziyaretçi sayfası (KÖ7), menü
  yeniden yapılandırması (KÖ8), gider entegrasyonu (KÖ11).
