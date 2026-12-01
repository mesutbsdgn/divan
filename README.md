# Divan (EN: Diwan)

**TR · [EN](README.en.md)** — kullanıcının tek çok-ajan sistemi: işi doğru modele devreden, gözetimsiz geliştirme döngüsünü koşturan ve skill'leri güvenlik için tarayan **tek komut**. Eski `dagit`, `tur` ve `skill-koru` bu çatı altında üç **mod** olarak birleşti.

```
divan dagit  …   (route)  görevi uygun modele yönlendir/devret
divan dongu  …   (loop)   çok ajanlı geliştirme döngüsü (eski tur)
divan koru   …   (guard)  skill/eklenti güvenlik taraması
divan doktor              üç modun sağlık denetimi
```
`diwan` komutu `divan` ile aynıdır (İngilizce ad). Modlar İngilizce adlarıyla da çağrılır: `divan route`, `divan loop`, `divan guard`.

## Eski adlardan geçiş
| Eski | Yeni |
|---|---|
| `dagit.sh kod "…"` / `dagit kod "…"` | `divan dagit kod "…"` |
| `tur liste` / `tur baslat PROJE` | `divan dongu liste` / `divan dongu baslat PROJE` |
| `tur-doktor` · `tur-inceleyici-sec` | `divan dongu doktor` · `divan dongu inceleyici-sec PROJE flash` |
| `skill-koru` (`scan.sh`, `selftest.sh`) | `divan koru tara` · `divan koru oz-test` |
Eski adlar **çalışmaz**; çağrılırsa `divan` hata ve yönlendirme verir.

## Yapı
```
divan/
├─ divan, diwan            başlatıcı (diwan = divan)
├─ SKILL.md                ajanların okuduğu birleşik beceri (TR+EN)
├─ VERSION
├─ modlar/
│  ├─ dagit/               görev yönlendirme: dagit.sh, dagit_yardim.py, ds_kayit.py, sir_tara.py,
│  │                       references/ (hedefler, yönlendirme kuralları), tests/ (534 test)
│  ├─ dongu/               geliştirme döngüsü: bin/tur, scripts/, runners/, kapilar/, profiller/ (proje profilleri)
│  └─ koru/                skill taraması: scan.sh, scan-one.sh, selftest.sh, install.sh (SkillSpector, .venv)
└─ tests/                  test_divan.py (başlatıcı), doktor.sh (sağlık denetimi)
```
Üç parçanın geçmişi `git subtree` ile korundu (`git log -- modlar/dagit`). Eski `tur-skill` deposunun birleşmemiş iki dalı `eski/tur-kali` ve `eski/tur-linux-uyum` etiketleriyle saklanır.

## Testler
```bash
divan doktor                                   # üç modun sağlığı
(cd modlar/dagit && python3 -I -m pytest -q tests)   # 534
python3 -I modlar/dongu/kapilar/kapsam_test.py       # 40/40
divan dongu sinav --dongu                      # sahte projede 74 kontrol
divan koru oz-test                             # zehirli örnekte prompt injection yakalanır
python3 -I -m pytest -q tests                  # başlatıcı, 9 test
```

## Değişmez kurallar
Çinli modellere (DeepSeek, Qwen, GLM) askeri/mevzuat içeriği verilmez. Devredilen çıktı iddiadır: `git diff` ve testle doğrulanır. Sır içeren istem durdurulur (rc=65). Ayrıntı: `SKILL.md`.
