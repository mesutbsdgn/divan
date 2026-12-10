<p align="center"><img src="assets/logo-256.png" alt="Divan logo" width="128"/></p>

<p align="center"><img src="assets/banner.svg" alt="Divan (Diwan)" width="100%"/></p>

<p align="center">
  <img src="assets/badges/surum.svg" alt="sürüm"/> <img src="assets/badges/testler.svg" alt="testler"/> <img src="assets/badges/platform.svg" alt="platform"/>
  <img src="assets/badges/ajanlar.svg" alt="ajanlar"/> <img src="assets/badges/guvenlik.svg" alt="güvenlik"/> <img src="assets/badges/lisans.svg" alt="lisans"/>
</p>

[🇬🇧 English](README.md) · **🇹🇷 Türkçe**

# Divan

> **Tek komut, üç iş:** işi doğru yapay zekâ modeline **devreder**, gözetimsiz **geliştirme döngüsünü** yürütür, skill'leri **güvenlik için tarar**. Claude, Codex (GPT), Gemini, OpenCode ya da OpenClaw — hangi ajandan çağırırsan çağır aynı çalışır.

Divan, eskiden ayrı duran üç sistemin (`dagit`, `tur`, `skill-koru`) tek çatıda birleşmiş hâlidir. İngilizce adı **Diwan**'dır; `divan` ve `diwan` komutları aynıdır.

## ✨ Bir bakışta

| | Mod | İngilizce | Ne yapar | Örnek |
|---|---|---|---|---|
| 🧭 | **dagit** | `route` | Görevi uygun modele devreder; kota/kimlik hatasında yedeğe geçer; sonucu denetler | `divan dagit codex -d . "testleri yaz"` |
| 🔁 | **dongu** | `loop` | Uygulayıcı + inceleyici ajanlarla fazlı, kapılı, gözetimsiz geliştirme döngüsü | `divan dongu baslat PROJE` |
| 🛡️ | **koru** | `guard` | Skill/eklentileri kötü niyet, prompt injection ve veri sızdırma için tarar | `divan koru tara ~/.agents/skills` |
| 🩺 | **doktor** | `doctor` | Kurulumu, güvenlik kapılarını ve model araçlarını denetler; neden ve çözüm yazar | `divan doktor` |
| 📋 | **isler** | `jobs` | Devredilen işleri izler; **düşen** işi yakalar | `divan isler` · `divan bekle ID` |
| ⚖️ | **karar / hakem** | `decision` | Modeller çeliştiğinde kalıcı karar defteri | `divan karar ara profil` |
| 🗺️ | **hedefler** | `targets` | Hangi iş hangi modelde: fiyat, askeri içerik izni, güçlü yönler (Haiku ve Gemini 4 dahil) | `divan hedefler` |
| 💲 | **maliyet** | `cost` | Kayıtlardan API eşdeğeri maliyet; abonelik/kota işleri ayrı gösterilir | `divan maliyet --gun 30` |
| ✅ | **sinav** | `test` | Tek test kapısı; ağaç tanımı `tests/agac.json` | `divan sinav --hizli` |
| ⬆️ | **guncelle** | `update` | GitHub'da yeni sürüm olunca bildirir, tek komutla günceller | `divan guncelle` |

> [!IMPORTANT]
> **Güvenlik kuralı.** Askeri/mevzuat içerik (talimname, yönetmelik, doktrin, harekât, birlik/komuta…) **yalnız Claude, GPT ya da Gemini** ile işlenir; DeepSeek, Qwen, GLM, Kimi gibi modellere açık seçimle ya da yedek zinciriyle bile gönderilmez (`rc=67`). Sır/kişisel veri içeren istem hiçbir modele gitmez (`rc=65`); tarayıcı çalışamazsa da gitmez (`rc=66`, *fail-closed*).

## 🚀 Kurulum

Üçünden birini seç. Hepsi yalnız **Python 3.9+, bash ve git** ister; pip bağımlılığı ve Divan için hesap gerekmez.

