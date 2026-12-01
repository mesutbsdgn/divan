# SKILL.md bölme haritası — 5.43.2

Kaynak: `SKILL.md.yedek-20261018-bolme` (5.43.1), **66690 bayt / 952 satır**.
Yeni çekirdek: **19938 bayt / 292 satır**.
Taşınan özgün metin: **57259 bayt**; çekirdekte kalan özgün metin: **9431 bayt**.
Yeni özet/indeks farkı: **10507 bayt**.
Tam geri kurulum: `66690 = 9431 + 57259`.
Çekirdek + taşınanlar = özgün dosya + yeni özet/indeks farkı.

§5'in TAMAMI, Blok A açıklamaları ve ayraç örnekleri çekirdekte aynıdır; kısa özeti ve
şablon işaretçisi de vardır. Bu koruma çekirdekte kalan en uzun ayrıntı bölümüdür.
Frontmatter ve `resources/prompt_template.md` değişmedi.

## Eski bütün `##` başlıkları → yeni konum

Kod çitindeki örnek başlık dahildir. Konumlar özetlere değil özgün TAM metne gider.
Kaynaklardaki göreli yollar metni değiştirmemek için korunmuştur;
`resources/…` ve `scripts/…` yolları skill köküne göredir.

| Eski satır | Eski başlık (tam metin) | Yeni özgün metin konumu |
|---:|---|---|
| 61 | ## Nasıl çağrılır | `resources/cagri_ve_kurulum.md:46` |
| 165 | ## 0. Mimari Roller & Araçtan Bağımsızlık (Tool-Agnostic Topology) | `resources/roller_ve_adaptorler.md:1` |
| 193 | ## 0b. Ortak Skill — Hangi Uygulama Hangi Rolü Üstlenebilir | `resources/roller_ve_adaptorler.md:29` |
| 266 | ## 1. Dosya Tabanlı Köprü (File-Based IPC) & Çakışmasız Adlandırma Standardı | `resources/dosya_koprusu.md:1` |
| 308 | ## 1b. Yol Haritası — Sürecin Tek Gerçek Kaynağı (Süreklilik Defteri) | `resources/yol_haritasi.md:1` |
| 351 | ## [ ] F01 · X.509 sertifika güven zinciri | `resources/yol_haritasi.md:44` |
| 425 | ## 1b+. Yol Haritasını Araştırmayla Genişletme — `divan dongu arastir` | `resources/arastirma_akisi.md:1` |
| 529 | ## 1c. Sağlık Denetimi — Koşmadan Önce Bak | `resources/saglik_denetimi.md:1` |
| 592 | ## 1d. Proje Kartı — Projenin İçinde Duran Kullanım Kılavuzu | `resources/proje_karti.md:1` |
| 628 | ## 1e. Nöbetçi — Gözetimsiz Koşuda Döngüyü Ayakta Tutar | `SKILL.md:113` |
| 633 | ## 1f. Model Kombinasyonu — Hangi Rol Hangi Modelde | `resources/model_kombinasyonu.md:1` |
| 702 | ## 1g. Kapı Kiti — Ezilme · Bağsız Modül · Beyan · Kilit (5.29.0) | `SKILL.md:124` |
| 707 | ## 1h. GitHub Kipi — Döngü Mac'te Koşar, İşini GitHub Düzeninde Yapar (5.36.0) | `SKILL.md:129` |
| 712 | ## 2. Kademeli Yükleme (Progressive Disclosure) Mimarisi | `resources/kademeli_yukleme.md:1` |
| 729 | ## 3. Proje Profili & Bağlam Bütçesi | `resources/proje_profili.md:1` |
| 751 | ## 4. Rapor İncelemesi & Durum Sıkıştırma (Compaction) | `resources/rapor_incelemesi.md:1` |
| 767 | ## 5. Prompt Anatomisi (Prompt Caching & Prefix Freeze Sırası) | `SKILL.md:153` |
| 837 | ## 6. Kalıcı Kurallar (Gerçek Hatalardan ve Kota Patlamalarından Kazanıldı) | `resources/kalici_kurallar.md:1` |
| 930 | ## 7. Ton ve Biçim | `SKILL.md:270` |

## Kayıpsız aralık dökümü

