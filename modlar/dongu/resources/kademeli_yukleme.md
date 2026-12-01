## 2. Kademeli Yükleme (Progressive Disclosure) Mimarisi

1. **Katman 1 (İndeksleme):** Yalnızca YAML frontmatter (`name`, `description`) bellektedir (~50 token).
2. **Katman 2 (Orkestrasyon):** Bu ana kılavuz (`SKILL.md`) yalnızca kullanıcı tur raporu verdiğinde veya prompt istediğinde açılır.
3. **Katman 3 (Kaynaklar & Şablonlar):** İhtiyaca göre, ayrı ayrı açılır — hepsi birden değil:
   - `resources/prompt_template.md` — yalnızca yeni prompt üretilirken.
   - `resources/state_manifest_template.md` — yalnızca `CURRENT_STATE.md` kurulurken/sıkıştırılırken.
   - `resources/otomatik_dongu.md` — **yalnızca** gözetimsiz döngü kurulurken/koşarken. Elle biçimde açılmaz.
   - `resources/inceleyici_talimat.md` — yalnızca inceleyici adaptörü çağrılırken.
   - `resources/kabul_kapisi_olcum_hijyeni.md` — yalnızca inceleyici kabul kapısını BAĞIMSIZ ölçerken (yük kontrolü, boş test, köprü modu, mühür hijyeni).
   - `resources/yol_haritasi_sablon.md` — yalnızca yeni bir yol haritası kurulurken (§1b).
   - `resources/yol_haritasi_uretim_promptu.md` — yalnızca bir projeye sıfırdan
     yol haritası kurdururken; plancı ajana verilecek promptu içerir.
4. **Katman 4 (Yardımcı Araçlar):** `scripts/sanitize_log.py` gibi betikler doğrudan kabukta çalıştırılır; ham loglar sohbete dökülmez.

---

