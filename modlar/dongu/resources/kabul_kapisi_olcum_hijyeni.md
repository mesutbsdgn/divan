<!-- dongu/resources — Katman 3: yalnızca İNCELEYİCİ kabul kapısını bağımsız ölçerken okunur.
     Kaynak: eski 'kabul-kapisi-olcum-hijyeni' skill'i (17 Eki 2026'da dongu'ya birleştirildi). -->
# Kabul Kapısı Ölçüm Hijyeni (paylaşımlı iş istasyonu)

İnceleyici turunda kabul kapısı bağımsız ölçümü (tam süit `pytest -q`, nöbetçi/JS koşumu) yapılırken makine yükü ve test gövdesinin gerçek ölçüm içeriği ölçümün geçerliliğini belirler. Bu iş istasyonu kullanıcının günlük makinesidir; GUI uygulamaları yükü çekirdek sayısına yaklaştırınca Chrome'a bağlı e2e testleri geçici düşer ve tam süit ~6x yavaşlar. Bu bir kod regresyonu değildir.

## Adımlar

1. Tam süit koşumundan ÖNCE yükü ölç ve rapora kanıt olarak göm: `uptime; sysctl -n hw.ncpu`. Ölçüt: koşum öncesi yük/çekirdek oranı raporda kayıtlı.
2. Yük çekirdek sayısına yakınsa koşumu "kirli" işaretle ve yorumu ertele: bu makinede ~6x runtime şişmesi ile Chrome-render e2e düşüşü bekle; sonuçtan kod teşhisi çıkarma. Ölçüt: koşum kirli/temiz etiketi raporda.
3. Tam süitte düşen testi tek başına koş: `pytest "tests/<dosya>::<test>" -q`. Tek başına geçiyorsa hatayı "yük-duyarlı e2e" olarak açık soruna yaz; tek başına da düşüyorsa normal teşhis akışına dön. Ölçüt: izole koşum sonucu kanıtla kayıtlı.
4. e2e PDF ucu düşüşünde HTTP kodunu ayırt et: 503 Chrome-yok skip sözleşmesidir (gerçek düşüş değildir); 500 render istisnasıdır ve yük/kaynak çekişmesi belirtisidir. Ölçüt: 503/500 ayrımı kanıtla raporda.
5. Faz mührünü kirli ölçümle yazma: kapı "ölçüldü ve sağlandı" değilse `bitti` en ağır ihlaldir; sakin makinede yeniden ölçümü sonraki tura `devam` olarak bırak. Ölçüt: mühür kararı yalnız geçerli ölçüme dayanıyor.

## Yeşil ama boş test — kapı iddiasını assert gövdesinde doğrula