Her özgün aralık bir hedefte aynen ve tek kez bulunur. Yeni kaynak dosyalarının
TAMAMI özgün parçadır; önsöz, özet veya satırsonu dönüşümü eklenmemiştir.

| Eski satır aralığı | Yeni konum | Bayt eski / yeni | Satır eski / yeni |
|---:|---|---:|---:|
| 1–15 | `SKILL.md:1` | 999 / 999 | 15 / 15 |
| 16–164 | `resources/cagri_ve_kurulum.md:1` | 9800 / 9800 | 149 / 149 |
| 165–265 | `resources/roller_ve_adaptorler.md:1` | 6277 / 6277 | 101 / 101 |
| 266–307 | `resources/dosya_koprusu.md:1` | 3231 / 3231 | 42 / 42 |
| 308–424 | `resources/yol_haritasi.md:1` | 5777 / 5777 | 117 / 117 |
| 425–528 | `resources/arastirma_akisi.md:1` | 6110 / 6110 | 104 / 104 |
| 529–591 | `resources/saglik_denetimi.md:1` | 3675 / 3675 | 63 / 63 |
| 592–627 | `resources/proje_karti.md:1` | 1850 / 1850 | 36 / 36 |
| 628–632 | `SKILL.md:113` | 286 / 286 | 5 / 5 |
| 633–701 | `resources/model_kombinasyonu.md:1` | 3910 / 3910 | 69 / 69 |
| 702–711 | `SKILL.md:124` | 555 / 555 | 10 / 10 |
| 712–728 | `resources/kademeli_yukleme.md:1` | 1392 / 1392 | 17 / 17 |
| 729–750 | `resources/proje_profili.md:1` | 1688 / 1688 | 22 / 22 |
| 751–766 | `resources/rapor_incelemesi.md:1` | 1741 / 1741 | 16 / 16 |
| 767–836 | `SKILL.md:153` | 6015 / 6015 | 70 / 70 |
| 837–929 | `resources/kalici_kurallar.md:1` | 11808 / 11808 | 93 / 93 |
| 930–952 | `SKILL.md:270` | 1576 / 1576 | 23 / 23 |

Kaynak SHA-256: `f2caec30d86de1449974e5e122e3edca930f67e9541c2866101411281f705873`.
Şablon SHA-256 (önce/sonra): `bf4cfbe4d27823f5240349145e03da8015a5eb9500b259e6ab5ca37d3b214811`.

## Bağımlılıklar ve doğrulama

Başlamadan `grep -rn "SKILL.md"`, ardından etkin kod/kaynaklarda daraltılmış tarama yapıldı.
`scripts/tur-doktor.sh:763–767` yalnız frontmatter `name:` alanını okur;
`scripts/tur-sinav.sh:497` taşınmış kurulum testine SKILL.md'yi kopyalar.
`scripts/tur-kart.py:138,144,216` yalnız dosya yolu verir. `kapilar/kapsam_test.py`
içinde SKILL.md bağımlılığı yoktur. Bu dört dosya değiştirilmedi;
`işaretçi hizasız` çıktı biçimine dokunulmadı. §3/§5/§6 başlıkları çekirdekte durur.

Tekrar doğrulama: `python3 -I scripts/skill-bolme-dogrula.py`.

## Ölçülen sonuçlar — 18 Ekim 2026

Ana sınav, tek koşu (ham çıktı: `.rapor-gecici/skill-bolme/sinav.log`):

```text
bash scripts/tur-sinav.sh 2>&1 | grep -E "✗|^SONUÇ"
SONUÇ: 74 geçti · 0 kaldı
Çıkış kodları (sınav/tee/grep): 0 0 0
```

Çıktıyı kaydetmek için boruya `tee` eklendi; gerçek sınav çıkışı `PIPESTATUS[0]`
ile ayrıca alındı. `TUR_SINAV_TUT=1` ve skill altındaki `TMPDIR` kullanıldı;
sınavın geçici alanı silinmedi. Git işlemleri yalnız sınavın sahte proje fikstürlerindedir;
asıl depoda commit/push yapılmadı.

Kapsam (ham çıktı: `.rapor-gecici/skill-bolme/kapsam.log`):

```text
python3 -I kapilar/kapsam_test.py | tail -1
LUNA TEST: 40/40
Çıkış kodları (kapsam/tee/tail): 0 0 0
```

Doktor, çıkış kodu 0 (tam çıktı: `.rapor-gecici/skill-bolme/doktor.log`):