```bash
# 1) Tek satır (macOS / Linux / Git Bash / WSL): ~/.agents/skills/divan'a indirir, ajan uygulamalarına ve PATH'e bağlar
curl -fsSL https://raw.githubusercontent.com/mesutbsdgn/divan/main/install.sh | bash

# 2) Komut satırı aracı olarak (pipx ya da pip; `divan` ve `diwan` komutlarını kurar)
pipx install git+https://github.com/mesutbsdgn/divan.git

# 3) Elle
git clone https://github.com/mesutbsdgn/divan.git ~/.agents/skills/divan && ~/.agents/skills/divan/kur.sh
```

Kurmadan önce denetle: `bash install.sh --check`. Güncelleme: `divan guncelle` (git kurulumu) ya da `pipx upgrade divan-skill`; yeni sürüm olunca Divan kendisi haber verir.

**Gerekenler:** Python 3.9+ (yalnız standart kütüphane), bash, git → zorunlu. Model CLI'ları (`claude`, `codex`, `agy`, `opencode`, `bl`) yalnız devredeceğin modeller için gerekir; her birinin kendi hesabı/aboneliği olur; `divan doktor` neyin eksik olduğunu ve neyin çalışmayacağını söyler. `divan koru kur` (isteğe bağlı) SkillSpector'ı yalıtılmış bir ortama indirir (~140 MB). Kişisel ayarlar `~/.config/divan/ortam.env` içindedir.

> [!NOTE]
> Windows desteği **tasarlandı ama gerçek Windows'ta denenmedi** (Git Bash/WSL gerekir). Ana hedef macOS; testler orada koşuldu. Linux denenmedi.

## 🧪 Kullanım

```bash
divan dagit kod "slugify için pytest yaz"              # DeepSeek (yalnız mekanik, tek modül işi)
divan dagit sonnet -d ~/proje "çok dosyalı PHP/Twig değişikliği"  # Sonnet 5.5 (çok dosyalı, tasarım, güvenlik kodu)
divan dagit codex -d ~/proje -e yuksek "hatayı bul"    # GPT Luna
divan dagit sol-oku -m gpt-6.2-sol -d . "kritik inceleme"   # GPT Sol 6.2, salt okunur
divan dagit opus-oku -d . "mimari karar belgesi yaz"   # Claude Opus 5.5, salt okunur
divan dagit neon-oku -d . "DX incelemesi"              # Gemini 4 Neon, salt okunur
divan dagit carbon-oku -d . "iş akışını incele"       # Gemini 4 Carbon, salt okunur (yazan Gemini: DAGIT_GEMINI_YAZMA=1)

divan isler                       # ✓ bitti · ✗ hata (nedenli) · ■ kesildi · ⚠ dustu
divan bekle 20261201-101035-ab12 --sure 900      # bitince işin çıkış koduyla döner (124 süre, 125 düştü)
divan doktor --derin              # proje durumu ve koru öz-testi dahil
```

Hedefler, efor düzeyleri ve yedek zincirleri: [`modlar/dagit/MOD.md`](modlar/dagit/MOD.md) · döngü: [`modlar/dongu/MOD.md`](modlar/dongu/MOD.md).

## 🧠 Nasıl çalışır?

```
divan ─┬─ dagit  ──▶ içerik sınıfı (askeri?) ─▶ sır taraması (fail-closed) ─▶ hedef modele devret ─▶ çıktıyı doğrula
       ├─ dongu  ──▶ proje profili ─▶ uygulayıcı ─▶ inceleyici ─▶ faz kapıları ─▶ mühür
       └─ koru   ──▶ SkillSpector (yalıtılmış venv, sabit sürüm) ─▶ özet rapor
```

