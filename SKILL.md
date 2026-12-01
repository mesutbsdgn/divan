---
name: divan
description: >-
  Divan (EN: Diwan) — kullanıcının tek çok-ajan sistemi. Üç mod: (1) dagit/route: işi uygun modele devret
  (Claude, GPT Luna/Sol, DeepSeek, Qwen, Gemini Neon/Argon/Hidrojen, Haiku); (2) dongu/loop: çok ajanlı
  gözetimsiz geliştirme döngüsü (eski tur); (3) koru/guard: skill ve eklenti güvenlik taraması.
  Kullanıcı "görev ver", "devret", "Gemini/Codex/DeepSeek'e yaptır", "tur başlat", "döngü", "skill tara" dediğinde kullan.
  EN: Delegate work to the right model (route), run the multi-agent dev loop (loop), scan skills for malware and
  prompt injection (guard). Use when work should be handed to a cheaper or better-suited model.
version: "0.1.0"
metadata:
  author: mesutbsdgn
  tags: [routing, delegation, multi-agent, loop, security, divan, diwan]
---

# Divan (EN: Diwan)

Tek giriş: **`divan <mod> …`** (`diwan` aynı komuttur). Eski adlar (`dagit`, `tur`, `tur-baslat`, `skill-koru`, `yonlendir`) **kaldırıldı**; çağrılırsa hata verir.

| Mod | EN | Ne yapar | Çağrı |
|---|---|---|---|
| **dagit** | route | Görevi uygun modele yönlendirir ve devreder; sonucu doğrulamak çağıranındır | `divan dagit kod "…"` · `divan dagit codex -d DİZİN "…"` · `divan dagit sol-oku …` |
| **dongu** | loop | Çok ajanlı geliştirme döngüsü: uygulayıcı + inceleyici, tur/faz kapıları, proje profilleri | `divan dongu liste` · `divan dongu baslat PROJE` · `divan dongu doktor` |
| **koru** | guard | Skill/eklenti güvenlik taraması (NVIDIA SkillSpector, yalıtılmış kurulum) | `divan koru tara` · `divan koru tek YOL` · `divan koru oz-test` |
| — | — | Sağlık denetimi, sürüm | `divan doktor` · `divan surum` |

EN mode aliases: `divan route`, `divan loop`, `divan guard`.

## Ne zaman hangi mod
- İş basit/hacimli, ikinci görüş, kod yazdırma, araştırma, medya → **dagit**. Model seçimi için `modlar/dagit/SKILL.md` (tablolar) ve `modlar/dagit/references/targets.md` oku. Önce kullanıcının açık model seçimini koru.
- Bir projede saatler süren, gözetimsiz, çok turlu geliştirme → **dongu** (`modlar/dongu/SKILL.md`).
- Yeni skill/eklenti kurmadan önce ya da periyodik tarama → **koru** (`modlar/koru/README.md`).

## Değişmez kurallar
- **Çinli modellere (DeepSeek, Qwen, GLM) askeri/mevzuat içeriği verilmez** (15 Kas 2026 kararı). O içerik için Luna/Sol, Sonnet 5.5, Opus 5.5 ya da Haiku 5.5.
- Devredilen çıktı iddiadır: `git diff` ve testle doğrula; "dagit doğrulama" ⚠ satırları kabul edilmez.
- Sır ya da kişisel veri içeren istem durdurulur (rc=65); anahtar değerleri istemde, günlükte ya da raporda yer almaz.
- Siber saldırı tekniği içeren iş Sonnet 5.5/Opus 5.5/Haiku 5.5'e bekleme; bu modeller reddeder.
- İzin ve kota: Claude merkezdir; basit işi devret, mimari karar, sır, push, deploy ve son doğrulama Claude'da kalır.

## Kurulum ve bakım
`divan doktor` üç modu denetler (yönlendirme kuralları, profiller, SkillSpector, bağlantılar). Her ajan uygulamasında `skills/divan` bu klasöre bağlıdır. Testler: `modlar/dagit/tests` (pytest), `modlar/dongu/kapilar/kapsam_test.py` ve `divan dongu sinav --dongu`, `divan koru oz-test`, `tests/test_divan.py`.