```text
bin/tur doktor --ozet
```

```text
══════════════════════════════════════════════════════════════════════════

proje özeti
  proje         durum        hata  uyarı
  PROJEA          ⚠ uyarı         0      2
  PROJEI     · kilitli       0      0
  PROJEJ        · kurulmamış    0      0
  PROJEK     · kilitli       0      0
  PROJEN         · kurulmamış    0      0
  PROJEB         ↻ onarılabilir    0      2
  PROJEL       · kurulmamış    0      0
  PROJEG     · kilitli       0      0
  PROJEH     · kilitli       0      0
  PROJEF    · kilitli       0      0
  PROJEE       ↻ onarılabilir    0      4
  PROJED     ↻ onarılabilir    0      3
  PROJED   · kilitli       0      0
  PROJEM       · kurulmamış    0      0
  PROJEO         · kurulmamış    0      0
  PROJEC       ↻ onarılabilir    0      4
  (kurulum)     ✓ temiz         0      0

ONARILABİLİR (4) — işaretçi hizasız; `divan dongu baslat` kendiliğinden onarır:
  ↻ PROJEB: işaretçi hizasız: ACTIVE_TURN Tur21, son rapor Tur21
  ↻ PROJEE: işaretçi hizasız: ACTIVE_TURN Tur201, son rapor Tur201
  ↻ PROJED: işaretçi hizasız: ACTIVE_TURN Tur375, son rapor Tur375
  ↻ PROJEC: işaretçi hizasız: ACTIVE_TURN Tur459, son rapor Tur459


UYARI sayısı: 15 (ayrıntı için: divan dongu doktor)  ·  kurulmamış profil: 5
══════════════════════════════════════════════════════════════════════════
```

Başlangıçta da HATA yoktu; 15 uyarı ve dört onarılabilir işaretçi kaydı vardı.
Sonuç aynı kaldı; yeni HATA/uyarı yok. Dört mevcut denetim dosyası ve şablon,
başlangıç SHA-256 kayıtlarıyla aynı. Korunan `.env` ve yedeklerin boyut/mtime
metaverileri aynı. Profil dosyaları düzenlenmedi; doğrudan içerik okuması yapılmadı.
Denetim komutlarının mevcut profil yükleme davranışına müdahale edilmedi.

Ek kontroller:

```text
python3 -I scripts/skill-bolme-dogrula.py
✓ Geri kurulum: 66690 B = 9431 B çekirdekte özgün + 57259 B taşınan; 952 satır korundu
✓ Yeni çekirdek: 19938 B; yeni özet/indeks farkı: 10507 B
✓ 19/19 başlık eşlendi; §5, şablon ve Blok B ayracı aynı
SONUÇ: SKILL bölme bütünlüğü PASS

python3 -I ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py .
Skill is valid!

git diff --check -- SKILL.md VERSION ABOUT.md
(çıktı yok; hata yok)
```

İzole kopyadaki altı negatif kontrol de reddedildi: taşınan dosyaya ek bayt,
Blok A farkı, şablon ayracı farkı, eksik başlık eşlemesi, yanlış aralık bayt sayısı,
çekirdekte eksik kalıcı kural başlığı. Her bozma yalnız kopyada yapıldı ve geri alındı.
Ham çıktı: `.rapor-gecici/skill-bolme/negatif.log`.

## Değişen dosyalar ve sınırlar

Asıl değişiklikler: `SKILL.md`, `VERSION` (5.43.1 → 5.43.2), `ABOUT.md` sürüm kaydı;
yukarıdaki dökümdeki 12 yeni ayrıntı dosyası; bu harita;
`scripts/skill-bolme-dogrula.py`. Kanıtlar `.rapor-gecici/skill-bolme/` altındadır.
Mevcut kaynak/denetim kodu, gerçek profiller ve proje depoları düzenlenmedi.

Gerçek ajan oturumunda bağlam/token veya maliyet tasarrufu **doğrulanmadı**;
ölçülen küçülme dosya boyutu/satır sayısıdır. Ayrıntılar gerektiğinde işaretçiden
okunmalıdır. Kaynaklardaki eski göreli yol metinleri aynen korunduğundan, yollar
skill köküne göre çözülür. Taşınan tarihli model/fiyat ölçümleri yeniden doğrulanmadı.
