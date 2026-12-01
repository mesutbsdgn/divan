## PROJED — proje notu (bağlayıcı · 18 Eyl 2026)

**1. Önermeden önce KODA BAK — zaten yapılmış işi faz yazma.** Bu projede ölçüldü:
F59–F65'in yedisi, yetenekleri başka modüllerde zaten var olduğu için iptal edildi; F96'nın
davranışı (`history.replaceState` ile token temizliği) phase18'den beri vardı ve faz yalnız bir
kilit testine dönüştü. Her aday için `rg`/`grep` ile depoyu tara; benzer yetenek varsa aday
"yeni yetenek" değil "bağlama/sertleştirme/test kilidi" olarak yazılır ya da hiç yazılmaz.

**2. Genel başlıklar (kullanıcı talebi):** güvenlik, işleyiş (operasyon/dayanıklılık),
veri/ölçüm doğruluğu, test/CI kalitesi, erişilebilirlik/UX (arayüz KİLİDİ: `static/` yalnız
ileri yönde; eski tasarıma dönüş önerilemez), dokümantasyon dürüstlüğü.

**3. Bilinen açık konular (aday olabilir, kanıtı depoda):**
- `core/mitre.py::build_coverage_map` ve `core/rfc3161_anchor.py` ürün tarafından çağrılmıyor
  (fonksiyon düzeyinde bağsız); 63 süreli bağsız borç satırı `.tur-kapilar.json`'da.
- `create_app(db_path=":memory:")` kampanya uçlarında 500 veriyor: her `sqlite3.connect(":memory:")`
  yeni boş veritabanı açıyor (koşu öncesi kodda da aynı; yalnız testlerde görünür).
- `/api/system/integrity` kitap sayacı okunamazsa `0` + `ok:true` döndürüyor (dürüst sinyal değil).
- Bekleyen fazlar F106–F114 zaten defterde — onları TEKRARLAMA.

**4. Yazılamaz (karar önerisi olarak bırak):** `main`'e birleştirme, `origin`'e push, CI'ı
açma/kapama, kapı kiti ayarları (`.tur-kapilar.json` eşikleri, `.githooks/`), borç son
tarihi uzatma. Bunlar insan kararıdır.

**5. Kapı biçimi:** kabul komutu depo sanal ortamıyla yazılır (`.venv/bin/python -m pytest …`);
bağlama fazının kabulü ÇAĞRI YERİNİ ölçer (çağrıyı kaldır → test kırmızı). Bağlanan modülün
`bagsiz.bilinen` satırı aynı fazda silinir (kit kuralınca serbest).

**6. Araştırma modeli (ölçüldü 19 Eyl 2026):** araştırma AĞIR iştir; tek güvenilir
web-araştırmacı Claude/Sonnet'tir (40 faz ≈ $35 Claude kotası, ölçüldü). GLM bulut
oturum kotası bu yükte "session usage limit" veriyor; Antigravity araştırmacı adaptörü
yok. Bir Gemini/Antigravity oturumu `tur arastir` KOŞABİLİR ama araştırma LLM'i yine
profil modelidir (Sonnet) — orkestratör ≠ araştırma modeli. `tur arastir` başında model
bannerı + Claude kota uyarısı basar; sessiz kota harcaması bu turda kapatıldı.
