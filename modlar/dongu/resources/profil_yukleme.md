# Profil yükleme — 5.40.0

Profili kullanan komutlar `scripts/profil-yukle.sh` içindeki
`tur_profil_yukle DOSYA` kapısından geçer. Dilbilgisi doğrulayıcısı
`scripts/profil-dogrula.py` dosyayı bir kez okur. Kabuk yalnız o okumanın
snapshot'ını yükler; doğrulamadan sonra özgün dosyayı yeniden açmaz.
İzin/sahiplik uyarısı aynı açık dosyanın `fstat` sonucundan verilir.

Varsayılan `TUR_PROFIL_KATI=zorla`: bir satır bile uygun değilse hiçbir atama
yüklenmez; stderr'e `dosya:satır: sebep`, çıkışa `2` döner. Mesajlar profil
değerlerini içermez. Yükleyici çağıranın `allexport` durumunu korur.

Dilbilgisi: boş satır, `# yorum`, isteğe bağlı `export ` ile
`[A-Z_][A-Z0-9_]*=DEĞER`. Değer tek/çift tırnakla çevrili veya tırnaksız tek
sözcük olabilir; sonunda ` # yorum` olabilir. Boş değer de kabul edilir.
Genişletmeler `$HOME`, `${HOME}`, `$TUR_*`, `${TUR_*}`,
`${TUR_*:-varsayılan}` ile sınırlıdır. Backtick, komut/süreç ikamesi,
`;`, boru/zincir, yönlendirme, satır devamı, eval/source/nokta komutu
reddedilir. Birden fazla satıra yayılan değerler kabul edilmez.

Geçiş kipleri açıkça ortamdan seçilir:

```bash
TUR_PROFIL_KATI=uyar bin/tur yol PROJE
TUR_PROFIL_KATI=uyar bin/tur doktor --ozet
```

`uyar` aynı ihlalleri bildirir ve eski kabuk davranışıyla yükler. `kapali`
dilbilgisi denetimini atlar; izin/sahiplik uyarısını korur. Bu iki kip profil
kodunu çalıştırabilir. Profiller kendi başına bu geçişi etkinleştiremez:
kapı dosyayı yüklemeden önce çağıran ortamın kipini okur.

18 Ekim 2026 taramasında 16 gerçek profilin 9'u katı kipte geçti.
Şu 7 dosya için değerler korunarak `TUR_PROFIL_KATI=uyar` geçişi gerekir:

| Profil | Katı kiple uyuşmayan yapı (değerler gösterilmez) |
|---|---|
| PROJEA | Komut dizesinde boru/zincir |
| PROJEB | Çok satırlı değer |
| PROJEG | Komut dizeleri, çok satırlı değer, koşullu kabuk kodu/komut ikamesi |
| PROJEF | Komut dizeleri, çok satırlı değer |
| PROJEE | İzin dışı değişken genişletmesi, çok satırlı değer |
| PROJED | Çok satırlı komut değeri |
| PROJEC | Atama dışı koşullu kabuk satırı |

Kesin güncel sonuç `python3 -I scripts/profil-dogrula.py --denetle
profiller/PROJE.env` ile ölçülür. Toplu ham tarama ve test sonucu bu turun
`.rapor-gecici/4-sol-ikinci-tur.md` raporundadır.

`profil-yukle-test.py` 16 gerçek profil için eski/yeni `env -0` eşitliğini
ölçer. Ağ ve anahtar okumasını önlemek üzere iç içe `gh` ve `bash` çağrıları
her iki tarafta aynı yerel sahteyle sınırlandırılır. Bu, gerçek dış servis veya
anahtar yükleme davranışının ölçümü değildir.
