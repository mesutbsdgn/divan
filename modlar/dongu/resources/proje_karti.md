## 1d. Proje Kartı — Projenin İçinde Duran Kullanım Kılavuzu

Skill, sürücü, profiller ve komutlar `~/.agents/skills/divan/modlar/dongu/` altında yaşar. Proje
dizininde ise yalnız köprü dosyaları vardır. Bu bir boşluk üretir: **projeye bakan
biri (ya da yeni bir sohbet) yol haritasının nerede olduğunu, nasıl güncellendiğini
ve hangi komutu çalıştıracağını göremez.**

`ACIK_SORUNLAR.md`'ye sabitlenen ⚑ talimat bunu çözmez — o yalnız O KOŞUYA aittir
ve her `divan dongu faz` çağrısında değiştirilir. Kalıcı usul başka bir yerde durmalıdır.

```bash
divan dongu kart PROJE --uygula     # tek proje
divan dongu kart --uygula           # kurulu bütün projeler
```

Proje köküne `TUR_KARTI.md` yazar; varsa `CLAUDE.md`, `AGENTS.md` ve `GEMINI.md`
dosyalarının tepesine ona işaret eden damgalı bir blok koyar. Böylece Claude Code,
Codex ve Gemini karta kendiliğinden ulaşır.

Kart şunları taşır: köprü dosyalarının yeri · yol haritasının **tam yolu ve o anki
durumu** · defterin nasıl güncelleneceği (kim, ne zaman, hangi komutla) · yeni bir
sohbette **kelimesi kelimesine ne yazılacağı** (üç durum için: otomatik devam, elle
tur yürütme, tur inceletme) · değişmez yasaklar · bir şey ters giderse ne yapılacağı.

Kart **referanstır**: projenin nasıl sürdürüldüğünü anlatır, durmadan durur.
Bir de **görev bildirimi** gerekir — yeni bir sohbette *bu oturumda ne yapılacak*.
Onu `divan dongu brief PROJE` üretir: projenin o anki durumuna bakar, defter yoksa
kurdurur, eksikse tamamlattırır, tamsa sıradaki turu yürüttürür. Çıktı doğrudan
sohbete yapıştırılır.

> Kart **üretilmiş** bilgidir, elle düzenlenmez — yol haritası taşınır ya da profil
> değişirse `divan dongu kart PROJE --uygula` yeniden yazar. Doktor kartın varlığını ve
> bayatlığını denetler.

---

