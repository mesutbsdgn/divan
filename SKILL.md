---
name: divan
description: >-
  Divan (EN: Diwan) — çok ajanlı çalışma sistemi; HER yapay zekâ ajanından (Claude, Codex/GPT, Gemini/Antigravity,
  OpenCode, OpenClaw…) çağrılır. Üç mod: dagit/route = işi uygun modele devret (Claude, GPT Luna/Sol, DeepSeek, Qwen,
  Gemini); dongu/loop = gözetimsiz çok ajanlı geliştirme döngüsü; koru/guard = skill ve eklenti güvenlik taraması.
  Kullanıcı "görev ver", "devret", "Codex/Gemini/DeepSeek/Claude'a yaptır", "ikinci görüş al", "tur/döngü başlat",
  "skill tara" dediğinde kullan.
  EN: One command to delegate work to the right model (route), run the unattended multi-agent dev loop (loop) and scan
  skills for malware/prompt injection (guard). Works from any AI agent. Use when work should be handed to a cheaper or
  better-suited model, or a second opinion is needed.
version: "0.3.0"
metadata:
  author: mesutbsdgn
  tags: [routing, delegation, multi-agent, loop, security, divan, diwan]
---

# Divan (EN: Diwan)

Tek giriş: **`divan <mod> …`** (`diwan` aynı komuttur). Eski adlar (`dagit`, `tur`, `tur-baslat`, `skill-koru`, `yonlendir`) **kaldırıldı**; çağrılırsa hata verir.
Çağıran ajan hangisi olursa olsun (Claude, Codex, Gemini, OpenCode…) komut ve kurallar aynıdır: **çağıran ajan merkezdir**, devredilenin sonucunu o doğrular.

| Mod | EN | Ne yapar | Çağrı |
|---|---|---|---|
| **dagit** | route | Görevi uygun modele devreder | `divan dagit kod "…"` · `divan dagit codex -d DİZİN "…"` · `divan dagit sol-oku -m gpt-6.2-sol …` · `divan dagit opus-oku …` · `divan dagit neon-oku …` |
| **dongu** | loop | Çok ajanlı geliştirme döngüsü (uygulayıcı + inceleyici, faz kapıları, proje profilleri) | `divan dongu liste` · `divan dongu baslat PROJE` · `divan dongu doktor` |
| **koru** | guard | Skill/eklenti güvenlik taraması (NVIDIA SkillSpector, yalıtılmış) | `divan koru tara [YOL…]` · `divan koru tek YOL` · `divan koru oz-test` |

Yönetim: `divan doktor` · `divan isler` · `divan izle ID` · `divan bekle ID` · `divan karar …` · `divan hakem …` · `divan hedefler` (hangi iş hangi modelde, fiyat, askeri izin) · `divan maliyet` · `divan sinav` · `divan guncelle` · `divan kur` · `divan yardim`. Her moda `--help` verilebilir.
Model seçimi tabloları ve efor kuralları: `modlar/dagit/MOD.md`, hedef ayrıntısı `modlar/dagit/references/targets.md`; döngü: `modlar/dongu/MOD.md`.

