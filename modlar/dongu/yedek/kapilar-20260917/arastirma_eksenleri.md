# Araştırma eksenleri (tur-arastir v1)

Her eksen ayrı bir taze oturumda, ayrı bir araştırmacı ajanla koşar. Eksenler
birbirini okumaz — çakışmayı Aşama 3'teki süzgeç temizler. Biçim sabittir:
`### <slug> · <başlık>` satırından sonraki metin o eksenin brifingidir.

### akademik · Literatür ve yöntem
Bu projenin çözdüğü problemin akademik karşılığı nedir? Alanın yerleşik yöntemleri,
ölçütleri ve tuzakları neler? Hakemli çalışmalar, ölçüt kümeleri (benchmark), standart
metrikler, tekrarlanabilirlik protokolleri ara. Projenin bugün elle/sezgisel yaptığı bir
şeyin literatürde adı konmuş bir yöntemi varsa onu öner. Her adayda makalenin/standardın
adı ve bağlantısı bulunmak zorundadır.
Kaçın: moda terimi kovalamak, projenin ölçeğine oransız yöntem önermek.

### islevsellik · Yetenek boşlukları
Bu sınıftaki olgun araçlar/ürünler hangi yetenekleri standart kabul ediyor da bu projede
yok? Karşılaştırılabilir en az üç aracı ada ada incele; belgelerinde duran özellik
listelerini çıkar ve bu projenin bugünkü yetenekleriyle farkını al. Her aday, farkı
kapatan tek oturumluk bir iş olmalı.
Kaçın: "X gibi olsun" demek; hangi özelliğin, niçin, hangi kullanıcı işini kolaylaştırdığı
yazılmalı.

### islemsel · Çalıştırma, dayanıklılık, gözlemlenebilirlik
Bu sistem üretimde nasıl davranır? Hata bütçesi, geri alma, sürüm yükseltme, göç (migration),
yedek ve geri yükleme tatbikatı, kayıt/iz/metrik üçlüsü, sağlık ucu, kaynak sınırları,
eşzamanlılık, yeniden deneme ve kesici (circuit breaker), zaman aşımı, idempotentlik.
Yerleşik kaynaklara dayan (SRE kitabı, OpenTelemetry, 12-Factor, ilgili RFC'ler).
Kaçın: projede zaten ölçülen bir şeyi yeniden ölçmek.

### tema-stil · Arayüz teması, tipografi, dil ve ergonomi
İki yarısı var. (a) Görsel: tema belirteçleri (token), renk karşıtlığı, karanlık/aydınlık
eşleşmesi, tipografik ölçek, boşluk düzeni, durum renklerinin anlamı, WCAG 2.2 erişilebilirlik
ölçütleri, klavye gezinmesi, ekran okuyucu. (b) Dilsel: terim sözlüğü tutarlılığı, hata
mesajı yazımı, CLI bayrak adlandırması, çıktı biçimi, yardım metinleri, Türkçe/İngilizce
karışımının düzeltilmesi.
Projenin arayüzü yoksa (kütüphane/işlem hattı) bu eksen CLI ergonomisine, log biçimine ve
belge yazımına odaklanır.
Kaçın: zevk beyanı. Her aday bir ölçüte bağlanmalı (karşıtlık oranı, terim sözlüğü uyumu,
bayrak adlandırma kuralı).

### kitap · Yerleşik mühendislik kaynaklarından ilkeler
Alanın kabul görmüş kitaplarını kaynak al ve ilkeyi bu projenin somut dosyasına indir.
Örnek çerçeveler: test ve tasarım (Beck, Feathers, Fowler), veri yoğun sistemler
(Kleppmann), alan modeli (Evans), okunabilirlik (Ousterhout), operasyon (Beyer/SRE),
güvenli yazılım (Viega/McGraw), yayın mühendisliği (Humble/Farley).
Her adayda: kitap adı + bölüm/ilke adı + o ilkenin bu projedeki tam karşılığı.
Kaçın: kitaptan alıntı dökmek. Uzun alıntı yasaktır; ilke kendi cümlenle yazılır.

### guvenlik · Tehdit modeli ve tedarik zinciri
Sır yönetimi, en az yetki, girdi doğrulama, bağımlılık güveni (SBOM, imza, sabitleme),
denetim izi, veri saklama ve silme, kimlik doğrulama sınırları. OWASP ve CWE karşılıklarını
ada ada ver. Projenin gerçekten maruz kaldığı yüzeye bak; genel güvenlik nasihati yazma.
Kaçın: projede olmayan bir bileşen için önlem önermek.

### veri-olcum · Veri kalitesi ve tekrarlanabilirlik
Girdi verisinin doğruluğu, tazeliği, bütünlüğü nasıl kanıtlanıyor? Şema evrimi, geriye dönük
düzeltme (restatement), zaman damgası tutarlılığı, örnekleme yanlılığı, sızıntı (leakage),
deterministik yeniden üretim, çıktı karşılaştırma (golden). Ölçüm altyapısının kendisi de
bu eksenin konusudur: aynı sayının iki yerde farklı çıkması bir fazdır.
Kaçın: modelleme/tahmin kalitesi tartışması; bu eksen veriyi ve ölçümü konu alır.
