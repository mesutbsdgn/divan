### E. 17 Eyl 2026 — Gözetimsiz Uygulayıcı Dersleri (dört proje · bir hafta · ölçüldü)

Hepsi testler YEŞİLKEN yaşandı; her birinin karşılığı bir KAPIDIR (§1g), kural değil.

**E1 — Bayat kopya üzerine yazma.** Ajan önceki turun hafızasındaki dosyayı yazdı; başka fazın
modeli, onay mantığı, iki CI adımı sessizce silindi. → ezilme hükmü (kanca + tur sonu + CI).
**E2 — Bağlanmamış kütüphane.** Araştırma fazları modül + kendi birim testi olarak yazıldı, hiçbir
uca bağlanmadı, "bitti" işaretlendi; bir projede 76, birinde 39 modül. → araştırma kapısında
bağlantı zorunlu (varsayılan), inceleyici §1b/3, bağsız hükmü, süreli borç.
**E3 — Beyanla kapıyı susturma.** Muafiyet satırı gerekçesine bakılmadan kabul ediliyordu; konuya
kurbanın faz numarasını eklemek de muafiyet veriyordu; ajan talimatı (GEMINI.md) beyan yazmayı
bizzat öğretiyordu. → beyan kırmızı bayrak: dosya + dayanak, gözetimsizde geçersiz, tek faz kuralı,
`⚑` defteri; ajan talimatlarından "beyan yaz" cümlesi kaldırıldı.
**E4 — Süresiz borç.** "Liste yalnız küçülür" yeni borcu durdurdu, eskisini sonsuza dek beklemeye
bıraktı. → her borç satırı faz + son tarih; tarih geçince kırmızı; uzatma kapı ayarıdır.
**E5 — Kapıyı gevşetme.** En ucuz çıkış listenin ya da ayarın kendisidir. → kapı dosyaları beyansız
değişemez; gözetimsizde hiç değişemez; araştırma bunları faz olarak yazamaz (karar önerisi).
**E6 — Göç dışı canlı DDL ve elle kanıt.** Bir kolon canlıya elle eklendi, yayın düştü; bir damga
dosyası elle yazıldı. → inceleyici §1b/5–6; kanıt olay kaydından okunur, dosyadan değil.
**E7 — Abartılı rapor.** Denetim raporu "CI durduracak" dedi (CI yoktu), bağlanmamış modüldeki
gizli hatayı "sahada ters yöne ateş" diye yazdı. → rapor iddiası ölçümle eşleşmezse iddia düzeltilir;
"temiz ve stabil" sayısız yazılmaz.
**E9 — "Kapı yazıldı" ≠ "kapı çağrılıyor".** Ölçüldü 17 Eyl gece (PROJEA): bir ağ politikası
kapısı yazılmış, testi yeşil, fazı `[x]` idi; ama hiçbir çağrı yerinde kullanılmıyordu ve
envanter testi yalnız `import requests` saydığı için boşluk görünmüyordu. → Kapı fazının kabul
satırı, kapının ÇAĞRILDIĞINI ölçer (çağrı yerini kaldır → test kırmızı). Bağsız modül
nöbetçisi bunu modül düzeyinde yakalar; fonksiyon düzeyinde kabul kapısı yazmak fazın işidir.

**E8 — Onaysız koşum.** Denetim ajanı izin sormadan koştu ve izinli yolların dışındaki kök dosyaları
elle ekledi. → kapılar izin kipinden bağımsız çalışır; `Cekirdek-Degisiklik:` beyanı görünür kılar.
**E10 — Köprü dışı koşum ve kendi kendine onay.** Ölçüldü 17–18 Eyl (PROJEC): elle koşturulan
Gemini (bekle.sh, TUR_COMMIT=0) Tur171–Tur270 arasında köprü dosyalarını ve DONGU_GUNLUGU'nu hiç
güncellemedi, 241 dosya commit'siz birikti, F212'yi defterde kendisi `[x]` yaptı ve raporuna
"İNCELEYİCİ ONAYI … KABUL" yazdı. `.tur-faz-sonuc` koruması defterin DOĞRUDAN düzenlenmesini
kapsamıyordu; mühür kapısı da `pytest tests/…` biçimli kabulleri tanımadığı için ölçmeden
geçerdi. → `TUR_DEFTER_KORUMA=1` (uygulayıcı defteri değiştirirse sürücü geri alır, kopyayı
`reports/defter-ihlali-TurN.md`'ye koyar) · `TUR_MUHUR_KABUL_DESENI="pytest"` · yerel ölçüm
`scripts/muhur-olcum-yerel.sh` (HEAD'in geçici worktree'si + `TUR_MUHUR_TAM_PAKET_KOMUTU` ile tam
paket) · `TUR_COMMIT=1`. Paket düzeni: bir komut = 10 faz → `divan dongu faz PROJE 10`. Açık kalan:
`divan dongu harita PROJE isaretle` hâlâ mühürsüz tik atabilir (insan aracı; döngü kullanmaz).
**5.34.0 daraltması (19 Eyl, PROJEC Tur291):** tam geri alma, aynı pencerede insanı yöneten
oturumun yazdığı kullanıcı kararı notunu sildi — koruma yazanı ayırt edemez. Artık yalnız TİK
geri alınır (`scripts/defter-tik-koru.py`: başlık işareti + yeni `- bitti:` satırı); notlar
serbest. Yardımcı çalışamazsa güvenli taraf tam geri almadır. Yine de kural: koşu sürerken
deftere yazma, kararları turlar arasında yaz.
**5.35.0 — her tur tam paket (19 Eyl, PROJEC F06):** tam paket yalnız "bitti" kararında ölçülüyordu;
"devam" turları beyansız iki skip ekledi, 3 test birkaç tur kırmızı kaldı, fark eden push kancası oldu.
`TUR_MUHUR_HER_TUR_TAM_PAKET=1` → mühür kapısı her tur sonunda HEAD'i ölçer (aynı HEAD bir kez);
kırmızıysa ACIK_SORUNLAR'a en üst öncelik yazar, art arda `TUR_MUHUR_KIRMIZI_DUR` (2) tur kırmızıysa
`.tur-DUR` koyar. Şimdilik yalnız `scripts/muhur-olcum-yerel.sh` kullanan profillerde (PROJEC).
**E11 — OpenClaw gateway'i yeniden başlatmak koşuları öldürür (19 Eyl, ölçüldü).** Gözcü ve paket
nöbetçileri `openclaw cron` işi olarak gateway'in launchd görevi içinde yaşar; plist'te
`AbandonProcessGroup` yok, `openclaw gateway restart` görevin süreç grubunu kapatır. 19:00'daki
yeniden başlatma (EDGAR_USER_AGENT için) PROJEF koşusunu Tur344'ün ölçüm aşamasında iz bırakmadan
kesti — günlükte kapanış satırı yok, `.paket-basladi` kilidi bayat kaldı. "Uçuşta ajan çağrısı yok"
yetmez. → Yeniden başlatmadan önce: `pgrep -fl 'tur-dongu|paket-nobetci|tur_olcum'` BOŞ olmalı ve
`openclaw cron list`'teki paket gözcüleri durdurulmalı. Gateway ortamı `~/.config/openclaw/gateway.env`
(ya da `~/.openclaw/.env`) ile verilir; açılışta yüklenir, mevcut değeri ezmez.

---