## DEĞİŞMEZ KURALLAR
1. **Askeri/mevzuat içerik yalnız Claude, GPT ya da Gemini ile işlenir.** (Askeri talimname, yönetmelik, doktrin, harekât, birlik/komuta içeriği; özet, soru üretimi, denetim, çeviri, kod içindeki veri dahil.) DeepSeek, Qwen, GLM, Kimi ve benzeri modellere — açık model seçimi ya da yedek zinciri dahil — gönderilmez. `divan dagit` bunu zorlar: içerik sınıfı askeriyse `kod`, `ara`, `q4`, `qmax`, `glm`, `kimi`… hedefleri `rc=67` ile durur ve yedek zincirinden DeepSeek/Qwen adımları çıkarılır. Sınıf: `DAGIT_ICERIK=askeri`, çalışma dizinindeki `.divan-icerik` dosyası (ilk satır `askeri`) ya da istemdeki terimler. İçerik filtresine takılan metni başka bir etiketle (kurmaca vb.) sağlayıcı denetimini atlatmak için yeniden sınıflandırma **yasak**.
2. **Sır/kişisel veri içeren istem hiçbir modele gitmez** (`rc=65`). Sır tarayıcısı ya da içerik sınıflandırıcı çalışamazsa da gitmez (`rc=66`, fail-closed). Metindeki "izin" işaretleri modele giden istemde yok sayılır. Anahtar değerini istemde, günlükte, raporda yazma.
3. **Devredilen çıktı iddiadır**: `git diff` ve testle doğrula; "dagit doğrulama" ⚠ satırları kabul edilmez. Mimari karar, sır, push, deploy ve son doğrulama çağıran ajanda kalır.
4. Siber saldırı tekniği içeren işi Claude Sonnet/Opus/Haiku 5.5'e bekleme (reddederler); yetkili savunma analizi için `opus-oku`.

## Devrettiğin işi takip et
`divan dagit <model hedefi>` her koşuyu **iş olarak kaydeder** (istem metni kaydedilmez). `divan isler` listeler; durum: ▶ çalışıyor · ✓ bitti · ✗ hata (nedeniyle: kota/kimlik/süre/gizli veri/içerik kısıtı) · ■ kesildi · ⚠ **dustu** (süreç öldü, bitiş kaydı yok). Arka plana atılan koşuyu `divan bekle ID --sure 900` (rc = işin rc'si; 124 süre doldu; 125 düştü) ya da `divan izle ID` ile izle. Düşen işi sessizce yok sayma: kullanıcıya söyle, gerekirse yeniden başlat.

## Modeller çeliştiğinde
Aynı iş için birden çok model farklı sonuç verdiyse: (1) önce `divan karar ara KONU` — daha önce karara bağlanmış mı bak, kanıt yoksa kararı yeniden açma; (2) çelişkileri `divan hakem DOSYA…` ile çıkar; (3) deterministik doğrula (grep/test/komut), oy çokluğu kanıt değildir; (4) çözülemeyeni kullanıcıya sor; (5) sonucu `divan karar ekle --konu … --karar … --gerekce …` ile deftere yaz. Defter: `kararlar/KARARLAR.md`.

## Güncelleme bildirimi
Herhangi bir `divan` çıktısında `[DIVAN-GUNCELLEME]` satırı görürsen kullanıcıya şunu ilet: yeni sürüm var; onayı olmadan güncelleme; onaylarsa `divan guncelle` (git ff-only + doktor; sorun olursa geri alma komutunu yazar). Denetim günde bir arka planda yapılır; kapatmak için `DIVAN_GUNCELLEME_KONTROL=0`.

## Durum ve yapılandırma (kod klasörüne yazılmaz)
`divan yollar` konumları gösterir. Durum `DIVAN_DURUM` (Linux/macOS `~/.local/state/divan`, Windows `%LOCALAPPDATA%\divan`): kayıt, devre kesici, önbellek, iş kayıtları, koru raporları. Kişisel proje profilleri `DIVAN_YAPILANDIRMA/profiller` (`~/.config/divan`, Windows `%APPDATA%\divan`); depoda yalnız `ORNEK*.sablon` şablonları durur.

## Kurulum ve bakım
`divan kur` Divan'ı kurulu her ajan uygulamasının skill klasörüne bağlar ve `divan`/`diwan` PATH kısayollarını ekler. `divan doktor` kurulumu, güvenlik kapılarını (kendi kendine sınama), model CLI'larını ve işleri denetler; her HATA/UYARI neden ve çözümüyle gelir (`--derin`: proje durumu ve koru öz-testi). Windows'ta modlar Git Bash ya da WSL gerektirir. Testler: `README.md` "Testler".
