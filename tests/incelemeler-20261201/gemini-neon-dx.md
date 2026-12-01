### A) İlk 10 dakikada takılacağın yerler

1. `divan koru tek YOL` ([divan:26,52](file:///Users/USER/.agents/skills/divan/divan#L26-L55)) tek argümanla çağrıldığında [scan-one.sh:3,6](file:///Users/USER/.agents/skills/divan/modlar/koru/scan-one.sh#L3-L6) `set -uo pipefail` yüzünden `$2: unbound variable` ile çöker → `tek|one` dalını `scan-one.sh --no-llm reports "$1"` (önce `cd` yapmadan mutlak yol çözerek) sarmala.
2. `divan koru tara ./yerel-skill` ([scan.sh:11](file:///Users/USER/.agents/skills/divan/modlar/koru/scan.sh#L11)) başında `cd "$(dirname "$0")"` yaptığı için göreli yolları kaybeder, `--help` yazınca da dizin sanıp `ATLANDI` der ([scan.sh:21](file:///Users/USER/.agents/skills/divan/modlar/koru/scan.sh#L21)) → argüman yollarını `cd` öncesi `$PWD` ile mutlaklaştır ve `-h|--help` dalı ekle.
3. `divan dagit --help` ([dagit.sh:120](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L120)) yalnız satır `4,38p` basıp `-e`, `-H`, `glm|kimi|k3` ve çıkış kodlarını ([dagit.sh:39-50](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L39-L50)) keser, üstelik `stderr`'e `exit 64` döner → `-h|--help|yardim` için `stdout` + `exit 0` ve satır `5,50p` (başlık `divan dagit` adıyla) ver.
4. `divan dongu --help` ([tur:59](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur#L59)), `divan dongu surum` ([tur:203-206](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur#L203-L206)), `tur-doktor` ([tur-doktor.sh:144,933](file:///Users/USER/.agents/skills/divan/modlar/dongu/scripts/tur-doktor.sh#L144)) ve `koru` ([scan.sh:13](file:///Users/USER/.agents/skills/divan/modlar/koru/scan.sh#L13)) kaldırılmış `tur`, `tur-baslat`, `dagit.sh`, `./install.sh` komutlarını önerir → tüm yardım/hata mesajlarını `divan <mod> ...` ön ekiyle birleştir.
5. `divan doktor` ([doktor.sh:5](file:///Users/USER/.agents/skills/divan/tests/doktor.sh#L5)) `eval ... >/dev/null 2>&1` ile tüm hata ayrıntısını yutar, kurulum/symlink/PATH/ajan bağlarını ve `opencode`/`claude`/`agy`/`uv`'yi hiç denetlemez → başarısız satırda son hata satırını + düzeltme komutunu bas, `divan dongu doktor --kurulum` ve eksik CLI kontrollerini tek çatıya al.
6. `diwan loop ...` ve `diwan route ...` ([tur:72-212](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur#L72-L212), [dagit.sh:122-150](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L122-L150)) mod adından sonra İngilizce alt komutları tanımaz; [README.en.md:17-18](file:///Users/USER/.agents/skills/divan/README.en.md#L17-L18) bile yarı Türkçe (`diwan loop baslat`) ve `koru`'nun zaten var olan `scan`/`selftest` takma adlarını atlar → alt komutlara tutarlı EN eşdeğerleri ekle ve `README.en.md`'yi güncelle.
7. Yeni proje profili eklemek için CLI yok; `divan dongu liste` ([tur-baslat:37](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur-baslat#L37)) elle `cp .../ORNEK.env.sablon` önerir ve `profiller/` içinde 16 kişisel `.env` + not dosyası karışık durur → `divan dongu profil yeni|ac|kilitle|duzenle` ekle, kişisel profilleri `TUR_PROFILLER` (ör. `~/.config/divan/profiller`) altına taşı.
8. Test/sınav komutları 6 ayrı satıra ve farklı araçlara dağılmış ([README.md:38-45](file:///Users/USER/.agents/skills/divan/README.md#L38-L45), [SKILL.md:42](file:///Users/USER/.agents/skills/divan/SKILL.md#L42)) → tek giriş `divan sinav [--hizli|--tam|dagit|dongu|koru]` ekle.

---

### B) Değiştir → Kazan

| Neyi değiştir | Neden | Kazanç | Emek |
|---|---|---|---|
| [scan-one.sh:4-6](file:///Users/USER/.agents/skills/divan/modlar/koru/scan-one.sh#L4-L6) + [divan:52](file:///Users/USER/.agents/skills/divan/divan#L52) (`divan koru tek YOL`) ve [scan.sh:11](file:///Users/USER/.agents/skills/divan/modlar/koru/scan.sh#L11) göreli yollar | `tek YOL` şu an `$2: unbound variable` ile kırık; `tara ./yol` `cd` yüzünden dizini bulamıyor | Belgelenen `koru tek`/`tara` komutları ilk denemede çalışır | S |
| [dagit.sh:120](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L120) yardım akışı + [tur:59](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur#L59) + [divan:55](file:///Users/USER/.agents/skills/divan/divan#L55) | `dagit --help` satır 39-50'yi kesip `rc=64` dönüyor; `dongu --help` satır 30-31 kayık ve eski `tur` adını basıyor; `koru --help` tek satır | Tüm modlarda tutarlı, kesiksiz, `exit 0` `--help` deneyimi | S |
| [doktor.sh:1-24](file:///Users/USER/.agents/skills/divan/tests/doktor.sh#L1-L24) içine [tur-doktor.sh:779-824](file:///Users/USER/.agents/skills/divan/modlar/dongu/scripts/tur-doktor.sh#L779-L824) kurulum denetimi + `opencode`/`claude`/`agy`/`uv` + hata/çözüm çıktısı | Şu an 3 ayrı sağlık komutu var (`divan doktor`, `divan dongu doktor`, `divan dagit saglik`); `divan doktor` hata sebebini gizliyor ve `skills/(tur\|dongu\|yonlendir)` deseni `dagit`'i kaçırıyor ([doktor.sh:16](file:///Users/USER/.agents/skills/divan/tests/doktor.sh#L16)) | Tek `divan doktor [--derin\|--json]` ile gerçek arıza ve düzeltme komutu görünür | M |
| [dagit_yardim.py:420-465](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit_yardim.py#L420-L465) `saglik` işlevi | `claude`, `agy` ve `bl` hiç kontrol edilmiyor; yalnız Alibaba/OpenClaw/OpenCode/Codex var | `sonnet`/`opus`/`haiku` ve `neon`/`argon`/`hidrojen` arızaları önceden yakalanır | S |
| [divan](file:///Users/USER/.agents/skills/divan/divan) + [README.md:38-45](file:///Users/USER/.agents/skills/divan/README.md#L38-L45) → tek `divan sinav` (EN: `test`) alt komutu | 5 farklı test komutu elle ezberleniyor (`pytest`, `kapsam_test.py`, `sinav --dongu`, `oz-test`, `tests/test_divan.py`) | Geliştirici ve CI tek komutla tüm paketi veya tek modu koşar | S |
| Alt komutlarda TR/EN eşliği ([tur:72-212](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur#L72-L212), [dagit.sh:122-150](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L122-L150)) ve [README.en.md:16-18](file:///Users/USER/.agents/skills/divan/README.en.md#L16-L18) | `diwan` İngilizce giriş sunuyor ama alt komutlar Türkçe kalmış (`diwan loop liste`, `diwan route saglik`) | Hem Türkçe hem İngilizce kesintisiz CLI sözleşmesi | M |
| Proje profillerini (`modlar/dongu/profiller/*.env`) ayır + `divan dongu profil` alt komutu | 16 kişisel proje profili + not dosyası skill deposu içinde; profil oluşturma/kilit açma elle `cp`/`$EDITOR` ([tur-baslat:37](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur-baslat#L37)) | Temiz skill deposu, sıfır yanlış düzenleme, `ORNEK.env` tabanlı hızlı profil kurulumu | L |
| [modlar/dagit/SKILL.md](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md) ve [modlar/dongu/SKILL.md](file:///Users/USER/.agents/skills/divan/modlar/dongu/SKILL.md) komut adlarını, sürümleri ve kırık bağlantıları güncelle | Alt belgeler hâlâ kaldırılmış `dagit.sh`/`tur` komutlarını öğretiyor, `../quoteproof/SKILL.md` ve `../bailian-gen/SKILL.md` kırık ([modlar/dagit/SKILL.md:33,92](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L33)) | Ajanların kaldırılmış komutları deneyip `rc=2` alması biter | M |
| [tur-kayit.sh:39-43](file:///Users/USER/.agents/skills/divan/modlar/dongu/scripts/tur-kayit.sh#L39-L43) ile [tur-doktor.sh:795-797](file:///Users/USER/.agents/skills/divan/modlar/dongu/scripts/tur-doktor.sh#L795-L797) ajan listesini tek kaynakta birleştir + `divan kur-bagla` | `tur-kayit.sh` 5 ajan, `tur-doktor.sh` 6 ajan kontrol ediyor (`Antigravity` yolu çelişkili) | Yeni makinede veya yeni ajanda kırık symlink riski sıfırlanır | S |
| Kök `.gitignore` ekle ve [dagit_yardim.py:758](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit_yardim.py#L758) durum yolunu `yonlendir` → `divan` (eski yoldan okuma geri uyumuyla) geçir | Kökte `.gitignore` yok (`.pytest_cache`, `tests/__pycache__` alt klasör kurallarıyla korunmuyor); durum/log yolları 3 eski ada bölünmüş (`yonlendir`, `dagit-kayit`, `.tur-paket`) | Tek düzenli yerel durum dizini (`~/.local/state/divan/`) ve temiz çalışma ağacı | M |

---

### C) Komut ve ad tasarımı

1. **Çift dilli tam simetri (TR ve EN alt komutlar):** `divan` ve `diwan` yalnız mod adında değil, sık kullanılan alt komutlarda da birebir eşleşsin; [README.en.md:16-18](file:///Users/USER/.agents/skills/divan/README.en.md#L16-L18) İngilizce biçimleri göstersin.
   ```bash
   divan dagit saglik | durum | rapor | harita | sir-tara
   diwan route health | status | report | map | scan-secrets
   divan dongu liste | baslat | dur | gorev | doktor | sinav
   diwan loop  list  | start  | stop| task  | doctor | test
   divan koru  tara  | tek    | oz-test  | kur
   diwan guard scan  | one    | selftest | install
   ```
2. **Standart ve tam `--help` sözleşmesi (`exit 0`, `stdout`):** Tüm modlarda ve alt komutlarda `-h`/`--help` sıfırla çıksın; [dagit.sh:120](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L120) kesik `4,38p` yerine tüm hedefleri (`glm|kimi|k3`, `-e`, `rc=65`) göstersin; [divan:55](file:///Users/USER/.agents/skills/divan/divan#L55) `koru --help` çıktısı `--each`, `--jobs`, `--llm` bayraklarını listelesin.
   ```bash
   divan --help              # üst bakış + ortak komutlar (doktor, sinav, surum)
   divan dagit --help        # stdout, exit 0 (satır 5-50 + rc=65)
   divan koru tara --help    # stdout, exit 0 (--each, --jobs N, --llm)
   ```
3. **Üç sağlık komutunu tek komutta topla, ayrıntıyı bayrakla aç:** Şu an `divan doktor` ([tests/doktor.sh](file:///Users/USER/.agents/skills/divan/tests/doktor.sh)), `divan dongu doktor` ([divan:44](file:///Users/USER/.agents/skills/divan/divan#L44) + [tur:81](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur#L81) çift yönlendirme) ve `divan dagit saglik` ([dagit.sh:148](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L148)) dağınık.
   ```bash
   divan doktor              # hızlı 0-token özet (kurulum + dagit + dongu + koru)
   divan doktor --derin      # API canlı yoklama (dagit saglik --derin) + profil denetimi
   divan doktor --kurulum    # PATH + 6 ajan skill bağlantısı (tur-doktor --kurulum)
   ```
4. **Tek test/sınav kapısı ve profil yönetimi:** [README.md:38-45](file:///Users/USER/.agents/skills/divan/README.md#L38-L45)'teki 6 dağınık test satırını ve elle `cp ORNEK.env.sablon` işini üst CLI'ya taşı.
   ```bash
   divan sinav               # hızlı tüm modlar (baslatici + dagit + kapilar + oz-test)
   divan sinav --tam         # + divan dongu sinav --dongu
   divan dongu profil yeni PROJE --kok /yol/repo
   ```
5. **Gizli/çift kapıları temizle:** [divan:44-45](file:///Users/USER/.agents/skills/divan/divan#L44-L45) içindeki belgelenmemiş `baslat-eski` ve `tur`'da zaten var olan `doktor` çift yönlendirmesini kaldır; [divan:62-63](file:///Users/USER/.agents/skills/divan/divan#L62-L63) eski ad reddinde doğrudan birebir karşılığı yaz (`tur-baslat` → `divan dongu baslat PROJE`).
   ```bash
   divan tur-baslat  # stderr: kaldırıldı → kullan: divan dongu baslat PROJE
   divan dagit.sh    # stderr: kaldırıldı → kullan: divan dagit HEDEF "görev"
   ```

---

### D) SKILL.md ve belge

1. **Kök [SKILL.md](file:///Users/USER/.agents/skills/divan/SKILL.md) boyutu mükemmel (42 satır, 3.242 B), ama yönlendirdiği alt belgeler ağır ve çelişkili:** Ajan kök `SKILL.md:30-31` ile `modlar/dagit/SKILL.md` (16.922 B) + `targets.md` (14.957 B) ya da `modlar/dongu/SKILL.md` (20.127 B) açtığında bağlam bir anda ~35 KB'a fırlıyor ve her iki alt-`SKILL.md` hâlâ kaldırılmış `dagit.sh` / `tur` komutlarını öğretiyor ([modlar/dagit/SKILL.md:4,18-54](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L4), [modlar/dongu/SKILL.md:4,44-66](file:///Users/USER/.agents/skills/divan/modlar/dongu/SKILL.md#L4)).
2. **Somut çelişkiler (kod vs belge):**
   - `rc=65` (sır/PII durdurma) kök [SKILL.md:37](file:///Users/USER/.agents/skills/divan/SKILL.md#L37) ve [dagit.sh:310](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L310)'da var, ancak [modlar/dagit/SKILL.md:121-131](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L121-L131) hata tablosunda ve [dagit.sh:50](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L50)'de yok.
   - [modlar/dagit/SKILL.md:96](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L96) `xhigh`/`max` yalnız `codex/sol/oto` için derken [dagit.sh:39,194](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L194) `agy`/`agy-oku` (`neon`/`hidrojen`) için de açar.
   - Dört çelişkili sürüm numarası: [VERSION:1](file:///Users/USER/.agents/skills/divan/VERSION#L1) & [SKILL.md:10](file:///Users/USER/.agents/skills/divan/SKILL.md#L10) `0.1.0`, alt-SKILL frontmatter'ları `1.0.0` ([modlar/dagit/SKILL.md:8](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L8), [modlar/dongu/SKILL.md:15](file:///Users/USER/.agents/skills/divan/modlar/dongu/SKILL.md#L15)), [modlar/dongu/VERSION:1](file:///Users/USER/.agents/skills/divan/modlar/dongu/VERSION#L1) `5.43.2`, [modlar/dongu/README.md:1](file:///Users/USER/.agents/skills/divan/modlar/dongu/README.md#L1) `5.43.1`.
3. **Kırık göreli bağlantılar ve toplu değiştirmeden bozulmuş satırlar:** [modlar/dagit/SKILL.md:33](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L33) (`../quoteproof/SKILL.md`), [modlar/dagit/SKILL.md:92](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L92) (`../bailian-gen/SKILL.md`) ve [targets.md:69](file:///Users/USER/.agents/skills/divan/modlar/dagit/references/targets.md#L69) (`../../bailian-gen/SKILL.md`) `modlar/` altına taşınınca kırılmış; [modlar/dagit/README.md:27](file:///Users/USER/.agents/skills/divan/modlar/dagit/README.md#L27) ve [modlar/dongu/README.md:6](file:///Users/USER/.agents/skills/divan/modlar/dongu/README.md#L6) toplu metin değiştirmeden anlamını yitirmiş ("Eski yol `~/.agents/skills/divan/modlar/dagit` uyumluluk linki olarak duruyor").
4. **Bayat tarihli notlar her oturumda jeton yakıyor:** [modlar/dagit/SKILL.md:41](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L41) 25 Kas 2026'da emekli olmuş `qwen4-max-preview`'i hâlâ birincil seçim yazıyor ([dagit.sh:73](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L73) zaten `qwen3.8-max`'e çeviriyor); [modlar/dagit/SKILL.md:141](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L141) geçmiş "📅 İnceleme: 1 Kasım 2026 Pazar" notunu taşıyor.
5. **Alt-SKILL frontmatter kirliliği:** [modlar/dagit/SKILL.md:1-12](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L1-L12) (`name: divan-dagit`), [modlar/dongu/SKILL.md:1-19](file:///Users/USER/.agents/skills/divan/modlar/dongu/SKILL.md#L1-L19) (`name: divan-dongu`) ve [tur-github-SKILL.md:1-4](file:///Users/USER/.agents/skills/divan/modlar/dongu/resources/tur-github-SKILL.md#L1-L4) (`name: tur-github`) ayrı YAML frontmatter içeriyor; özyinelemeli skill tarayan araçlar aynı sistemi birden fazla skill olarak çiftleyebilir → alt belgeleri `REHBER.md` veya frontmatter'sız referans yap.

---

### E) Tek tuşluk kazanımlar (<15 dk)

1. **`divan koru tek YOL` çökmesini ve `tara ./yol` göreli yol hatasını düzelt:** [divan:52](file:///Users/USER/.agents/skills/divan/divan#L52) ve [scan-one.sh:4-6](file:///Users/USER/.agents/skills/divan/modlar/koru/scan-one.sh#L4-L6) + [scan.sh:11,21](file:///Users/USER/.agents/skills/divan/modlar/koru/scan.sh#L11) düzeltilip [tests/test_divan.py](file:///Users/USER/.agents/skills/divan/tests/test_divan.py)'ye 2 regresyon testi ekle.
2. **`divan dagit --help` kesilmesini ve çıkış kodunu düzelt:** [dagit.sh:120](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L120) `sed -n '5,50p'` + `-h|--help|yardim` için `stdout` ve `exit 0`; [dagit.sh:50](file:///Users/USER/.agents/skills/divan/modlar/dagit/dagit.sh#L50)'ye `65 sır/PII` ekle.
3. **[doktor.sh:5,16](file:///Users/USER/.agents/skills/divan/tests/doktor.sh#L5)'yı teşhis edilebilir yap:** `chk()` başarısız olunca stderr/stdout'un son satırını yazdır, regex'e `dagit|skill-koru` ekle (`skills/(tur|dongu|yonlendir|dagit|skill-koru)`) ve `divan dongu doktor --kurulum`'u çağır.
4. **Kırık bağlantıları ve kayık yardım satırını düzelt:** [modlar/dagit/SKILL.md:33,92](file:///Users/USER/.agents/skills/divan/modlar/dagit/SKILL.md#L33), [targets.md:69](file:///Users/USER/.agents/skills/divan/modlar/dagit/references/targets.md#L69) (`../../../quoteproof/SKILL.md`, `../../../bailian-gen/SKILL.md`), [tur:30-31](file:///Users/USER/.agents/skills/divan/modlar/dongu/bin/tur#L30-L31) satır kayması ve [README.en.md:18](file:///Users/USER/.agents/skills/divan/README.en.md#L18) (`scan` / `selftest`).
5. **Kök `.gitignore` ekle:** `.pytest_cache/`, `__pycache__/`, `*.pyc`, `.DS_Store` ekleyerek kök ve `tests/` altındaki koşuların `git status`'u kirletmesini engelle.

---

### F) Silerdim

1. `modlar/dongu/yedek/` (`baglanti-20260917/`, `kapilar-20260917/`, `tek-slot-20260917/` — 1,1 MB+ eski tarihli kopya; git geçmişi `git subtree` ile zaten korunuyor).
2. `modlar/dongu/arsiv/` (`SKILL.md.20260918-e10.yedek` 71 KB, `PROJEF.env.IPTAL-yerelde-kosamaz`, `ssh-kapisi.sh.TERK`, `tur-dongu.DUZELTILMIS.sh`, `tur-dongu.faz-bazli-eski.sh` — git geçmişinde mevcut ölü kalıntılar).
3. `modlar/dongu/profiller/PROJEA.env.yedek-20261126` (4.860 B; `.gitignore` `*.yedek-*` kuralına rağmen commit'lenmiş manuel yedek).
4. `modlar/dongu/profiller/ORNEK_UCUZ.env.sablon` (10 Eyl 2026 tarihli bayat şablon; satır 20-21'deki DeepSeek/Qwen notları artık yanlış, `ORNEK.env.sablon` + `divan dongu ikili` yeterli).
5. `modlar/dongu/scripts/tur-inceleyici-sec.sh` ve [divan:43](file:///Users/USER/.agents/skills/divan/divan#L43) dalı (`sed -i ''` ile yalnız `TUR_INCELEYICI_MODEL=` yazar, `TUR_PROFILLER`'ı yok sayar; yerini alan `divan dongu ikili` ile yinelenen ve kısmen kırık).
6. [divan:45](file:///Users/USER/.agents/skills/divan/divan#L45) `baslat-eski` gizli dalı ve [divan:44](file:///Users/USER/.agents/skills/divan/divan#L44) `doktor` çift dalı (`modlar/dongu/bin/tur:81` `doktor`'u zaten yönlendiriyor; `baslat-eski` belgelenmemiş ölü kapı).
7. `modlar/dagit/sir_test.sh` (3.953 B; `modlar/dagit/tests/test_sir_tara.py` 732 satırlık kapsamlı pytest sürümü varken eski paralel kabuk testi).
8. `modlar/dagit/veri/prompts.csv` (5.769.655 B ~5,8 MB; yalnız az bilinen `sablon` alt komutu için depoyu şişiriyor — isteğe bağlı indirme veya `~/.local/share/divan/` altına taşınabilir) + 4 profil (`PROJEG.env:46`, `PROJEC.env:115`, `PROJED.env:7`, `PROJED.env:7`) `tur-dongu.sh`'ye çevrildikten sonra `modlar/dongu/scripts/tur-dongu-global.sh` symlink'i.

--- dagit doğrulama: 46 iddia/referans denetlendi, 0 sorun ---
✓ tüm dosya:satır referansları ve SABİT=değer iddiaları kodla tutarlı
