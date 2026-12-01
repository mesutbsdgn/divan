## 1b+. Yol Haritasını Araştırmayla Genişletme — `divan dongu arastir`

Defter tükenir. Açık fazlar bittiğinde ya da kalanların hepsi engellendiğinde döngü
koşacak iş bulamaz. `divan dongu arastir` bu boşluğu **tek komutla** kapatır: projeyi okur,
dışarıda araştırır, adayları eler ve yeni fazları deftere ekler.

```bash
divan dongu arastir PROJEC                    # profildeki deftere +40 faza kadar
divan dongu arastir PROJEA --hedef 25            # bu koşuda en çok 25 faz
divan dongu arastir PROJED --eksen guvenlik,islemsel
divan dongu arastir PROJEF --kuru          # ajan çağırmadan ne yapacağını göster
divan dongu arastir PROJEC --sur 20260912-0839   # araştırmayı yeniden yakmadan süzgeci tekrarla
```

### Dört aşama

| aşama | kim | ne yapar | maliyet |
|---|---|---|---|
| 1 · kanıt | betik | dosya envanteri, kilitler, mevcut faz başlıkları, işaret sayımı, gerçek test sayısı, atlama noktaları, son 40 commit | bedava |
| 2 · eksenler | 7 paralel ajan (web açık) | her biri kendi ekseninde kaynaklı aday üretir | maliyetin çoğu |
| 3 · süzgeç | tek ajan (web kapalı) | eler, tekilleştirir, v1 biçiminde faz yazar | orta |
| 4 · kapı | betik | bütünlüğü ispatlar, doğrular, atomik olarak ekler | bedava |

Eksenler `resources/arastirma_eksenleri.md` dosyasında yaşar: `akademik`, `islevsellik`,
`islemsel`, `tema-stil`, `kitap`, `guvenlik`, `veri-olcum`. Yeni eksen eklemek için o
dosyaya `### slug · başlık` bloğu yazman yeter; komut onu kendiliğinden görür.

### Defter neden bozulamaz

Araştırmacı ve plancı ajanlar **yol haritasına yazmaz**. Plancı yalnız yeni faz bloğunu
ayrı bir dosyaya yazar; birleştirmeyi `arastirma-birlestir.py` yapar ve önce ispat ister:

1. yeni kimlikler ardışık mı; **canlı defterde ya da arşivde** zaten var mı
2. yeni bir başlık, canlı ya da arşivdeki bir fazın başlığıyla birebir aynı mı (tekrar iş)
3. her fazda `amac`, `kabul` ve **`kaynak`** satırı var mı
4. kaynak bağlarından bir örneklem gerçekten açılıyor mu (yarısı ölüyse red; ağ yoksa atlanır)
5. eklenen satırlar indeksle geri çıkarıldığında özgün metin bayt bayt geri geliyor mu
6. eski her fazın bloğu harfi harfine aynı mı
7. `yol-haritasi.py dogrula` temiz mi

Biri bile tutmazsa **defter hiç değişmez**; aday dosya incelemek için diskte durur.
Araştırma sırasında defterin özeti de alınır: bir ajan yazmaması gereken yere yazdıysa
koşu reddedilir.

### Eşzamanlılık — iki yazıcı aynı deftere giremez

Koşu başlamadan iki kapı denetlenir ve ikisi de aşılmazsa komut hiç çalışmaz:

- **Kilit:** aynı proje için başka bir `divan dongu arastir` koşuyorsa reddedilir.
- **Döngü:** o proje için `tur-dongu.sh` koşuyorsa reddedilir. Sürücü proje adını
  argüman değil ortamdan aldığı için ad'a bakılmaz; her sürücü sürecinin **çalışma
  dizini** okunur ve projenin köküyle karşılaştırılır (sembolik bağ çözülerek).

### Bilinmesi gerekenler

- Çalışma dizini depo dışındadır: `~/.tur-arastirma/<PROJE>/<damga>/`. İçinde kanıt,
  eksen çıktıları, ajan logları, yedek ve `RAPOR.md` bulunur. Commit kirlenmez.
