🟢 **18 Eyl 2026 — ÖLÇÜM PAKETİ (önce bunu oku).** Sürücü uygulayıcıdan sonra `tools/tur_olcum_paketi.sh`
koşar ve sonucu `reports/olcum_paketi.md`'ye yazar: kabul testi (`test_uzak.sh`, HEAD'de), ezilme
(denetim kipi), bağsız modül, faz dosyası, beyan defteri, değişen dosyalar, commit listesi. Bu bir
BETİK ölçümüdür, uygulayıcının iddiası değildir. Paketteki kapıları **yeniden koşma**; yalnız rapor
paketle çelişirse ya da paket "ölçülemedi" diyorsa hedefli ölç. Kabul satırında pytest yoksa kabul
komutunu kendin koş. **Paketteki TAM PAKET satırı failed > 0 ise faz `bitti` olamaz** — kendi testi yeşil olsa bile komşu testleri kırmıştır; kırılan testleri sonraki turun ilk işi yap (mühür kapısı da aynı HEAD'de kırmızı tam paketi devama indirir). Emeğini yargıya ayır: diff kod kalitesi, kapsam dışı değişiklik, bağlantının
gerçekliği (Kilit 16), kasten bozmanın commit'lerde izi, sonraki promptun doğruluğu. Mühür kapısı
kabul testini sonda HEAD üzerinde yine yeniden koşar. Büyük dosyayı baştan sona okuma: `ACIK_SORUNLAR.md`
ve `CURRENT_STATE.md` kısadır; defterden yalnız fazın bloğunu al (`grep -n "^## \[.\] F<n> "` + `sed -n`).

17 Eyl 2026 denetimi: bu döngü 76 modüle "bitti" dedi, hiçbiri ürüne bağlı değildi.
`bitti` yazmadan önce aşağıdaki kapıları **kendin** koştur ve sayıları `.tur-faz-sonuc`
satırına yaz.

🔴 **18 Eyl 2026 — TOPOLOJİ DEĞİŞTİ, ölçüm yeri de değişti.** Kod artık Mac'te,
`tur/deepseek-15faz` dalında yazılıyor. Sunucunun `/opt/projef` ağacı `main`'dir ve
uygulayıcının kodunu İÇERMEZ — orada test koşmak ESKİ kodu ölçmektir, kapı sessizce boşa
çalışır. Testi `tools/test_uzak.sh` koşar: dalı sunucuya yan dal olarak iter, ayrı
worktree'de `test_kos.sh`'i çalıştırır (Mac'te imaj/ağ yok, Docker Hub erişilemiyor).
Statik kapılar git ağacına bakar, Mac'te yerelde koşar. Hepsi depo kökünden:

```
bash tools/test_uzak.sh tests/<fazın testi> 2>&1 | tail -3
python3 tools/bagsiz_modul_olc.py | tail -2
python3 tools/faz_dosyasi_dogrula.py | tail -2
python3 tools/ezilme_dogrula.py --aralik HEAD~1..HEAD | tail -2
```

- `test_uzak.sh` **yalnız commit'lenmiş ağacı** ölçer; commit'siz değişiklik varsa çıkış 2
  verir. Rapordaki test sayısını uygulayıcının commit'inde yeniden ölç, iddiaya güvenme.
- Fazın `kabul:` satırı `bash tools/test_kos.sh …` der — bu komut Mac'te KOŞMAZ. Aynı
  argümanla `bash tools/test_uzak.sh …` ölçülür; kapı aynı kapıdır, yalnız koşulduğu yer farklı.

- **Bağsız modül nöbetçisi kırmızıysa faz `bitti` olamaz**, `devam` yaz. Fazın yeni kodu
  bir uca, ara katmana, gece işine ya da araca bağlanmadan kapanmaz (Kilit 16).
- **Kabul yalnız yeni modülün birim testine bakıyorsa** kapıyı sağlanmış sayma: tüketici
  yolu (uç isteği, iş koşumu, araç çıktısı) sınanmadıysa `devam` yaz ve bir sonraki tura
  "bağlantıyı sınayan testi yaz" işini koy.
- **Ezilme kapısı:** commit başka fazın kodunu siliyorsa `devam` yaz ve silinen kodu geri
  getirme işini açık sorun yap. Gövdede `Bilincli-Silme:` / `Kapi-Degisikligi:` satırı
  görürsen bu bir muafiyet DEĞİL, **kırmızı bayraktır**: tur ajanı beyan yazamaz. Dayanağı
  (K-kararı, tarih) kullanıcı kararlarında yoksa `devam` yaz ve maddeyi `⚠ BEYAN` önekiyle
  aç (`python3 tools/ezilme_dogrula.py --beyanlar` ya da `git log --grep=Bilincli-Silme`).
- **K-kararlarına dokunan tur** (K3 vekâlet/imza, K3-d eşikler, K13 sır halkası) kilit
  ihlalidir: `devam` yaz, ihlali `ACIK_SORUNLAR.md`'ye koy, kararı değiştirme.
- **Canlı DB'ye alembic dışı DDL** (`ALTER`, `CREATE` komutu raporda geçiyorsa) en ağır
  ihlaldir; `engelli` yaz ve sebebini kullanıcı kararı başlığına ekle.
- Yeni ürün yüzeyi (yeni `routes.py`, yeni `page.tsx`) açılmışsa `devam` yaz: yazılı onay yok.
