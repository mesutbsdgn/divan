## 1h. GitHub Kipi — Döngü Mac'te Koşar, İşini GitHub Düzeninde Yapar (5.36.0)

**Niçin:** PROJEH projeleri GitHub merkezli (kullanıcı + the assistant + bulut Claude/Codex, `main` onaysız,
PROJEG'te `main` = 5 dk içinde canlı). Tek uzun dalda biriken tur işi hem ekipten görünmüyordu hem
de birleşince hepsi birden canlıya çıkıyordu. Döngünün kendisi Mac'te kalır (DeepSeek/Codex/OpenClaw
orada); değişen, işin GitHub'a nasıl aktığıdır. **Kip kapalıyken (varsayılan) hiçbir davranış değişmez.**

| Adım | Ne olur | Nerede |
|---|---|---|
| Tur başı | Güncel `main`'den faz dalı: `tur/<issue-no>-<faz>` (başlığında faz geçen Issue yoksa `tur/<faz>`). Aynı faz sürüyorsa aynı dal; `main` ilerlediyse içeri alınır, çakışırsa **durur**. Önceki faz dalı birleşmemişse **durur** (yeni faz onun işini göremez). | `tur-github.sh dal` |
| Mühür ölçümü | Dal GitHub'a itilir, PR açılır (`Closes #N`), PR'daki GitHub test koşusu beklenir; günlükten pytest özeti okunup mühür kapısına verilir. Kırmızı iş (izin listesinde değilse) = hata. Kabul dosyası ağaçta yoksa = hata. Aynı commit ikinci kez beklenmez (`.tur-github-olcum`). | `TUR_MUHUR_OLCUM_KOMUTU="… tur-github.sh olc"` |
| Faz mühürlendi | `TUR_GITHUB_BIRLESTIR=otomatik`: PR birleştirilir, Issue kapanır, sonraki tur yeni `main`'den yeni dal açar. `=bekle`: PR'a not düşer, döngü durur. **Birleştirme ancak bu dalın kodunu içeren YEŞİL bir ölçümle olur**; yoksa yeniden ölçer, kırmızıysa birleştirmez. | `tur-github.sh birlestir` |
| Tur sonu | Tur özeti "Tur günlüğü — PROJE" Issue'suna ve faz Issue'suna yorum olarak düşer. | `tur-github.sh ozet` |
| Her tur başı | "Tur kontrol — PROJE" Issue'sundaki yeni `/tur` komutları okunur (yalnız `TUR_GITHUB_YETKILI`). | `tur-github.sh komut` |

**GitHub'dan yönetim** ("Tur kontrol — PROJE" Issue'suna yorum):
`/tur durum` · `/tur dur` (bu turun sonunda temiz durur) · `/tur sonraki` · `/tur baslat [N]` (N fazlık paket;
**yalnız Mac'te bekçi açıkken**: `divan dongu github PROJE bekci --arka`, 5 dk'da bir okur).

**Kurulum:** `divan dongu github PROJE kur` → etiket + iki Issue açar, profile eklenecek satırları basar:
```bash
TUR_GITHUB=1
TUR_GITHUB_UZAK=github                 # GitHub'ı gösteren git uzağı
TUR_GITHUB_BIRLESTIR=otomatik          # otomatik | bekle
TUR_GITHUB_IZINLI_KIRMIZI="Ön yüz — kalite (copy:check + eslint)"   # birleştirmeyi durdurmayan iş adları (| ile)
TUR_MUHUR_OLCUM_KOMUTU="bash $HOME/.agents/skills/divan/modlar/dongu/scripts/tur-github.sh olc"
TUR_MUHUR_TAM_PAKET_DOSYASI="reports/olcum_github.md"
```

**Ölçülmüş tuzaklar (24 Eyl 2026 sınav deposunda):**
- GitHub **arama dizini** yeni Issue'yu dakikalarca görmez: `gh issue list --search/--label` ile arayan
  kod her çağrıda "yok" sanıp **aynı Issue'yu tekrar açtı** (#4 #5 #6). Issue araması REST listesiyle,
  özel Issue'lar yerel önbellekle (`.tur-github-issue-*`) yapılır.
- Önbellekte `" 0 "` aramak kırmızı satırdaki `0 error`'u yeşil sandı ve **kırmızı PR birleşti**. Durum
  alanı konumuyla okunur; birleştirme yalnız bu dalın kodunu içeren yeşil ölçümle olur.
- macOS'ta GNU `timeout` yok → `perl alarm`.
- Kabul yolları pytest köküne göredir (`tests/x.py` aslında `backend/tests/x.py`): varlık denetimi
  önce olduğu gibi, sonra `TUR_GITHUB_TEST_KOK` (varsayılan `backend`) altında arar. Kökte arayan ilk
  sürüm gerçek projelerde her fazı "kabul dosyası yok" diye kırmızıya düşürürdü.
- Projenin tur sonu kapısı sunucuda tam paket koşuyorsa GitHub kipinde gereksizdir: PROJEF'te
  `TUR_KAPI_TUR_SONU='TUR_OLCUM_SUNUCU=0 bash tools/tur_olcum_paketi.sh'` (yerel kapılar kalır).
- Paket sonu kontrolünde koşunun GENEL sonucuna bakma: izin verilen kırmızı iş (eslint) onu "failure"
  yapar. İşleri tek tek değerlendir (PROJEG profili `TUR_PAKET_KONTROL`).

**Sınanan yollar:** dal açma (Issue'lu/Issue'suz) · ölçüm + PR + `Closes #N` · mühür ✓ (önbellekten) ·
otomatik birleştirme + Issue kapanması · özet · `/tur durum|dur|<bilinmeyen>` + tekrar işlememe ·
kırmızıda mühür `devam` · kırmızıda birleştirme reddi · düzeltince yeniden ölçüp birleştirme.

**GitHub sohbetinde (claude.ai/code):** proje depolarında `.claude/skills/tur-github/SKILL.md` bulunur;
bulut oturumu tur durumunu okur, `/tur` komutlarını Issue'ya yazar ve elle kipte sıradaki tur promptunu
üretir (döngüyü kendisi koşturamaz — ajan CLI'leri Mac'te). Kaynak: `resources/tur-github-SKILL.md`.

