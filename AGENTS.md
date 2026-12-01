# Divan — ajanlar için kısa not

Bu klasör **Divan** (EN: Diwan) skill'idir. Hangi yapay zekâ ajanı olursun (Claude, Codex, Gemini/Antigravity, OpenCode, OpenClaw…) fark etmez: talimatın tamamı [`SKILL.md`](SKILL.md) dosyasındadır; önce onu oku.

- Tek komut: `divan <dagit|dongu|koru> …` (`diwan` aynı; EN modlar: `route|loop|guard`). Yardım: `divan yardim`.
- Sağlık: `divan doktor`. Güncelleme bildirimi: çıktıda `[DIVAN-GUNCELLEME]` görürsen kullanıcıya ilet.
- Güvenlik: askeri/mevzuat içerik yalnız Claude, GPT ya da Gemini ile işlenir; sır içeren istem modele gitmez.
- Bu klasörde değişiklik yaparsan: `python3 -I -m pytest -q tests` ve `(cd modlar/dagit && python3 -I -m pytest -q tests)` çalıştır; commit mesajı Türkçe.