- **Taşınabilir:** konumlar `divan yollar` ile görülür. Durum (kayıt, önbellek, iş kayıtları) **kod klasörüne yazılmaz**: `DIVAN_DURUM` (`~/.local/state/divan`, Windows `%LOCALAPPDATA%\divan`). Kişisel proje profilleri `DIVAN_YAPILANDIRMA/profiller` (`~/.config/divan`); depoda yalnız `ORNEK*.sablon` durur.
- **Ajan-bağımsız:** [`SKILL.md`](SKILL.md) ve [`AGENTS.md`](AGENTS.md) her ajanın okuyacağı biçimde yazılıdır; `divan kur` Claude, Codex, Gemini/Antigravity, OpenCode ve OpenClaw skill klasörlerine bağlar.
- **Kendini denetler:** `divan doktor` askeri-içerik kapısını ve sır tarayıcısını örnek girdiyle sınar; HATA yalnız gerçekten bozuk bir işlevdir, eksik isteğe bağlı araç *bilgi* olarak yazılır.
- **Güncellemeyi duyurur:** günde bir, arka planda GitHub'a bakar; yeni sürüm varsa çıktıya `[DIVAN-GUNCELLEME]` satırı ekler, ajan bunu kullanıcıya iletir. Kapatmak: `DIVAN_GUNCELLEME_KONTROL=0`.
- **Çelişkileri kalıcı çözer:** modeller farklı şey söylediğinde oy çokluğu değil kanıt konuşur; sonuç [`kararlar/KARARLAR.md`](kararlar/KARARLAR.md) defterine yazılır.

## ✅ Testler

```bash
divan sinav --hizli       # ≈40 sn: çekirdek + güvenlik/katalog + kapı kiti + koru + doktor
divan sinav               # hepsi (≈4 dk); divan sinav --modul dagit | --liste
# tek tek:
python3 -I -m pytest -q tests                          # başlatıcı, işler, güncelleme, doktor, ağaç bekçisi, kapı (69)
(cd modlar/dagit && python3 -I -m pytest -q tests)     # dagit: yönlendirme, katalog, hata sınıfı, terimler, güvenlik kapıları (667)
python3 -I modlar/dongu/kapilar/kapsam_test.py         # kapı kiti (40/40)
divan dongu sinav --dongu                              # sahte projede döngü sınavı (74)
divan koru oz-test                                     # zehirli örnekte prompt injection yakalanır
```

Gerçek modelle sınama kayıtları: [`tests/gercek-model-testi-20261201.md`](tests/gercek-model-testi-20261201.md) · üç modelin Divan incelemesi: [`tests/incelemeler-20261201/`](tests/incelemeler-20261201/).

## 🗂️ Yapı

```
divan, diwan, divan.cmd   başlatıcılar (bash / Windows)        SKILL.md, AGENTS.md   ajanların okuduğu belgeler
lib/divan.py              Python arka ucu (doktor, işler…)     kararlar/             kalıcı karar defteri
lib/sinav.py              `divan sinav` test kapısı            tests/agac.json       TÜM dosya ağacının tanımı + suitler
modlar/dagit/             görev yönlendirme + güvenlik kapıları  modlar/dongu/          geliştirme döngüsü
modlar/koru/              skill taraması (SkillSpector)         kur.sh, kur.ps1       kurulum
```

## 🤝 İlişkili skill'ler

Divan, aynı yazarın diğer ajan skill'leriyle iyi çalışır (ayrı projeler, kendi depo ve lisansları var):
[**quoteproof**](https://github.com/mesutbsdgn/quoteproof) (kanıtlı çok kaynaklı araştırma) · [**turkce-ai-durulac**](https://github.com/mesutbsdgn/turkce-ai-durulac) (Durulaç: Türkçe metni sadeleştirir) · [**sinac**](https://github.com/mesutbsdgn/sinac) (Sınaç: öğretim materyali denetimi) · [**NVIDIA SkillSpector**](https://github.com/NVIDIA/SkillSpector) (`koru` modunun tarayıcısı; kurulumda indirilir, depoya dahil değildir).

## 📜 Lisans

Apache License 2.0 — [LICENSE](LICENSE) ve [NOTICE](NOTICE). Kullanabilir, değiştirebilir ve dağıtabilirsin; **NOTICE'i ve telif bildirimlerini koruman (atıf) ve yaptığın önemli değişiklikleri belirtmen** yeterlidir. Katkı için [CONTRIBUTING.md](CONTRIBUTING.md).