1. Test ADI/SAYISI fonksiyonel iddiayı karşılamazsa her ilgili test gövdesini `sed -n` ile oku ve GERÇEK ölçüm izini sür: jsdom'da layout hesaplanmadığı için yalnız sınıf/prop assert'i ölçüm sayılmaz; yeşil olsa bile kapının o yarısı "ölçülmedi" → `devam`, uydurma `bitti` YASAK. Ölçüt: mühür satırında "test ölçmüyor, yalnız sınıf doğruluyor" gerekçesi.
2. Mutation logunun KAPSAMINI final paket boyutuyla çapraz denetle: kırmızı log "(M tests | K failed)" gösteriyor ve diskte test dosyası N>M teste çıktıysa (ara commit yeni test ekledi), N-M yeni test HİÇBİR bozmada kırmızı görmemiştir — mutasyon kanıtı kapının yeni yarısını kapsamaz. Mühür/deftere not düş; sıradaki prompta eksik yarının TEK hedefli bozmasını emret (bozma maratonu değil). Ölçüt: kırmızı-log test sayısı ile final test sayısı karşılaştırılmış.
3. Bastırma/gizleme bir CSS seçicisine dayanıyorsa (layout'ta `display:none` bloğu, widget-id gizleme) seçicinin ÜRETİCİSİNİ kaynakta grep'le ara: hedef özniteliği/sınıfı üreten kod sıfırsa ÖLÜ SEÇİCİ — bastırma çalışmıyor olabilir (çift içerik riski). Canlı DOM doğrulanmadan `bitti` yazma → `devam`; doğrulamayı sıradaki taşma ölçüm oturumuna EK madde yap, ayrı tur harcatma.
4. Raporun "Beklenen — Ölçülmedi" maddesi mühürdeki `bitti` ile çelişiyorsa uygulamacı itiraf etmiştir: mühür `devam`, çelişki alıntısı mühür satırına.
5. Test sayısı eşitliği yetmez, ADLARI diskle karşılaştır: `diff <(grep -oE 'def test_[a-z_]+' <dosya>) <(rapor adları)`. Boş diff birebir kanıtı; diskte olmayan testi adıyla bildir, mühür `devam`.

## Köprü Modü (Mod: kopru — kod sunucuda yaşar)

1. Doğrulamanın özlemi local depo DEĞİL, ssh hedefidir: rapor commit'i local `git cat-file` ile yok çıkabilir; kararı `ssh <host> 'cd <repo> && git show <sha> --stat'` ile orada ver. Local "commit yok" bulgusunu eksik iş sayma.
2. Kabul kapısını sunucuda, raporun verdiği komutla koş (ör. `bash tools/test_kos.sh tests/<dosya>`); ortam tek-kaynak betikten gelir, ham `pytest` çağrısı yanlış-environment yanıltması üretir. Yalnız-okur md5/`git status -s` karşılaştırmasıyla devam et.
3. Mutasyon kanıtı üretim koduna yazma gerektiriyorsa önce GERİ-ALINABİLİR yolu dene: hedef dosya git-kaynaklı ve temizse (`git status -s <dosya>` boş) tek ssh zincirinde boz→koş→`git checkout --` ile geri al→koş; son adımda `git status -s <dosya> | wc -l` → 0 izsiz çıkışı kanıtlar. Bu yol varsa mutasyon bağımsız tekrarlanmış sayılır ve mühre "mutation tekrarlandı X failed→Y passed, ağaç temiz" yaz. Geri-alınabilir yol yoksa (dosya kirli/git-dışı) YENİDEN KOŞMA; test gövdesindeki pozitif assert'leri oku ve bu sınırı mühür satırına not düş.
4. Bayat köprü klonunda rapor commit'i `git cat-file` ile yok çıkarsa ssh'a mecbur değilsin: `git fetch <sunucuRemote> main` ile nesneyi köprüye al, `git show <sha>:<dosya> | md5 -q` ile blob md5'ini rapor iddiasıyla karşılaştır; raporun FAILURES logundaki `dosya:satır` numaralarını diskteki dosyanın aynı satırlarıyla eşleştir.

## İnceleyici kanıt tamamlama

1. Raporda eksik ZORUNLU kabul ölçümünü "doğrulanamayan iddia" sayıp geçme: bizzat koş, ham sonucu mühre ve duruma göm, borcu sıradaki promptun §1b'sine taşı.
2. Mutasyon-yeniden-koşma yasağı yalnız ÜRETİM KODUNA yazma gerektiren mutasyonlar içindir; mutasyon inceleyicinin yazabildiği config/fixture'a sınırlıysa (eşik 0.50→0.55) KENDİN koş: boz → kırmızı → geri al → yeşil → sha256 başlangıçla birebir. İz bırakma.
3. Çıkış kodunu ASLA boru hattından okuma (`araç | tail; echo $?` son halkayı verir, kırmızı kapı yeşil sanılır): borusuz koş, `rc=$?`'ı kaydet, çıktıyı ayrı göster; kapı, mutasyon ve geri-alım için geçerli.
4. İzin-engel iddiasını önceki turdan MİRAS ALMA: oturum izin profili değişir, reddedilmiş komut sınıfını bu oturumda BİR kez dene; geçerse eski engel maddesini "kısmen aşıldı" yap.
5. Kaynak-denetimli mutasyon ikamesi KOD modunda da geçerli: bozulması istenen alanın kaynakta var olduğunu doğrula, raporun ham kırmızı logunu diskteki test dizisiyle eşleştir (`F..F` sırası, `dosya:satır`), mühre "kaynak-denetimli, bizzat koşulmadı" yaz.
6. "TEMİZ / adet=0" iddiasını denetlenen araçla değil ayrı araçla doğrula (`find … | wc -l`): bozuk desenli araç da "temiz" yazar; bağımsız sayı mühre girer.
7. Sarıcı araçtan gelen sayıda çıktı JSON'unu okumak yetmez: tarama alanını kodundan oku (`DEFAULT_DIRS`), aynı alanı bizzat koş ve raporla kıyasla; kapsanmayan alanı ayrı ölç, bulgu SAYISIYLA 🟡 madde yap (kabul satırı alan sınırı öngörmediyse kapı düşmez — md.2).
8. Kapı testi ÜRETİLMİŞ artefaktı (aracın JSON'u) okuyorsa kaynağı bozmak testi kırmızıya döndürmez — test bayat artefaktı okur: mutasyonu iki adımda koş (kaynağı boz, ÖLÇÜM ARACINI yeniden koştur ki artefakt tazelensin, sonra test koşar); kapı araçtır, test onun aynasıdır. Artefakt git'te izlenmiyorsa temiz checkout'ta test araç koşulmadan patlar, not düş. Dosya-METNİ assert'i (`toContain('role="alert"')`) bozmayı görmez — aynı niteliğin başka kopyası yeşil tutar: tek kopyayı kaldırıp testin yeşil kaldığını göstererek zayıflığı kanıtla; DOM sorgusu kanıt sayılır, metin araması sayılmaz.

9. Kabul maddesi GİZLİLİK içeriyorsa ("ham cevap/kimlik çıktıya girmez") yasaklı-ANAHTAR listesine güvenme: üreticiye kanarya kaydı ver (`cevap: "gizli…"`, `kullanici_id: 99`), çıktı serileştirmesinde kanaryanın YOKLUĞUNU göster; hüküm sınıflarını da saf fonksiyonu çağırıp üret (KOTULESTI/OLCULMEDI).

## Mühür dosyası ve kapı üstünlüğü

1. YOK/` D` `.tur-faz-sonuc` "mühür yazılmadı" kanıtı DEĞİLDİR: betik tikleri uygulayıp `rm -f` ile tüketir (git-dışı, iz bırakmaz). Ayırt aracı roadmap'tir: `## [x]` başlığı + `- bitti:` satırı rapor mühür metniyle birebir örtüşüyorsa mühür yazılıp TÜKETİLMİŞTİR — kendin yazma (çift-tik riski), borç maddesi açma. Yalnız roadmap tiki YOKSA: kapıyı bizzat ölç, mührü tek satır kendin yaz, hijyen borcunu ACIK_SORUNLAR'a işle ve sıradaki promptun §2'sine 🔴 emir taşı ("karar yazılmadan kapanmaz; `cat` çıktısı rapora gömülür"). Ölçüt: mühür kararı öncesi roadmap satırı alıntılanmış.
2. Kapı üstünlüğü: `- kabul:` satırı bağlayıcı tek kapıdır. Kabul satırında olmayan atomik-iş eksiği `bitti`'yi engellemez; eksik iş ACIK_SORUNLAR'a 🟡 + sıradaki promptun §1b'sine taşınır.
2b. Kabul satırındaki SAYISAL-OLMAYAN bağlama maddesini test yeşiliyle doğrulanmış sayma: testler yardımcının kendisini çağırır, üretim çağıranı sıfır kalabilir. Bağımsız ölçüm: `grep -rn "<metot>" --include="*.py" <ürün dizinleri>`; çağıran 0 → kapı sağlanmamış, `devam`, eksik bağlama sıradaki promptun 1 numaralı işi. Ölçüt: mühürde grep sayısı.

## Sıradaki promptu yazarken

1. Roadmap `- dosyalar:` içindeki SAYILI adları (göç numarası gibi) metrik sayma: sıradaki fazın promptunu yazmadan ÖNCE numaralandırmanın GERÇEK durumunu ssh hedefinde ölç (`ls versions/ | sort | tail`); köprü bayat, roadmap dolu numarayı önerebilir → doğru boş numarayı prompta yaz, çakışmayı 🔴 madde + tek hedef kapı olarak taşı.
2. DOĞRULAMA hattının kendisi sahte-yeşil üretebilir: taşınabilir-olmayan bayrak patlayınca (ör. `head -c -1`) iki dosya BOŞ kalır, `cmp` boş==boş'tan rc=0 verir. Her ayırma sonrası `wc -c` ile iki tarafın boş-olmadığını göster, sonra `diff` koş; kanıt "aynı" kelimesi değil bayt sayısı + boş diff.
3. `sed` ayırması sınır satırını DA içerir → birleşik promptta `grep -n '^==='` üç işaretten her biri birebir sayılmalı.
4. ACTIVE_TURN.md'ye kopyayı yazmadan eski/yeni `^=== BLOK B` prefixini diff+md5 ile eşitle; tek karakter farkı tam-ücret cezası.

## FAZ kayması denetimi (kapıdan önce)

1. Mühürlemeden ÖNCE raporun FAZ_ID'sini devraldığın promptun `FAZ_ID:` satırıyla karşılaştır. Farklıysa: (a) işlenen fazın kapısını yine bağımsız ölç ve sağlandıysa ONUN mührünü yaz, mühür satırına sapmayı not düş; (b) atlanan fazın GERÇEKTEN yapılmadığını kendi ölçümünle kanıtla (kabul aracının yokluğu + kabul grep'lerinin 0 eşleşmesi — ssh hedefinde) ve bunu ACIK_SORUNLAR'a [TurN] maddesi olarak yaz; (c) "Sapmalar: Yok" iddiası çürümüş sayılır, defterde sapmayı açıkça kaydet; (d) sıradaki promptu roadmap sırasına döndür ve faz dışına çıkanı DUR-ve-BİLDİR ile uyar. Ölçüt: mühür satırında ve ACIK_SORUNLAR'da sapma kanıtı görünür.

## Geçmiş ölçüm kanıtları

Kalıp-emsal kayıtları (PROJED Tur150-155, PROJEF Tur195, PROJEC Tur142/144/146) aşağıdadır.

### Ölçüm kanıt kayıtları

## Yük/kirli ölçüm
- PROJED Tur155 inceleme (2026-09-14): yük 10.71/10 çekirdek; implementer iddiası `2130 passed in 50.38s`, bağımsız koşum `1 failed, 2129 passed in 301.17s`; düşen `test_e2e_report_export_contains_ai_purple_team` tam süitte PDF ucu 3×500, tek başına `1 passed in 7.33s`.
- Kalıp teyidi: Tur150 ve Tur154 incelemeleri sakin makinede `2128 passed, 0 failed` (~48s) ölçtü — sakin=geçerli, meşgul=kirli.
- Fixture izolasyonu (`tmp_path_factory` ile tmp DB/sunucu) önceki koşum kalıntısını dışladı; 500 (503 değil) render istisnasına işaret etti.

## Köprü modu
- PROJEF Tur195 inceleme (2026-09-14): commit `beaef34` local repoda YOK, sunucu HEAD'de; kapı `ssh` ile `8 passed, 0 failed, rc=0`, üç dosya md5 birebir; mutasyon (üretime yazma gerektirirdi) yeniden koşlmadı, `okuyucu.py` gövdesindeki `degistirilen`/`uyarilar.append` assert'leriyle denetlendi ve `.tur-faz-sonuc`a not düşüldü.

## Kanıt tamamlama
- PROJEC Tur142 inceleme (2026-09-14): rapor tam paket `pytest -q` sonucunu gömmemişti; inceleyici koştu → 1948 passed/26 skipped/0 failed; YAML mutasyonu (config dosyasına yazma gerektiriyordu, üretim koduna gerek yok) bizzat tekrar koşuldu: 1 failed → geri al → 3 passed, sha256 `9141c63d…` birebir.
- PROJEC Tur146 inceleme (2026-09-15, kod modu): F92 mutasyonu `tools/v3/daily_update.py` üretim kodunu değiştirmeyi gerektiriyordu; yeniden koşmak yerine `error_class` alanının kaynakta varlığı okundu ve rapordaki kırmızı logun `KeyError`/`F..F`/satır numaraları diskteki testlerle eşleştirildi → `F92 bitti` mührü ikame kanıtla yazıldı.

## Mühür/kapı
- PROJEC Tur144 inceleme (2026-09-14): `.tur-faz-sonuc` working tree'de ` D` durumundaydı; inceleyici `F90 bitti · …` satırını yeniden yazdı. F90'ın `- kabul:` satırı bizzat ölçülüp sağlandı (6 passed, sayaç==kova, sha256 korundu); roadmap atomik iş #1'in `runtime/` kalıcılaştırması kabul satırında olmadığı için faz kapandı, borç 🟡 madde olarak ACIK_SORUNLAR.md'ye yazıldı.
