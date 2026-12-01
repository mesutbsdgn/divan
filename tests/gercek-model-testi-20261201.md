# Gerçek model testi — 1 Aralık 2026 (Divan 0.1.0)

Aynı görev (Türkçe `slugify` + pytest, yalnız iki dosya) iki modele `divan dagit` üzerinden verildi; ayrı, yalıtılmış git depolarında paralel koştu.

| | GPT-6 Luna (`divan dagit codex`) | DeepSeek v4.1 Flash (`divan dagit kod`) |
|---|---|---|
| Süre | 43 sn | 30 sn |
| Girdi / çıktı jetonu | 191.103 / 1.669 | 194.493 / 1.447 |
| Üretilen | `slug.py` (25 satır), `test_slug.py` (9 test) | `slug.py` (27 satır), `test_slug.py` (14 test) |
| Bağımsız doğrulama | pytest 9 geçti; 10 karşı örnek TAMAM | pytest 14 geçti; 10 karşı örnek TAMAM |
| Kapsam | yalnız iki yeni dosya, git geçmişi sağlam | yalnız iki yeni dosya, git geçmişi sağlam (4 araç çağrısı) |
| "dagit doğrulama" ⚠ | 0 | 0 |

Değerlendirme: ikisi de doğru ve kapsam içinde kaldı; DeepSeek daha hızlı ve daha çok test yazdı, Luna daha sade kod verdi. Luna'nın özeti "pytest eşdeğeri" dedi; bağımsız pytest koşusu gerçek geçişi doğruladı. Denetim kaydı (`ds_kayit`) DeepSeek koşusunda dizin dışı değişiklik göstermedi.
