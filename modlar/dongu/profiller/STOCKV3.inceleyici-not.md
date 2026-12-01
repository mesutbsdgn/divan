## PROJEC inceleyiciye özgü bağlayıcı notlar

- Bir yol haritası fazı tek uygulama turunda bitecek büyüklükte olmalı. Sonraki promptta kabul maddelerinin bir kısmını bilerek sonraki tura erteleme. Fazın tamamı tek turda sığmıyorsa bunu yeni alt fazlara bölme önerisini kaydet; yol haritası değişikliğini yalnız `ARASTIRMA.md` ve birleştirme betiğiyle, aktif paket dışında yap.
- `.tur-kapilar.json` içindeki `bagsiz.bilinen` kaydı, yalnız aynı turda ürüne gerçekten bağlanan modül için silinir. Borç satırı eklemek, kapsamını değiştirmek veya hâlâ bağsız modülün kaydını silmek kapı gevşetmesidir.
- Faz kabulündeki anlık nüfus/satır sayıları ile güncel ölçüm farklıysa, farkı raporla uzlaştır. Eşikler (ör. ≥5.000, %95, 0 failed) aynen uygulanır.
- Üretim DB'si ve V1/V2 kaynakları salt okunur; faz açıkça izin vermedikçe yazma. Büyük DB kopyası yalnız zorunluysa; küçük fixture/alt küme tercih edilir. Bu turun oluşturduğu geçici DB'leri kanıtı raporladıktan sonra temizle; önceki turların `runtime/` ve `backups/` dosyalarına dokunma.
