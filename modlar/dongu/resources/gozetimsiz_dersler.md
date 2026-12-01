### D. Gözetimsiz Koşum Kuralları (9 Eyl 2026 gecesi · 3 proje · 30 tur · ölçüldü)

Bir gecede üç plan gözetimsiz koştu (PROJED Faz75-84 · PROJEC P01-P10 · PROJEF 68-77).
Aşağıdaki kuralların HEPSİ o gecede fiilen kırılan bir şeyden çıktı; hiçbiri tahmin değildir.

**D1 — Talimat, inceleyicinin OKUDUĞU yere sabitlenir; atıf verilen dosyaya değil.**
Yol haritası ayrı bir dosyadaysa inceleyici onu bağlayıcı saymaz; `ACIK_SORUNLAR.md`'nin EN
BAŞINA ⚑ başlıklı kalıcı talimat bloğu konur (sıra, bağımlılık, yasaklar, Blok A md5'i).
*Ölçüm:* PROJEF'te talimat yalnız yol haritası dosyasının içindeydi → inceleyici iki turu
plan dışı işe harcadı (biri yasaklı push/deploy istedi ve uygulayıcı haklı olarak reddetti).
PROJEC ve PROJED'da aynı talimat `ACIK_SORUNLAR.md` başındaydı → 20 turda sıfır sapma.

**D2 — Blok A kendiliğinden bozulur; md5'i talimata YAZ.**
Talimata hem doğru md5 hem de üretme komutu konur:
`awk '/^=== BLOK B/{exit} {print}' prompts/<referans_tur>.md` — "bayt bayt kopyala, yeniden yazma".
*Ölçüm:* PROJEF'te md5 sabitlenmemişti; dört ardışık turun Blok A'sı dört farklı md5 üretti,
önbellek her turda kırıldı.

**D3 — Gözetimsiz döngüde hiçbir izin "sor" (ask) durumunda bırakılamaz.**
Onaylayacak insan yoktur; süreç sonsuza kadar askıda kalır.
*Ölçüm:* OpenCode'da izin nesnesi eksik tanımlanınca koşum 1,5 saat sessizce bekledi.

**D4 — Çalışan betik `mv` ile değiştirilir, üzerine yazılarak DEĞİL.**
Bash betiği bayt konumundan tembel okur; yerinde yazma koşan döngüyü bozar. `mv` yeni inode
üretir, çalışan süreçler eskisini okumaya devam eder. (Aynı kural symlink'li skill dizini için de geçerli.)

**D5 — DUR dosyası İNCELEYİCİ KOŞARKEN konur.**
Sürücü DUR'u iki yerde denetler: turun başında ve inceleyiciden ÖNCE. Uygulayıcı çalışırken
koyarsan inceleyici atlanır → sonraki tur promptu üretilmez → pointer bayat kalır ve döngü
bir daha başlatılamaz. İnceleyici başladıktan sonra koyarsan tur tam biter, pointer bağlanır,
yeni tur başlamaz. Doğrusu budur.

**D6 — Bilinmeyen `--seçenek` HATA verir, sessizce yutulmaz.**
*Ölçüm:* `divan dongu baslat PROJE --kontrol` (4.x) yazımında bayrak proje adından sonra geldiği için hiç
okunmadı; kuru çalıştırma sanılan komut profil tavanıyla 12 turluk gerçek döngü başlattı.
Bayraklar sıradan bağımsız ayrıştırılır ve tanınmayan `--*` argüman hatayla durur.

**D7 — Tavan doldu ≠ arıza; kontrol noktasıdır.**
Token/süre/tur tavanı dolduğunda döngü temiz durur ve sonraki tur promptu hazır kalır. Doğru
davranış: harcamayı ölç, gerekiyorsa tavanı **açıkça ve gerekçesiyle** yükselt, kalan slotla
devam et. Sessizce yükseltmek koruma kavramını yok eder. *Ölçüm:* bir gecede üç kez doldu, üçü de
temiz duruş + devam noktasıydı.

**D8 — Deploy/push yasaksa KAPILAR KOD DÜZEYİNDE ölçülür, canlıda değil.**
Kod sunucuda commit'lense bile deploy yasağı yüzünden canlı eski sürümü çalıştırır; canlı ölçüm
"iş yapılmamış" gibi görünür. İnceleyici bunu eksik iş sanıp deploy isteyen tur yazarsa uygulayıcı
haklı olarak reddeder ve slot boşa gider. Kapı kaynak kodda doğrulanır; deploy borcu insan kararıdır,
tek satır not düşülüp sıradaki maddeye geçilir.

**D9 — Uygulayıcı, döngünün kendi defterine (`reports/DONGU_GUNLUGU.md`) YAZMAZ.**
Orası sürücünün kaydıdır. *Ölçüm:* bir uygulayıcı oraya kendi kapanış özetini yanlış zaman
damgasıyla yazdı ve izleme zincirini kirletti. Prompta açık kısıt olarak konur.

**D10 — Günlük satırlarına TARİH yazılır, yalnız saat değil.**
Günlük geceler boyunca birikir; tarihsiz saat damgaları eski satırların yeni olay sanılmasına yol
açar. `tail -f` dosya yeniden yazıldığında baştan okur ve dünkü satırları yeniden basar.
*Ölçüm:* dünkü `Tur07`/`commit cf71649` satırları "kaçak döngü" sanıldı; dosyaya bakılınca çözüldü.

**D11 — Plan kalitesi model seçiminden daha belirleyicidir.**
İyi plan şunları içerir: paket bağımlılıkları (`depends_on`), "düzeltme turu da slottan düşer",
**BLOCKED_INPUT ile teknik FAIL ayrımı**, paket başına kasten bozma adımları ve kabul kapıları.
*Ölçüm:* bu üç unsuru taşıyan iki plan 10/10 tamamlandı, sıfır müdahaleyle; taşımayan plan iki kez
raydan çıktı ve dört maddesi mimariyle çelişik çıktı.

**D12 — Aracın yetersizliğini modele yıkma.**
*Ölçüm:* "Qwen uygulayıcı olamaz" tespiti YANLIŞTI. Sorun modelde değil, araçtaydı: sohbet geçidi
(OpenClaw) dosya aracı taşımadığı için "yazdım" deyip yazmıyordu. Aynı model gerçek kodlama
koşum ortamında (OpenCode) dosya yazdı, komut çalıştırdı, sayıları doğru raporladı.
Bir ajan başarısız olduğunda önce **hangi araçlara sahip olduğu** ölçülür.

**D13 — Kendi doğrulama aracının çalıştığını doğrula.**
"İddia ≠ ölçüm" kuralı denetleyene de uygulanır. *Ölçüm:* karışık kodlamalı (`Non-ISO extended-ASCII`)
bir günlük dosyasında `grep` çıktıyı sessizce boş döndürdü; "dosyada yok" sonucu yanlış kanıta
dayandı. Bir kontrol boş dönüyorsa önce kontrolün kendisi sınanır (`file`, `head`, ikinci araç).

**D14 — Uygulayıcı ucuzlayınca pahalı taraf İNCELEYİCİ olur.**
*Ölçüm (aynı cins iş):* Flash uygulayıcı 305.000 token = **$0,08**; Sonnet inceleyici tur başına
**$1,2–2,0**. Bir gecede 30 turun toplam maliyetinin neredeyse tamamı hakem tarafındandır.
Hakemi ucuzlatmak ayrı ve riskli bir karardır — hallüsinasyonu yakalayan taraf odur; ölçmeden
değiştirilmez.

**D15 — Dürüstlük modelden değil, Blok A'dan gelir.**
*Ölçüm:* ucuz model bir gecede dört ayrı uydurma fırsatını reddetti (araç yokken "uydurma çıktı
vermiyorum"; yasaklı iş verilince "üst kural kazanır"; kaynak erişimi yokken `verified = 0`;
ölçüm tutmayınca "PASS denmedi"). Aynı davranış kontrollü koşumda stil olmadan da gözlendi:
disiplin promptun dondurulmuş kısmındaki kurallardan doğar. Model seçimi maliyeti belirler,
dürüstlüğü Blok A belirler.