- Kimlikler canlı defter + arşiv + `ARCHIVE_LOG.md` birleşiminin en büyüğünden devam eder;
  kapanıp arşive taşınmış bir kimlik yeniden kullanılmaz.
- Bir koşuda en çok 40 faz yazılır. 150 başlığa çıkmak için komutu birkaç kez koş —
  her koşu bir öncekini kanıt sayar ve aynı işi tekrar önermez.
- Araştırma pahalı, süzgeç ucuzdur. Plancı tökezlerse `--sur <damga>` ile yalnız 3. ve
  4. aşama tekrarlanır; eksen çıktıları yeniden yakılmaz.
- Model: araştırmacılar `TUR_ARASTIRMA_MODEL` (varsayılan sonnet), plancı
  `TUR_PLANCI_MODEL` (varsayılan opus). Süzgeç bütün adayları aynı bağlamda tartmak
  zorundadır; orada ucuz model yanlış eler.
- Adaptör `TUR_ARASTIRMA_RUNNER` ile değiştirilebilir — sınav bunu sahte, ağsız bir
  adaptörle koşar.

### Başka ajanlarda kullanmak

Bu araç hiçbir YZ sağlayıcısına bağlı değildir. Satıcıdan bağımsız giriş belgesi
**`ARASTIRMA.md`**'dir: kendi başına yeter, `SKILL.md` okunmadan kullanılabilir ve
hem otomatik tek komutu hem de elle tek tur yapmayı tarif eder.

| ajan | nereden görür | koşturabilir mi |
|---|---|---|
| Claude Code | `~/.claude/skills/divan/modlar/dongu` | evet — `claude-arastirmaci.sh` |
| OpenCode | `~/.config/opencode/skills/divan/modlar/dongu` | evet — `opencode-arastirmaci.sh` |
| OpenClaw | `~/.openclaw/skills/divan/modlar/dongu` | evet — `openclaw-arastirmaci.sh` |
| ChatGPT / Codex | `~/.codex/skills/divan/modlar/dongu` → kanonik dizin | skill'i doğrudan görür; elle biçim |
| Antigravity / Gemini | `~/.gemini/config/skills/divan/modlar/dongu` → kanonik dizin | skill'i doğrudan görür; elle biçim |

Beş uygulama yolu aynı fiziksel `~/.agents/skills/divan/modlar/dongu` dizinine bağlıdır. Claude
üzerinden bir dosyanın içini güncellemek diğer uygulamalara anında yansır; ayrıca
"şunu da güncelle" demek gerekmez. `divan dongu kayit` bağlantıları salt-okunur denetler.
Otomatik `divan dongu arastir` için varsayılan araştırmacı Claude Code'dur; diğer adaptörler
yalnız `TUR_ARASTIRMA_RUNNER` açıkça değiştirilirse kullanılır.

Adaptör sözleşmesi `ARASTIRMA.md`'de yazılıdır: `$1` okunacak prompt, `$2` yazılacak
sohbet özeti; ajan kendi çıktı dosyasını promptta adı geçen yola kendisi yazar.
Çıkış kodları `0/2/3/5`. Başka bir ajan bağlamak için tek yapılacak yeni bir adaptör
yazmaktır; orkestrasyon değişmez.

Araştırmacı rolü **web erişimi** ister. Aramayı yapamayan bir ajanı araştırmacı yapma;
süzgeç rolünde kullan, o rol web istemez.

### Sınav

`divan dongu sinav` dört takımı birden koşar: döngü (53 denetim), araştırma (41), bekleme adaptörü (7)
ve kapı kiti (46, §1g). Yalnız birini koşmak için `divan dongu sinav --dongu|--arastir|--bekle|--kapi`. Araştırma
sınavı sahte bir projede sahte adaptörle çalışır: ağ yok, model yok, ücret yok.
Kapının yedi red yolunu, iki eşzamanlılık kapısını ve kod çiti toleransını ölçer.

