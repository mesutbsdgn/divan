# Skill-Koru

AI ajan **skill**'lerini ve eklentilerini kurmadan önce (ve kurulu olanları periyodik olarak) kötü niyetli desenler,
prompt injection, veri sızdırma ve tedarik zinciri riskleri açısından taramak için **izole, tekrarlanabilir bir kurulum**.

Tarama motoru [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector)'dır (Apache-2.0). Skill-Koru onu kopyalamaz:
sabit bir sürüme (`v2.12.0`, tam commit SHA ile) kilitleyip bu klasöre özel bir sanal ortamda (`.venv`) çalıştırır.
Sisteminizin Python'una ve diğer araçlarınıza dokunmaz. Üstüne şunları ekler: toplu/paralel tarama, sembolik bağ
tekilleştirme, gürültüyü ayıran özet tablosu ve bir öz-test.

> Bu depo NVIDIA ile bağlantılı değildir. Ayrıntı: [NOTICE.md](NOTICE.md).

## Gereksinimler
- macOS/Linux, [uv](https://docs.astral.sh/uv/) (`brew install uv`)
- Python 3.12 (uv gerekirse indirir)

## Kurulum ve doğrulama
```bash
./install.sh     # izole .venv + sabit sürüm
./selftest.sh    # bilerek zehirlenmiş (zararsız) örneği tarayıp yakalandığını doğrular
```

## Tarama
```bash
cp targets.example.txt targets.txt        # taranacak dizinleri düzenleyin
./scan.sh                                 # targets.txt'teki dizinler (her biri tek skill)
./scan.sh --each ~/.agents/skills         # dizinin HER alt dizinini ayrı skill olarak tara
./scan.sh --each --jobs 8 ~/skills        # paralel tarama sayısı (varsayılan 4)
./scan.sh --llm ./skill-dizini            # LLM semantik analizi de (içerik seçtiğiniz sağlayıcıya gider)
```
- Varsayılan mod `--no-llm`'dir: yalnız statik analiz, içerik dışarı gitmez.
- Sembolik bağlar çözülür; aynı gerçek dizin bir kez taranır.
- Bir skill statik modda yaklaşık 5 sn sürer (47 skill ≈ 10 dk, 6 paralel).
- Raporlar `reports/` altına JSON olarak, özet `reports/SUMMARY.md` olarak yazılır. Bu klasör **git'e girmez**: raporlar
  yerel yolları ve skill içeriğinden parçalar içerebilir.

## Sonuçları nasıl okumalı
Statik tarayıcılar gürültülüdür; skor tek başına "kötü niyetli" demek değildir. `summarize.py` bulguları ikiye ayırır:

- **İçerik bulgusu:** prompt injection, veri sızdırma, tehlikeli kod, yetki yükseltme, tedarik zinciri…
- **Kapsam uyarısı** (`analysis-evasion`): yalnızca "dosya tam taranamadı" demektir; kötü niyet göstermez.

Sık görülen yanlış pozitifler (gerçek taramalarda gözlendi):
- Kod örneklerindeki HTML yorumları (`<!-- … -->`) → "Hidden Instructions"
- Uzun markdown referansları → "Whitespace Padding", "Context Window Stuffing"
- Saldırıları anlatan güvenlik dokümanları (ör. "override security") → "Instruction Override"
- Derlenmiş `__pycache__/*.pyc` dosyaları → okunamadığı için yüksek güvenle işaretlenir; skill dizininden silin
- Başka ajanları/alt süreçleri bilerek çalıştıran orkestrasyon skill'leri → "Tool Misuse", "Dangerous Code Execution"

Gerçekten bakılması gerekenler: `shell=True` ile dışarıdan gelen komut çalıştıran betikler, `curl | bash`, gizli
sıfır genişlikli karakterler, skill'in anlattığı amaçla uyuşmayan ağ/dosya erişimi. Şüpheli bulguyu kaynağında kendiniz doğrulayın.

## Güvenlik notları
- `--llm` kullanırsanız sağlayıcı anahtarını ortam değişkeniyle verin; anahtarı bu depoya yazmayın.
- Temiz sonuç "güvenli" demek değildir; statik tarama her şeyi yakalamaz.
- Sürümü güncellemek için `install.sh` içindeki `PIN_TAG` ve `PIN_SHA` değerlerini birlikte değiştirin ve `NOTICE.md`'yi güncelleyin.

## Lisans
Bu depodaki betikler MIT lisanslıdır ([LICENSE](LICENSE)). SkillSpector'ın kendisi Apache-2.0 lisanslıdır.
