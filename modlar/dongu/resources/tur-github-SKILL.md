---
name: tur-github
description: Tur döngüsünü GitHub sohbetinden (claude.ai/code, Codex cloud) izle ve yönet. "tur durumu", "döngü ne yapıyor", "sıradaki faz", "döngüyü durdur", "döngüyü başlat", "tur raporunu incele", "sıradaki tur promptunu yaz", "hangi faz bitti" dendiğinde kullan. Döngü Mac'te koşar; bu beceri onu okur, Issue üzerinden komut verir ve elle kipte sıradaki tur promptunu üretir.
---

# tur-github — döngüyü GitHub'dan izle ve yönet

Bu depoda gözetimsiz bir **tur döngüsü** çalışır: uygulayıcı ajan bir fazı kodlar, inceleyici ajan
denetler, betik testi ölçer ve fazı mühürler. Döngü **kullanıcının Mac'inde** koşar (ajan CLI'leri orada);
sen onu buradan **okur ve yönetirsin**, kendin koşturamazsın.

## 1. Durumu okumak — nereye bakılır

| Soru | Kaynak |
|---|---|
| Hangi fazlar bitti, sırada ne var? | `docs/YOL_HARITASI.md` (yoksa kökte `YOL_HARITASI.md`) — `## [x]` bitti · `## [ ]` bekliyor · `## [~]` sürüyor · `## [!]` engelli |
| Son turlar ne yaptı? | "Tur günlüğü — PROJE" Issue'su (etiket `tur`) — her turun özeti yorum olarak düşer · `reports/DONGU_GUNLUGU.md` |
| Bir fazın ayrıntısı | Başlığında faz kimliği geçen Issue (ör. "F319 · …") ve dalı `tur/<issue-no>-<faz>` · PR'ı |
| Açık sorunlar / anlık durum | `ACIK_SORUNLAR.md` · `CURRENT_STATE.md` |
| Sıradaki tur ne yapacak? | `prompts/ACTIVE_TURN.md` (işaretçi ya da prompt) |
| Testler ne diyor? | Faz PR'ının GitHub Actions sonucu; `reports/olcum_github.md` |

Durumu özetlerken **ölçülmüş olanla beyan edileni ayır**: defterde `[x]` + mühür satırı ("mühür kapısı ✓
… N passed/0 failed") ölçülmüştür; raporlardaki "yaptım" cümlesi beyandır.

## 2. Döngüyü yönetmek — "Tur kontrol — PROJE" Issue'su

Komut, o Issue'ya **yorum** olarak yazılır (yalnız yetkililerinki işlenir: kullanıcı, the assistant):

| Yorum | Etki |
|---|---|
| `/tur durum` | Döngü son turları, dalı ve sıradaki fazları yanıt olarak yazar |
| `/tur dur` | Döngü **bu turun sonunda** temiz durur |
| `/tur sonraki` | Sıradaki fazlar |
| `/tur baslat 5` | 5 fazlık paket başlar — **yalnız Mac'te bekçi açıkken** (`divan dongu github PROJE bekci --arka`) |

Yanıt birkaç dakika içinde gelir (döngü her tur başında, bekçi 5 dk'da bir okur). `gh` varsa:
`gh issue comment <no> --body "/tur durum"`; yoksa kullanıcıya yorumu Issue'ya kendisinin yazmasını söyle.

## 3. Elle kip — raporu incele, sıradaki promptu yaz

Kullanıcı bir tur raporu gösterip "incele / sıradaki promptu yaz" derse:
1. Raporu **bağımsız doğrula**: iddia edilen dosya ve testler depoda var mı, faz PR'ının testleri yeşil mi.
2. Durumu sıkıştır: ne bitti (kanıtla), ne kaldı, hangi açık sorun sonraki tura taşınır.
3. Sıradaki turun promptunu `prompts/` altına yaz: dondurulmuş **Blok A** (projenin kuralları — önceki
   prompttan harfi harfine kopyala) + tura özgü **Blok B** (faz kimliği `FAZ_ID: F<n>`, kapsam, kabul,
   kapsam dışı). Tam şablon ve kurallar: `PROJEH-tr/beceriler` deposunda `tur-promptu/SKILL.md` §4–5.

## 4. Kurallar

- `YOL_HARITASI.md` imlerini (`[x]` vb.) **elle değiştirme** — mühürü betik ölçümle atar.
- `tur/*` dallarına **yazma**; onlar döngünündür (döngü itip PR açar, testler yeşilse kendisi birleştirir).
- Bu depoda `main`'e atılan iş: **PROJEG'te 5 dakika içinde canlıya çıkar**; PROJEF'te sunucuya iner,
  canlıya kullanıcı alır. Emin olmadığın işi dala at.
- Aynı işi iki kişi yapmasın: işe başlamadan Issue'yu üstüne al (`AGENTS.md` §0).
- PR'lara ve commit'lere "Generated with Claude Code" ya da `Co-Authored-By` satırı yazma.
