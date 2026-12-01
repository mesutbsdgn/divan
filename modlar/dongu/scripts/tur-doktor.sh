#!/usr/bin/env bash
# tur-doktor.sh — dongu (eski ad: tur) sağlık denetimi.
#
# Tanımlı BÜTÜN profilleri tarar; her projenin köprüsünü, dalını, işaretçisini ve
# adaptörlerini denetler; sonra projeler ARASI çakışmaları arar (aynı dizin, iç içe
# dizin, aynı proje adı, aynı dal). Hiçbir şeyi değiştirmez — yalnız okur ve
# düzeltme komutunu yazar.
#
#   tur-doktor                bütün profiller
#   tur-doktor PROJEA PROJEF   yalnız bunlar
#   tur-doktor --ozet         yalnız özet tablo + HATA listesi (kısa)
#   tur-doktor --json         makine okunur çıktı (araç/CI için)
#   tur-doktor --hata         yalnız HATA satırları
#   tur-doktor --kurulum      yalnız kurulum denetimi (PATH, ajan bağlantıları)
#
# Çıkış kodu: 0 temiz (uyarı olabilir) · 1 en az bir HATA var
set -uo pipefail
_TUR_KAYNAK="${BASH_SOURCE[0]}"
while [ -L "$_TUR_KAYNAK" ]; do
  _TUR_BAG=$(readlink "$_TUR_KAYNAK") || exit 2
  case "$_TUR_BAG" in /*) _TUR_KAYNAK="$_TUR_BAG";;
    *) _TUR_KAYNAK="$(dirname "$_TUR_KAYNAK")/$_TUR_BAG";; esac
done
export TUR_BECERI_KOK="${TUR_BECERI_KOK:-$(cd "$(dirname "$_TUR_KAYNAK")/.." && pwd -P)}"
. "$TUR_BECERI_KOK/scripts/profil-yukle.sh" || exit 2
PROFILLER="${TUR_PROFILLER:-$TUR_BECERI_KOK/profiller}"
MOD=tam; ADLAR=()
for a in "$@"; do
  case "$a" in
    --ozet) MOD=ozet;; --json) MOD=json;; --hata) MOD=hata;; --kurulum) MOD=kurulum;;
    --*) echo "bilinmeyen bayrak: $a" >&2; exit 2;;
    *) ADLAR+=("$a");;
  esac
done
set -- "${ADLAR[@]+"${ADLAR[@]}"}"
VERI=""
if ! VERI=$(mktemp) || [ -z "$VERI" ] || [ ! -f "$VERI" ]; then
  echo "doktor: geçici dosya oluşturulamadı; denetim başlatılmadı" >&2
  exit 2
fi
trap '[ -n "$VERI" ] && [ -f "$VERI" ] && rm -f -- "$VERI"' EXIT

# Profilleri alt kabukta sourceleyip değerleri TSV olarak dök ($HOME açılmış hâlde).
for f in "$PROFILLER"/*.env; do
  [ -e "$f" ] || continue
  ad=$(basename "$f" .env)
  if [ $# -gt 0 ]; then
    istendi=0
    for s in "$@"; do [ "$s" = "$ad" ] && istendi=1; done
    [ "$istendi" = 1 ] || continue
  fi
  (
    tur_profil_yukle "$f" || exit 2
    kok="${TUR_KOK:-}"; kok="${kok/#\$HOME/$HOME}"
    printf '%s\t' "$ad" "${TUR_PROJE:-}" "$kok" "${TUR_FAZ:-}" "${TUR_IZINLI_YOLLAR:-}" \
      "${TUR_MOD:-kod}" "${TUR_ETKIN:-1}" "${TUR_UYGULAYICI_RUNNER:-}" \
      "${TUR_INCELEYICI_RUNNER:-}" "${TUR_SURUCU:-}" "${TUR_YOL_HARITASI:-}" \
      "${TUR_UYGULAYICI_MODEL:-}" "${TUR_MAX:-}" "${TUR_IZIN:-}" \
      "${TUR_KAPI_ZORUNLU:-1}" "${TUR_BAGLANTI_ZORUNLU:-1}" "${TUR_KAPI_NOT:-}" \
      "${TUR_KAPI_DURUM:-}" "${TUR_KAPI_TUR_SONU:-}"
    printf '\n'
  ) >> "$VERI" || exit 2
done

[ -s "$VERI" ] || { echo "denetlenecek profil yok ($PROFILLER)" >&2; exit 1; }

TUR_IKILI="$TUR_BECERI_KOK/scripts/tur-ikili.py" TUR_PROFILLER="$PROFILLER" \
PROFILLER="$PROFILLER" TUR_DOKTOR_MOD="$MOD" python3 - "$VERI" <<'PY'
import collections, hashlib, json, os, pathlib, re, subprocess, sys

VERI = pathlib.Path(sys.argv[1])
KOK_SKILL = pathlib.Path(os.environ.get("TUR_BECERI_KOK") or pathlib.Path(os.environ.get("PROFILLER")).parent)  # 5.35.0: profil klasörü başka yerdeyse de doğru
sys.dont_write_bytecode = True
sys.path.insert(0, str(KOK_SKILL / "scripts"))
from rapor_rolu import uygulayici_raporlari
YH = KOK_SKILL / "scripts" / "yol-haritasi.py"

ALANLAR = ("ad proje kok faz izinli mod etkin uygulayici inceleyici surucu "
           "yolharitasi model max izin kapi baglanti kapinot kapidurum kapisonu").split()

def kos(*a, cwd=None):
    try:
        r = subprocess.run(a, cwd=cwd, capture_output=True, text=True, timeout=20)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except Exception as e:
        return 99, "", str(e)

projeler = []
for satir in VERI.read_text(encoding="utf-8").splitlines():
    p = satir.split("\t")
    if len(p) < len(ALANLAR):
        continue
    projeler.append(dict(zip(ALANLAR, p)))

HATA, UYARI, KURULMAMIS = [], [], []
MOD = os.environ.get("TUR_DOKTOR_MOD", "tam")
_GERCEK_STDOUT = sys.stdout
if MOD in ("ozet", "json", "hata", "kurulum"):
    sys.stdout = open(os.devnull, "w")   # ayrıntıyı sustur; sonda yalnız istenen basılır
PROJE_SATIR = {}                          # proje -> ekrana basılacak satırlar
PROJE_DURUM = {}                          # proje -> "temiz|uyarı|hata|kilitli|kurulmamış"

def hata(ad, mesaj, cozum=""):
    HATA.append((ad, mesaj, cozum))

def uyari(ad, mesaj, cozum=""):
    UYARI.append((ad, mesaj, cozum))

def tur_no(ad):
    m = re.search(r"_Tur0*(\d+)_", ad)
    return int(m.group(1)) if m else None

# Kosan donguleri bir kez topla
_, ps, _ = kos("bash", "-lc", "pgrep -fl '^bash .*scripts/tur-dongu' || true")
kosanlar = ps

print("═" * 74)
print(f"dongu sağlık denetimi · {len(projeler)} profil")
print("═" * 74)

for pr in projeler:
    ad, kok = pr["ad"], pr["kok"]
    satirlar = []
    d = pathlib.Path(kok) if kok else None

    if pr["etkin"] == "0":
        print(f"\n▸ {ad}\n    · KİLİTLİ (TUR_ETKIN=0) — denetlenmedi")
        continue

    # --- profil alanları
    for alan, isim in (("proje", "TUR_PROJE"), ("kok", "TUR_KOK"), ("izinli", "TUR_IZINLI_YOLLAR")):
        if not pr[alan]:
            hata(ad, f"{isim} tanımsız", f"düzenle: {os.environ['PROFILLER']}/{ad}.env")

    if not kok:
        print(f"\n▸ {ad}\n    ✗ TUR_KOK yok")
        continue

    if not d.is_dir():
        # Hic kurulmamis profil ARIZA degildir; yalniz o projeyi baslatmaya
        # kalkarsan engeldir. Kullanmadigin 7 profil "hata" diye listelenirse
        # denetim raporu gurultuye doner ve okunmaz olur.
        KURULMAMIS.append((ad, kok))
        print(f"\n▸ {ad}\n    · kurulmamış (worktree yok) → tur-baslat --kur {ad}")
        continue

    # --- git
    rc, _, _ = kos("git", "rev-parse", "--is-inside-work-tree", cwd=kok)
    if rc != 0:
        hata(ad, f"git deposu değil: {kok}")
        print(f"\n▸ {ad}\n    ✗ git deposu değil")
        continue
    _, dal, _ = kos("git", "branch", "--show-current", cwd=kok)
    _, sha, _ = kos("git", "rev-parse", "--short", "HEAD", cwd=kok)
    _, kirli, _ = kos("git", "status", "--porcelain", cwd=kok)
    kirli_n = len([x for x in kirli.splitlines() if x.strip()])
    pr["dal"] = dal
    _, _gc, _ = kos("git", "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=kok)
    pr["repo"] = os.path.realpath(_gc) if _gc else ""

    if not dal:
        hata(ad, f"detached HEAD ({sha}) — döngü dal adı olmadan koşmaz",
             f"git -C {kok} checkout <dal>")
        satirlar.append(f"✗ dal: DETACHED HEAD ({sha})")
    elif dal in ("main", "master") and pr["mod"] != "kopru":
        hata(ad, f"'{dal}' üzerinde gözetimsiz döngü koşmaz",
             f"ayrı dal aç: git -C {kok} checkout -b claude/{ad.lower()}-tur-dongu")
        satirlar.append(f"✗ dal: {dal} (döngü reddeder)")
    else:
        satirlar.append(f"· dal: {dal or '(kopru)'} @ {sha} · {kirli_n} kirli dosya")

    # Kosu dali TABAN dalin gerisindeyse dongu BAYAT dosyalarla calisir. Olculdu
    # 11 Eyl 2026, PROJED: dal 5 commit geriydi, yol haritasi 45 yerine 16 faz
    # gorunuyordu, inceleyici "sira faz kalmadi" deyip gece boyu hic tur kosmadi.
    # Birlestirme INSAN karari oldugu icin bu yalnizca UYARIDIR.
    if dal and dal not in ("main", "master"):
        _taban = os.environ.get("TUR_TABAN_DAL") or ""
        if not _taban:
            for _c in ("main", "master"):
                if kos("git", "rev-parse", "--verify", _c, cwd=kok)[0] == 0:
                    _taban = _c; break
        if _taban:
            _rc, _sayi, _ = kos("git", "rev-list", "--left-right", "--count",
                                f"{_taban}...HEAD", cwd=kok)
            if _rc == 0 and "\t" in _sayi:
                _geri, _ileri = (int(x) for x in _sayi.split("\t")[:2])
                if _geri:
                    uyari(ad, f"dal '{dal}' taban '{_taban}' dalının {_geri} commit "
                              f"GERİSİNDE — döngü bayat dosyalarla koşabilir",
                          f"tazele:  git -C {kok} merge {_taban}   "
                          f"(birleştirme insan kararıdır, döngü yapmaz)")
                    satirlar.append(f"⚠ dal {_geri} commit geride ({_taban})")

    # --- köprü
    prompts, reports = d / "prompts", d / "reports"
    aktif = prompts / "ACTIVE_TURN.md"
    if not prompts.is_dir() or not reports.is_dir():
        hata(ad, "köprü dizinleri eksik (prompts/ reports/)",
             f"mkdir -p {kok}/prompts {kok}/reports")
        satirlar.append("✗ köprü: prompts/ veya reports/ yok")
    elif not aktif.is_file() or aktif.stat().st_size == 0:
        hata(ad, "prompts/ACTIVE_TURN.md yok ya da boş — döngü başlamaz",
             "ilk turu Biçim 1 ile elle kur")
        satirlar.append("✗ köprü: ACTIVE_TURN.md yok/boş")
    else:
        # işaretçi tazeliği
        raporlar = [f.name for f in uygulayici_raporlari(reports, pr['proje'])]
        nolar = [n for n in (tur_no(x) for x in raporlar) if n]
        son = max(nolar) if nolar else 0
        icerik = aktif.read_text(encoding="utf-8", errors="replace")
        # Surucunun yontemi: once isaretci mi (kucuk dosya, icinde prompt yolu),
        # sonra bayt bayt esitlik, en son tum metinde regex. Blok A ile baslayan
        # promptlarda tur numarasi ilk 400 baytta GECMEZ (olculdu: PROJEF).
        pno = None
        if len(icerik) < 2048:
            mh = re.search(r"prompts/([A-Za-z0-9_.-]+\.md)", icerik)
            if mh and "ACTIVE_TURN" not in mh.group(1):
                pno = tur_no(mh.group(1))
        if pno is None:
            for f in prompts.glob(f"{pr['proje']}_*_Tur*.md"):
                if f.name == "ACTIVE_TURN.md":
                    continue
                try:
                    if f.read_bytes() == aktif.read_bytes():
                        pno = tur_no(f.name)
                        break
                except Exception:
                    pass
        if pno is None:
            m = re.search(r"Tur0*(\d+)", icerik)
            pno = int(m.group(1)) if m else None
        if pno is None:
            uyari(ad, "ACTIVE_TURN.md içinde tur numarası okunamadı")
            satirlar.append(f"⚠ işaretçi: tur numarası okunamadı · son rapor Tur{son:02d}")
        elif pno <= son:
            hata(ad, f"işaretçi hizasız: ACTIVE_TURN Tur{pno:02d}, son rapor Tur{son:02d} — "
                     f"sonraki tur promptu üretilmemiş, döngü başlamaz",
                 f"tur baslat bunu kendiliğinden onarır (faz da aynı yolu kullanır). Yalnız hizalayıp durmak için: "
                 f"tur devral {ad}")
            satirlar.append(f"✗ işaretçi: Tur{pno:02d} hizasız (son rapor Tur{son:02d})")
        else:
            satirlar.append(f"· işaretçi: Tur{pno:02d} taze (son rapor Tur{son:02d})")

        # ikiz rapor (kanonik + konulu ad aynı tur için)
        # Grup anahtari PROJE ONEKI + tur numarasi olmali. Yalniz numaraya bakinca
        # ayni dizinde yasayan iki farkli projenin raporlari ikiz sanilir
        # (olculdu: projec.v3 icinde PROJEJ_* ve PROJEC_* raporlari).
        gruplar = collections.defaultdict(list)
        for f in uygulayici_raporlari(reports, pr['proje']):
            n = tur_no(f.name)
            onek = f.name.split("_")[0]
            if n and onek == pr["proje"]:
                gruplar[(onek, n)].append(f)
        # ONARILMIS ikizi uyari sayma. Olcut onarim betiginkiyle AYNI olmali:
        # surucunun dosyasi (kullanim tablosunu tasiyan) hala kisa kalmissa sorun var.
        def _tablo(f):
            try:
                return "Tur kullanımı (otomatik)" in f.read_text(encoding="utf-8", errors="replace")
            except Exception:
                return False
        def _onarilmis(f):
            try:
                return "_(ikiz rapor onarımı:" in f.read_text(encoding="utf-8", errors="replace")
            except Exception:
                return False
        bozuk = []
        for (_, n), fs in gruplar.items():
            if len(fs) < 2 or any(_onarilmis(f) for f in fs):
                continue
            surucun = [f for f in fs if _tablo(f)]
            hedef = surucun[0] if len(surucun) == 1 else min(fs, key=lambda f: f.stat().st_size)
            kaynak = max((f for f in fs if f != hedef), key=lambda f: f.stat().st_size)
            fark = kaynak.stat().st_size - hedef.stat().st_size
            if fark >= 200:
                bozuk.append((n, hedef.stat().st_size, kaynak.stat().st_size, fark))
        if bozuk:
            n, kucuk, buyuk, _ = max(bozuk, key=lambda x: x[3])
            uyari(ad, f"{len(bozuk)} turda onarılmamış ikiz rapor (en büyük fark Tur{n}: "
                      f"{kucuk} B / {buyuk} B) — inceleyici kısa olanı doğrulamış olabilir",
                  f"tur onar {ad}   (önce kuru çalışma, sonra --uygula)")
            satirlar.append(f"⚠ onarılmamış ikiz: {len(bozuk)} tur")

        # PREFIX FREEZE — Blok A turlar arasinda bayt bayt ayni kalmali (SKILL §5).
        # Kirildigi tur cache'siz faturalanir; olculmus vaka 5 tur (7 Eyl 2026).
        adli = sorted((f for f in prompts.glob(f"{pr['proje']}_*_Tur*.md")
                       if f.name != "ACTIVE_TURN.md"),
                      key=lambda f: tur_no(f.name) or 0)[-6:]
        if len(adli) >= 2:
            imzalar, marker_yok = [], []
            for f in adli:
                try:
                    ham = f.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                parca = re.split(r"(?m)^=== BLOK B", ham, maxsplit=1)
                if len(parca) == 1:
                    marker_yok.append(f.name)
                    continue
                blok_a = parca[0]
                blok_b_boyut = len(("=== BLOK B" + parca[1]).encode("utf-8"))
                imzalar.append((tur_no(f.name) or 0,
                                hashlib.md5(blok_a.encode("utf-8")).hexdigest()[:10],
                                len(blok_a.encode("utf-8")), blok_b_boyut, f.name))
            # 5.14.0 — YALNIZ DUZELTILEBILIR OLANI BILDIR. Ayraci olmayan ESKI
            # promptlar tarihtir; tuketilmis bir turu geriye donuk duzeltmek
            # cache'i geri getirmez. Anlamli olan: bicim duzeltildikten SONRA
            # yeniden bozulmus mu? Bu yuzden yalnizca ayracli EN YENI prompttan
            # daha yeni olan ayracsizlar sayilir. Olculdu 11 Eyl 2026, PROJED:
            # aktif prompt kanonik bicime gecirildi ama kapi 5 tarihi promptu
            # gostermeye devam etti — gercek bir yeni bozulma bu gurultunun
            # icinde gorunmez olurdu.
            _son_ayracli = max((n for n, *_ in imzalar), default=-1)
            marker_yok = [f for f in marker_yok if (tur_no(f) or 0) > _son_ayracli]
            if marker_yok:
                uyari(ad, f"{len(marker_yok)} promptta '=== BLOK B' ayracı yok "
                          f"(ör. {marker_yok[-1][:52]}) — prefix dondurulamaz",
                      "prompt şablonu: resources/prompt_template.md")
                satirlar.append(f"⚠ blok ayracı yok: {len(marker_yok)} prompt")
            if imzalar:
                # Olculen sey imza SAYISI degil, DEGISIM SAYISI (gecis noktasi).
                # SKILL §5 bilincli "Blok A surum yukseltmesi"ne izin verir: gerekcesi
                # rapora yazilir, sonraki turlar yeni metni bayt bayt kullanir. Tek
                # gecis bunun imzasidir; iki ve ustu kayma demektir. Eski olcut (imza
                # sayisi > 1) mesru bir yukseltmeyi 6 tur boyunca kapi gibi tutuyordu.
                gecisler = [(a, b) for a, b in zip(imzalar, imzalar[1:]) if a[1] != b[1]]
                # Onemli olan GECMISTE kac kez degistigi degil, SU AN duragan olup
                # olmadigi. Son 3 tur ayni imzayi tasiyorsa kayma bitmistir; kapiyi
                # kapali tutmak dogru davranan projeyi cezalandirir (olculdu 11 Eyl
                # 2026, PROJEF: iki mesru duzeltme — yeni kilit maddesi ve Blok
                # A'dan tur numaralarinin cikarilmasi — sonra Tur115-117 sabit).
                _duragan = len({s for _, s, _, _, _ in imzalar[-3:]}) == 1 and len(imzalar) >= 3
                # A→B→A: gecici sapma geri alinmis, son 2 tur pencerenin ilk (kanonik)
                # imzasina donmus. Bu kayma degil onarimdir; kapiyi kapali tutmak
                # duzelten projeyi 3. tura kadar kilitler, ama 3. tur ancak kapi
                # acilinca kosabilir (olculdu 23 Eyl 2026, PROJEC: Tur346-347'de
                # Blok A'ya tek bos satir girdi, Tur348'de geri alindi, Paket 06
                # rc=4 ile hic tur kosmadan durdu).
                _geri_dondu = (len(imzalar) >= 3 and not _duragan
                               and imzalar[-1][1] == imzalar[-2][1] == imzalar[0][1])
                if _geri_dondu and len(gecisler) >= 2:
                    son = imzalar[-1]
                    uyari(ad, f"Blok A geçici olarak saptı ({len(gecisler)} geçiş) ama son 2 tur "
                              f"kanonik imzaya döndü ({son[1]}) — kayma onarılmış",
                          "Bundan sonraki turlar bu metni bayt bayt aynen kullanmalı.")
                    satirlar.append(f"⚠ Blok A: kanonik imzaya dönüldü ({son[1]})")
                elif len(gecisler) >= 2 and not _duragan:
                    ilk, son = imzalar[0], imzalar[-1]
                    hata(ad, f"BLOK A KAYIYOR: son {len(imzalar)} turda {len(gecisler)} kez "
                             f"değişti (Tur{ilk[0]}={ilk[1]} → Tur{son[0]}={son[1]}) — "
                             f"önbellek her değişimde kırıldı",
                         "Blok A'yı sabitle: awk '/^=== BLOK B/{exit} {print}' "
                         "prompts/ACTIVE_TURN.md | md5   — bu md5 her turda aynı olmalı")
                    satirlar.append(f"✗ Blok A: {len(gecisler)} kez değişti (donmamış)")
                elif gecisler and _duragan:
                    son3 = imzalar[-1]
                    uyari(ad, f"Blok A geçmişte {len(gecisler)} kez değişti ama son 3 turdur "
                              f"sabit ({son3[1]}) — kayma durmuş, önbellek yeniden ısınıyor",
                          "Değişiklikler bilinçliyse gerekçeyi rapora yaz; bundan sonraki "
                          "turlar bu metni bayt bayt aynen kullanmalı.")
                    satirlar.append(f"⚠ Blok A: kayma durmuş, son 3 tur sabit ({son3[1]})")
                elif len(gecisler) == 1:
                    onc, sonr = gecisler[0]
                    uyari(ad, f"Blok A sürüm yükseltmesi: Tur{onc[0]}={onc[1]} → "
                              f"Tur{sonr[0]}={sonr[1]} — o tur önbelleksiz faturalandı",
                          "Bilinçliyse gerekçeyi rapora yaz; bundan sonraki turlar yeni "
                          "metni bayt bayt aynen kullanmalı. Değilse eski metne dön.")
                    satirlar.append(f"⚠ Blok A: Tur{sonr[0]}'da yükseldi ({sonr[1]} · {sonr[2]} B)")
                else:
                    satirlar.append(f"· Blok A: donmuş ({imzalar[-1][1]} · {imzalar[-1][2]} B)")
                # Boyut kapisi: Blok B <= 6 KB, toplam <= 9 KB (SKILL §3)
                sonu = imzalar[-1]
                if sonu[3] > 6144 or (sonu[2] + sonu[3]) > 9216:
                    uyari(ad, f"prompt büyük: Blok B {sonu[3]} B (tavan 6144), "
                              f"toplam {sonu[2] + sonu[3]} B (tavan 9216)",
                          "Blok B'de tekrar var: dosya listesi, sayaçlar ve kabul "
                          "kriterleri tek bölümde durmalı (SKILL §5)")
                    satirlar.append(f"⚠ prompt boyutu: Blok B {sonu[3]} B")

    # Yol haritasi KOK DISINDAYSA, ayni adi tasiyan bir kopya KOK icinde de varsa
    # inceleyici yanlisini okur. Olculdu 11 Eyl 2026, PROJED: profil 45 fazlik
    # depo-koku haritasini gosteriyordu, worktree'deki 16 fazlik eski kopya okundu.
    try:
        _y = pathlib.Path(pr.get("yolharitasi") or (d / "YOL_HARITASI.md"))
        if _y.is_file() and not str(_y.resolve()).startswith(str(d.resolve()) + "/"):
            _ikiz = d / _y.name
            if _ikiz.is_file() and _ikiz.resolve() != _y.resolve():
                _a = len(re.findall(r"(?m)^## \[", _y.read_text(encoding="utf-8", errors="replace")))
                _b = len(re.findall(r"(?m)^## \[", _ikiz.read_text(encoding="utf-8", errors="replace")))
                hata(ad, f"yol haritası İKİ KOPYA: profil {_a} fazlık {_y} dosyasını "
                         f"gösteriyor ama koşu dizininde {_b} fazlık {_ikiz.name} var — "
                         f"inceleyici kendi dizinindekini okur",
                     f"profili koşu dizinindeki dosyaya çevir ya da ikisini eşitle")
                satirlar.append(f"✗ yol haritası ikiz: profil {_a} faz · dizinde {_b} faz")
    except Exception:
        pass

    # KAPI -1 — DUSMUS FAZ KARARI. Inceleyici "bitti" dedi, defter tiki reddedildi.
    # yol-haritasi.py karari .tur-faz-sonuc.islenemedi'ye tasir; buraya dusen karar
    # OLCULMUS ve KABUL EDILMIS istir, sadece muhurlenememistir. Olculdu 12 Eyl 2026,
    # PROJEF: F43 ve F44 kararlari bagimlisi F42 kapanmadigi icin dustu, kimse
    # gormedi, dongu 4 tur boyunca 0 faz kapatip ~15,70 $ yaktı. Bu dosya varken yeni
    # kosu baslatmak ayni duvara tekrar carpmaktir — o yuzden HATA, uyari degil.
    try:
        _isl = d / ".tur-faz-sonuc.islenemedi"
        if _isl.is_file():
            _sat = _isl.read_text(encoding="utf-8", errors="replace").splitlines()
            _sebep = _sat[0].replace("# islenemedi:", "").strip() if _sat else ""
            _karar = _sat[1][:90] if len(_sat) > 1 else ""
            hata(ad,
                 f"düşmüş faz kararı bekliyor: {_sebep or 'sebep yazılmamış'} — "
                 f"bu iş ÖLÇÜLDÜ ve kabul edildi ama defterde mühürlenmedi "
                 f"(karar: {_karar}…)",
                 "engeli aç, sonra kararı yeniden işle:\n"
                 f"      tur harita {ad} isaretle <engelleyen faz> bitti --kanit '…'\n"
                 f"      tur harita {ad} uygula .tur-faz-sonuc.islenemedi --tur Tur<NN>\n"
                 "      işlendikten sonra dosyayı sil; durursa döngü yine 0 faz kapatır")
    except Exception:
        pass

    # KAPI 0 — ACIK_SORUNLAR.md maddeleri bayatliyor mu? Talimat "uc turdur duran
    # soruna ⚠ SÜREGELEN koy" diyor ama denetimi yoktu. Olculdu 11 Eyl 2026, PROJEA:
    # defterde "7 altin test kirmizi, yeniden uretim YAPILMADI" maddesi duruyordu;
    # ayni dalda bir commit sonra yapilmisti. Madde kimse kapatmadigi icin defter
    # kendi daliyla celisiyordu.
    try:
        _as = d / "ACIK_SORUNLAR.md"
        if _as.is_file() and son:
            _bayat = []
            for _l in _as.read_text(encoding="utf-8", errors="replace").splitlines():
                _m = re.match(r"^-\s*\[Tur(\d+)", _l)
                if _m and "SÜREGELEN" not in _l and son - int(_m.group(1)) > 5:
                    _bayat.append((int(_m.group(1)), _l.strip()[:70]))
            if _bayat:
                _bayat.sort()
                uyari(ad, f"{len(_bayat)} açık sorun maddesi {son - _bayat[0][0]}+ turdur "
                          f"duruyor ve SÜREGELEN damgası yok (en eski Tur{_bayat[0][0]}) — "
                          f"çözülmüş olabilir, defter dalıyla çelişiyor olabilir",
                      "inceleyici her turda çözülenleri SİLMELİ; duranlara '⚠ SÜREGELEN' koymalı")
                satirlar.append(f"⚠ bayat açık sorun: {len(_bayat)} madde")
    except Exception:
        pass

    # KAPI 1 — Defter git takibinde mi? "Surecin tek gercek kaynagi" denen belge
    # depo disinda, izlenmeyen bir dosya olarak yasiyorsa kaybolabilir, geri
    # alinamaz ve kim degistirdi bilinemez. Olculdu 11 Eyl 2026, PROJEF.
    try:
        _y = pathlib.Path(pr.get("yolharitasi") or (d / "YOL_HARITASI.md"))
        if _y.is_file():
            _rc, _, _ = kos("git", "ls-files", "--error-unmatch", str(_y), cwd=kok)
            if _rc != 0:
                uyari(ad, f"yol haritası git takibinde DEĞİL: {_y} — sürecin tek gerçek "
                          f"kaynağı sürümlenmiyor, kaybolursa geri alınamaz",
                      f"git -C {kok} add {_y.name} && git -C {kok} commit -m 'docs: yol haritasini takibe al'")
                satirlar.append("⚠ yol haritası git dışı")
    except Exception:
        pass

    # KAPI 2 — Kosu dali UZAK dalin onundeyse kapanmis fazlar YAYINLANMAMISTIR.
    # "CI adim listesinde gorunur" tipi kapilar adimin DOSYADA durmasiyla gecmis
    # sayilir ama CI o commit'leri hic kosmamistir. Olculdu 11 Eyl 2026,
    # PROJEF: dal uzaktan 18 commit onde, 13 kapanmis faz hic yayinlanmadi.
    if dal:
        _rc, _up, _ = kos("git", "rev-parse", "--abbrev-ref", f"{dal}@{{upstream}}", cwd=kok)
        if _rc == 0 and _up:
            _rc2, _s, _ = kos("git", "rev-list", "--left-right", "--count", f"{_up}...HEAD", cwd=kok)
            if _rc2 == 0 and "\t" in _s:
                _g, _i = (int(x) for x in _s.split("\t")[:2])
                if _i:
                    uyari(ad, f"dal uzak '{_up}' dalının {_i} commit ÖNÜNDE — bu commit'lerde "
                              f"kapanan fazlar yayınlanmadı ve CI onları hiç koşmadı",
                          "'CI'da görünür' tipi kapılar CI GERÇEKTEN koşana kadar kanıtlanmış "
                          "sayılmaz; push insan kararıdır, döngü yapmaz")
                    satirlar.append(f"⚠ {_i} commit yayınlanmadı ({_up})")

    # --- DUR dosyası
    dur = d / ".tur-DUR"
    if dur.is_file():
        if kok in kosanlar:
            satirlar.append("· DUR dosyası var, döngü koşuyor — duracak")
        else:
            uyari(ad, "artık .tur-DUR dosyası duruyor (döngüyü ENGELLEMEZ, sürücü başta siler)",
                  f"rm {dur}")
            satirlar.append("⚠ artık .tur-DUR (zararsız)")

    # --- adaptörler
    for alan, isim in (("uygulayici", "uygulayıcı"), ("inceleyici", "inceleyici")):
        yol = pr[alan]
        if not yol:
            continue
        y = pathlib.Path(os.path.expandvars(yol.replace("$HOME", os.path.expanduser("~"))))
        if not y.is_file():
            hata(ad, f"{isim} adaptörü yok: {yol}")
            satirlar.append(f"✗ {isim} adaptörü yok")
        elif not os.access(y, os.X_OK):
            hata(ad, f"{isim} adaptörü çalıştırılabilir değil: {yol}", f"chmod +x {y}")
            satirlar.append(f"✗ {isim} adaptörü chmod gerekiyor")

    # OpenCode adaptorleri sagalayici anahtarini ORTAMDAN alir ({env:VAR}).
    # Anahtar ~/.config/dashscope.env gibi bir dosyadan .zshrc ile geliyorsa
    # ETKILESIMSIZ kabukta (nohup, cron, LaunchAgent) TANIMSIZ olur ve her tur
    # rc=5 ile duser. Dongu baslatilacak ortamda anahtarin cozuldugunu dogrula.
    if any("opencode" in pathlib.Path(pr[k] or "").name for k in ("uygulayici", "inceleyici")):
        cfg = pathlib.Path.home()/".config/opencode/opencode.json"
        if cfg.is_file():
            # Anahtar SAGLAYICIYA aittir, adaptore degil. Profil ollama/* modeli
            # seciyorsa bailian anahtari hic aranmaz — yoksa yanlis alarm cikar
            # (olculdu 10 Eyl 2026: PROJEC GLM 5.3'e cevrildi, uyari kaldi).
            _modeller = str(pr.get("model") or "")   # TUR_UYGULAYICI_MODEL
            _tum = json.loads(cfg.read_text(encoding="utf-8")) if cfg.suffix == ".json" else {}
            gerekli = set()
            for _pid, _pv in (_tum.get("provider") or {}).items():
                if _modeller and _pid not in _modeller:
                    continue
                gerekli |= set(re.findall(r"\{env:([A-Z0-9_]+)\}", json.dumps(_pv)))
            if not _modeller:   # model bilinmiyorsa eski davranis: hepsini ara
                gerekli = set(re.findall(r"\{env:([A-Z0-9_]+)\}", cfg.read_text(encoding="utf-8")))
            eksik = sorted(v for v in gerekli if not os.environ.get(v))
            if eksik:
                uyari(ad, f"OpenCode adaptörü seçili ama ortamda tanımsız anahtar: "
                          f"{', '.join(eksik)} — bu kabuktan başlatılan koşu rc=5 ile düşer",
                      "başlatmadan önce yükle (ör. `. ~/.config/dashscope.env`) ya da "
                      "arka plan koşusu için profile export ekle")
                satirlar.append(f"⚠ anahtar yok: {', '.join(eksik)}")

    inc_ad = pathlib.Path(pr["inceleyici"]).name or "claude-inceleyici.sh (varsayılan)"
    if inc_ad == "openclaw.sh":
        # 5.35.0: uyarıdan HATAya. Dosya yazamayan inceleyiciyle döngü ya ilk turda
        # işaretçi hizasız kalıp durur ya da boşa kota yakar; başlamamalı.
        hata(ad, "inceleyici openclaw.sh — DOSYA YAZAMAZ: sonraki promptu üretemez, "
                 "faz mührü atamaz", f"tur ikili {ad} <uygulayıcı> claude:sonnet --uygula")
        satirlar.append(f"✗ inceleyici: {inc_ad} (dosya yazamaz)")
    else:
        satirlar.append(f"· inceleyici: {inc_ad}")

    # 5.35.0: model ↔ motor uyumu. Her adaptör modeli başka değişkenden okur;
    # yanlış değişkene yazılan model ya da motorda olmayan model burada yakalanır.
    _ikili = pathlib.Path(os.environ.get("TUR_IKILI", ""))
    if _ikili.is_file():
        _r = subprocess.run(["python3", str(_ikili), "--denetle", ad],
                            capture_output=True, text=True)
        for _s in _r.stdout.splitlines():
            _m = _s.split(": ", 1)[-1]
            hata(ad, f"kombinasyon: {_m}", f"tur ikili {ad}   (mevcut modeller: tur ikili --envanter)")
            satirlar.append(f"✗ kombinasyon: {_m}")

    # Gozetimsiz kosuda hicbir izin "sor"da kalamaz (SKILL §6.D D3).
    if not pr["izin"] and "bekle" not in pathlib.Path(pr["uygulayici"] or "").name:
        uyari(ad, "TUR_IZIN tanımsız — adaptörün varsayılanı geçerli olur; "
                  "gözetimsiz koşuda onay bekleyen bir araç döngüyü askıya alır",
              f'profile ekle: TUR_IZIN="bypassPermissions"')
        satirlar.append("⚠ TUR_IZIN tanımsız")

    if pr["surucu"]:
        s = pathlib.Path(pr["surucu"].replace("$HOME", os.path.expanduser("~")))
        if not s.is_file():
            hata(ad, f"TUR_SURUCU yolu yok: {pr['surucu']}", "tam yol yaz, dosya adı yetmez")
            satirlar.append("✗ TUR_SURUCU yolu yok")

    # --- izinli yollar gerçekten var mı
    import glob as _glob
    def _var(y):
        # ':(glob)*.py' gibi git pathspec'i ya da * ? [ içeren desen yol değildir: desenle ara
        desen = re.sub(r"^:\((?:glob|top|literal)[^)]*\)", "", y).lstrip(":/")
        if any(c in desen for c in "*?["):
            return bool(_glob.glob(str(d / desen), recursive=True))
        return (d / desen).exists()
    yok = [y for y in pr["izinli"].split() if not _var(y)]
    if yok and pr["mod"] != "kopru":
        uyari(ad, f"TUR_IZINLI_YOLLAR içinde olmayan yol: {' '.join(yok)}")
        satirlar.append(f"⚠ izinli yollar: {' '.join(yok)} yok")

    # --- proje kartı: "bu proje nasıl surdurulur" projenin ICINDE yazili mi?
    kart = d / "TUR_KARTI.md"
    if not kart.is_file():
        uyari(ad, "TUR_KARTI.md yok — yeni bir sohbet açan ajan yol haritasını, "
                  "güncelleme usulünü ve komutları göremez",
              f"tur kart {ad} --uygula")
        satirlar.append("⚠ proje kartı yok")
    else:
        icerik = kart.read_text(encoding="utf-8", errors="replace")
        yh_ad = pathlib.Path(pr["yolharitasi"]).name if pr["yolharitasi"] else "YOL_HARITASI.md"
        if (d / yh_ad).is_file() or pathlib.Path(pr["yolharitasi"] or "").is_file():
            if "Yol haritası:** yok" in icerik:
                uyari(ad, "TUR_KARTI.md bayat — yol haritası var ama kart 'yok' diyor",
                      f"tur kart {ad} --uygula")
                satirlar.append("⚠ proje kartı bayat")
            else:
                satirlar.append("· proje kartı: güncel")
        else:
            satirlar.append("· proje kartı: var")

    # --- yol haritası
    yh_yol = pathlib.Path(pr["yolharitasi"] or (d / "YOL_HARITASI.md"))
    if yh_yol.is_file():
        rc, out, err = kos(str(YH), "--dosya", str(yh_yol), "dogrula")
        if rc == 0:
            satirlar.append(f"· yol haritası: {out.split(':')[-1].strip()}")
        else:
            _bas = len(re.findall(r"(?m)^#{2,3}\s+\[.\]\s+\S+", yh_yol.read_text(encoding="utf-8", errors="replace")))
            _ek = ""
            if "hiç faz yok" in (out + err) and _bas:
                _ek = (f" — {_bas} başlık var ama faz kimliği kanonik dilbilgisine uymuyor "
                       f"(ör. 'UX-D1'): ayrıştırıcı hiçbirini faz saymıyor")
            hata(ad, f"yol haritası biçimi bozuk: {yh_yol.name}{_ek}",
                 f"{YH} --dosya {yh_yol} dogrula")
            satirlar.append("✗ yol haritası bozuk")
    else:
        # Depoda duran ama profile bagli olmayan yol haritasini yakala
        bulunan = []
        for aday in (d / "YOL_HARITASI.md", d / "docs" / "YOL_HARITASI.md"):
            if aday.is_file():
                bulunan.append(aday)
        if not bulunan:
            kokler = []
            rc, out, _ = kos("git", "rev-parse", "--show-toplevel", cwd=kok)
            if rc == 0 and out:
                kokler.append(pathlib.Path(out))
            # worktree ise ana deponun koku --git-common-dir'in bir ustudur
            rc, out, _ = kos("git", "rev-parse", "--path-format=absolute",
                             "--git-common-dir", cwd=kok)
            if rc == 0 and out:
                kokler.append(pathlib.Path(out).parent)
            for k in kokler:
                for aday in (k / "YOL_HARITASI.md", k / "docs" / "YOL_HARITASI.md"):
                    if aday.is_file() and aday not in bulunan:
                        bulunan.append(aday)
        if bulunan:
            uyari(ad, f"yol haritası diskte var ama profil göstermiyor: {bulunan[0]}",
                  f'profile ekle: TUR_YOL_HARITASI="{bulunan[0]}"')
            satirlar.append(f"⚠ yol haritası bağlı değil ({bulunan[0].name})")
        else:
            satirlar.append("· yol haritası: yok (isteğe bağlı)")

    # --- tur kapı kiti (5.29.0 · 17 Eyl 2026 Gemini dersleri)
    profil_metni = (pathlib.Path(os.environ["PROFILLER"]) / f"{ad}.env").read_text(errors="replace")
    if not re.search(r"^TUR_ETKIN=", profil_metni, re.M):
        uyari(ad, "TUR_ETKIN profilde AÇIKÇA yazılı değil — varsayılan 'açık' sayılıyor",
              "profile ekle: TUR_ETKIN=1 (bilinçli) ya da TUR_ETKIN=0")
    if pr["baglanti"] == "0":
        uyari(ad, "TUR_BAGLANTI_ZORUNLU=0 — araştırma tüketicisi olmayan (bağsız) faz yazabilir",
              "kapatmanın gerekçesi yoksa satırı sil (varsayılan 1)")
    kit_kanon = KOK_SKILL / "kapilar" / "tur_kapilari.py"
    kit_proje = d / "tools" / "tur_kapilari.py"
    if pr["mod"] == "kopru":
        satirlar.append("· kapı kiti: köprü modu — kapılar kodun yaşadığı deponun CI'ında olmalı")
    elif pr["kapidurum"] and not kit_proje.is_file():
        if not pr["kapisonu"]:
            hata(ad, "TUR_KAPI_DURUM var ama TUR_KAPI_TUR_SONU yok — tur sonu kapısız kalır")
        rc_k, out_k, _ = kos("bash", "-c", pr["kapidurum"], cwd=kok)
        if rc_k != 0:
            hata(ad, f"proje kapısı sağlıksız (TUR_KAPI_DURUM çıkış {rc_k}): {(out_k.splitlines() or [''])[-1][:90]}")
        satirlar.append(f"{'✓' if rc_k == 0 else '✗'} proje kapısı (kit yerine): {pr['kapidurum'][:60]}")
    elif not kit_proje.is_file():
        if pr["kapi"] == "0":
            uyari(ad, f"kapı kiti YOK ve TUR_KAPI_ZORUNLU=0 — ezilme/bağsız/beyan kapısı kapalı"
                      f" (sebep: {pr['kapinot'] or 'YAZILMAMIŞ'})")
            satirlar.append("⚠ kapı kiti: muaf")
        else:
            hata(ad, "kapı kiti kurulu değil — gözetimsiz döngü başlamaz (5.29.0)",
                 f"tur kapi kur {ad}")
            satirlar.append("✗ kapı kiti yok")
    else:
        _, out, _ = kos(sys.executable, str(kit_proje), "durum", "--json", cwd=kok)
        try:
            dj = json.loads(out.splitlines()[-1])
        except (ValueError, IndexError):
            dj = {"sorunlar": ["kit durumu okunamadı"]}
        _, kanon, _ = kos(sys.executable, str(kit_kanon), "surum")
        if kanon and dj.get("kit_surumu") != kanon:
            uyari(ad, f"kapı kiti eski: proje {dj.get('kit_surumu')} · beceri {kanon}",
                  f"tur kapi guncelle {ad}")
        for sorun in dj.get("sorunlar", []):
            (uyari if sorun.startswith("bağsız modül kapısı kapalı") else hata)(
                ad, f"kapı kiti: {sorun}", f"tur kapi durum {ad}")
        if dj.get("belirsiz_fazli_borc"):
            uyari(ad, f"{dj['belirsiz_fazli_borc']} bağsız borç satırının fazı BELIRSIZ — "
                      "her borç bir bağlama ya da silme fazına bağlanmalı", f"tur kapi bagsiz {ad} --liste")
        _, bout, _ = kos(sys.executable, str(kit_proje), "beyanlar", "--son", "30", cwd=kok)
        m = re.search(r"TOPLAM: (\d+) beyan · (\d+) şüpheli", bout)
        if m and int(m.group(1)):
            uyari(ad, f"son 30 commit'te {m.group(1)} beyan ⚑ ({m.group(2)} şüpheli) — beyan muafiyet "
                      "değil KIRMIZI BAYRAKTIR, insan incelemeli", f"tur kapi beyanlar {ad}")
        satirlar.append(f"✓ kapı kiti {dj.get('kit_surumu')} · borç {dj.get('borc', 0)}"
                        f" (süresi geçen {dj.get('suresi_gecen_borc', 0)})")
    if (d / ".tur-KAPI-DUR").is_file():
        hata(ad, "kapı kiti önceki turda döngüyü DURDURDU (.tur-KAPI-DUR) — insan kararı bekliyor",
             f"incele: tur kapi beyanlar {ad} · karar sonrası: rm {kok}/.tur-KAPI-DUR")

    print(f"\n▸ {ad}   [{pr['proje']} / {pr['faz']}]")
    print(f"    {kok.replace(os.path.expanduser('~'), '~')}")
    for s in satirlar:
        print(f"    {s}")

# ── PROJELER ARASI ÇAKIŞMA ────────────────────────────────────────────────
print("\n" + "═" * 74)
print("çakışma denetimi")
print("═" * 74)

canli = [p for p in projeler if p["etkin"] != "0" and p["kok"] and pathlib.Path(p["kok"]).is_dir()]
carpisma = 0

ayni = collections.defaultdict(list)
for p in canli:
    ayni[os.path.realpath(p["kok"])].append(p["ad"])
for yol, adlar in ayni.items():
    if len(adlar) > 1:
        carpisma += 1
        hata(" & ".join(adlar), f"AYNI DİZİNİ paylaşıyorlar: {yol}",
             "her profil kendi worktree'sinde koşmalı — biri için ayrı worktree aç")
        print(f"  ✗ aynı dizin: {', '.join(adlar)}")

for a in canli:
    for b in canli:
        if a is b:
            continue
        ya, yb = os.path.realpath(a["kok"]), os.path.realpath(b["kok"])
        if ya != yb and yb.startswith(ya + os.sep):
            carpisma += 1
            uyari(f"{a['ad']} ⊃ {b['ad']}",
                  f"{b['ad']} dizini {a['ad']} dizininin İÇİNDE: {yb}",
                  f"{a['ad']} koşarken {b['ad']}'in dosyalarını görebilir; "
                  f"TUR_IZINLI_YOLLAR'ın dışarı taşmadığından emin ol")
            print(f"  ⚠ iç içe: {b['ad']} ⊂ {a['ad']}")

ad_esle = collections.defaultdict(list)
for p in canli:
    ad_esle[p["proje"]].append(p["ad"])
for proje, adlar in ad_esle.items():
    if len(adlar) > 1:
        carpisma += 1
        uyari(" & ".join(adlar), f"AYNI TUR_PROJE adı: '{proje}' — rapor/prompt dosya adları "
                                 f"birbirinin aynısı olur",
              "dizinler ayrıysa dosyalar çakışmaz ama karışıklık kaçınılmaz; ad ver")
        print(f"  ⚠ aynı proje adı '{proje}': {', '.join(adlar)}")

# AYNI DAL yalnız AYNI DEPODA çakışmadır: farklı depolardaki 'main' birbirine dokunmaz.
# (Eski sürüm yalnız dal adına bakıyordu: PROJEK/PROJEH/PROJEF farklı depolar
# olduğu hâlde "aynı dal main" HATASI veriyordu — sahte alarm, ölçüldü 17 Eki 2026.)
dal_esle = collections.defaultdict(list)
for p in canli:
    if p.get("dal"):
        dal_esle[(p.get("repo") or p["kok"], p["dal"])].append(p["ad"])
for (_repo, dal), adlar in dal_esle.items():
    if len(adlar) > 1:
        carpisma += 1
        hata(" & ".join(adlar), f"AYNI DEPODA AYNI DAL: '{dal}' — iki döngü aynı dala commit atar",
             "her profil kendi dalında koşmalı")
        print(f"  ✗ aynı depoda aynı dal '{dal}': {', '.join(adlar)}")

if carpisma == 0:
    print("  ✓ çakışma yok")

# ── KURULUM DENETİMİ ──────────────────────────────────────────────────────
# Doktor yalnız projeleri değil KENDİ kurulumunu da denetler: kısayollar, ajan
# bağlantıları, profillerdeki yollar. (Ad değiştirme sırasında ~/.local/bin/tur
# kırıldı ve hiçbir denetim yakalamadı — bu bölüm o boşluk için, 17 Eki 2026.)
KURULUM = []   # (durum, mesaj, çözüm)  durum: ok|uyari|hata
def kur(durum, mesaj, cozum=""):
    KURULUM.append((durum, mesaj, cozum))

HOME = pathlib.Path.home()
ben = KOK_SKILL.name
fm = (KOK_SKILL / "SKILL.md")
if fm.is_file():
    mm = re.search(r"(?m)^name:\s*(\S+)", fm.read_text(encoding="utf-8", errors="replace"))
    if mm and mm.group(1) != ben:
        kur("uyari", f"SKILL.md adı '{mm.group(1)}' ama dizin adı '{ben}'", "ikisini eşitle")
    else:
        kur("ok", f"skill adı tutarlı: {ben}")
import shutil
for exe in ("git", "python3"):
    kur("ok" if shutil.which(exe) else "hata", f"{exe}: {shutil.which(exe) or 'YOK'}")

# PATH kısayolları
for k in ("tur", "tur-baslat", "tur-arastir", "tur-doktor"):
    y = HOME / ".local" / "bin" / k
    if not (y.exists() or y.is_symlink()):
        hedef = f"scripts/{k}.sh" if k in ("tur-arastir", "tur-doktor") else f"bin/{k}"
        kur("uyari", f"~/.local/bin/{k} yok", f"ln -s {KOK_SKILL}/{hedef} ~/.local/bin/{k}")
    elif not y.exists():
        kur("hata", f"~/.local/bin/{k} KIRIK bağlantı → {os.readlink(y)}",
            f"ln -sfn <doğru hedef> ~/.local/bin/{k}")
    elif not os.access(y, os.X_OK):
        kur("hata", f"~/.local/bin/{k} çalıştırılabilir değil", f"chmod +x {y}")
    else:
        kur("ok", f"kısayol ~/.local/bin/{k} → {os.path.realpath(y).replace(str(HOME), '~')}")

# ~/.local/bin içindeki betikler artık var olmayan skill yollarına bakıyor mu?
for f in sorted((HOME / ".local" / "bin").glob("tur*")):
    if f.is_symlink() or not f.is_file() or f.stat().st_size > 60000 or ".yedek" in f.name or "eski" in f.name:
        continue
    try:
        metin = f.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        continue
    for m in set(re.findall(r"\$HOME/\.agents/skills/([A-Za-z0-9_-]+)", metin)):
        if not (HOME / ".agents" / "skills" / m).exists():
            kur("hata", f"{f.name}: var olmayan skill yoluna bakıyor: ~/.agents/skills/{m}",
                f"yolu '{ben}' olarak güncelle")

# Ajan skill dizinleri
AJANLAR = {"Claude": ".claude/skills", "Codex": ".codex/skills", "OpenCode": ".config/opencode/skills",
           "OpenClaw": ".openclaw/skills", "Antigravity": ".gemini/antigravity/skills",
           "Gemini/config": ".gemini/config/skills"}
for ajan, rel in AJANLAR.items():
    d_ = HOME / rel
    if not d_.is_dir():
        kur("uyari", f"{ajan}: {rel} dizini yok"); continue
    bag = d_ / ben
    if not (bag.exists() or bag.is_symlink()):
        kur("uyari", f"{ajan}: '{ben}' bağlı değil", f"ln -sfn {KOK_SKILL} {bag}")
    elif os.path.realpath(bag) != os.path.realpath(KOK_SKILL):
        kur("hata", f"{ajan}: '{ben}' başka yere bakıyor → {os.path.realpath(bag)}", f"ln -sfn {KOK_SKILL} {bag}")
    else:
        kur("ok", f"{ajan}: '{ben}' bağlı")
    kirik = [x.name for x in d_.iterdir() if x.is_symlink() and not x.exists()]
    if kirik:
        kur("uyari", f"{ajan}: {len(kirik)} kırık skill bağlantısı ({', '.join(sorted(kirik)[:4])}…)",
            "unlink ile kaldır (hedefleri silinmiş)")
    eski = d_ / "tur"
    if (eski.exists() or eski.is_symlink()) and ben != "tur":
        kur("uyari", f"{ajan}: eski ad 'tur' hâlâ kayıtlı — aynı skill iki kez görünür", f"unlink {eski}")

# Sabit yazılmış eski yollar için uyumluluk bağlantısı (profiller, githook'lar buna bağlı)
eskiyol = HOME / ".agents" / "skills" / "tur"
if ben != "tur":
    if eskiyol.is_symlink() and os.path.realpath(eskiyol) == os.path.realpath(KOK_SKILL):
        kur("ok", "uyumluluk bağlantısı ~/.agents/skills/tur → " + ben)
    else:
        kur("hata", "~/.agents/skills/tur uyumluluk bağlantısı yok — profiller/githook'lar eski yola bakıyor",
            f"ln -s {ben} ~/.agents/skills/tur")

# Profillerde ölü skill yolu
for f in sorted(pathlib.Path(os.environ["PROFILLER"]).glob("*.env")):
    for m in set(re.findall(r"(?:\$HOME|%s)/\.agents/skills/([A-Za-z0-9_./-]+)" % re.escape(str(HOME)),
                            f.read_text(encoding="utf-8", errors="ignore"))):
        hedef = HOME / ".agents" / "skills" / m.rstrip("/")
        if not hedef.exists():
            kur("hata", f"profil {f.name}: var olmayan yol ~/.agents/skills/{m}", "yolu düzelt")

# ── ÖZET ──────────────────────────────────────────────────────────────────
sys.stdout = _GERCEK_STDOUT

def _proje_say(ad):
    h = sum(1 for a, m, *_ in HATA if ad in a.split(" & ") and not _onarilabilir(m))
    u = sum(1 for a, *_ in UYARI if ad in a.split(" & ") or a.startswith(ad + " ⊃") or (" ⊃ " in a and ad in a.split(" ⊃ ")))
    return h, u

# `tur baslat` işaretçi hizasızlığını KENDİLİĞİNDEN onarır (OTO_DEVRAL): bu yüzden toplu
# görünümlerde (--ozet/--hata/--json) gerçek HATA sayılmaz, "onarılabilir" ayrı gösterilir.
# Tam rapor ve tur-baslat'ın ayrıştırdığı HATA satırları DEĞİŞMEZ.
def _onarilabilir(m):
    return "işaretçi hizasız" in m

ONAR = [h for h in HATA if _onarilabilir(h[1])]
GERCEK = [h for h in HATA if not _onarilabilir(h[1])]

satir_tablo = []
for pr in projeler:
    ad = pr["ad"]
    if pr["etkin"] == "0":
        satir_tablo.append((ad, "kilitli", 0, 0))
    elif any(k == ad for k, _ in KURULMAMIS):
        satir_tablo.append((ad, "kurulmamış", 0, 0))
    else:
        h, u = _proje_say(ad)
        o = sum(1 for a, m, *_ in HATA if ad in a.split(" & ") and _onarilabilir(m))
        durum = "HATA" if h else ("onarılabilir" if o else ("uyarı" if u else "temiz"))
        satir_tablo.append((ad, durum, h, u))

def tablo():
    print("\nproje özeti")
    print(f"  {'proje':<14}{'durum':<12}{'hata':>5}{'uyarı':>7}")
    for ad, dm, h, u in satir_tablo:
        isaret = {"HATA": "✗", "onarılabilir": "↻", "uyarı": "⚠", "temiz": "✓"}.get(dm, "·")
        print(f"  {ad:<14}{isaret} {dm:<10}{h:>5}{u:>7}")
    kh = sum(1 for d_, *_ in KURULUM if d_ == "hata"); ku = sum(1 for d_, *_ in KURULUM if d_ == "uyari")
    print(f"  {'(kurulum)':<14}{'✗' if kh else ('⚠' if ku else '✓')} {'HATA' if kh else ('uyarı' if ku else 'temiz'):<10}{kh:>5}{ku:>7}")

def kurulum_yaz(sadece_sorun=False):
    print("\n" + "═" * 74 + "\nkurulum denetimi\n" + "═" * 74)
    for d_, m, c in KURULUM:
        if sadece_sorun and d_ == "ok":
            continue
        print(f"  {'✓' if d_ == 'ok' else ('⚠' if d_ == 'uyari' else '✗')} {m}")
        if c and d_ != "ok":
            print(f"      → {c}")

def hata_yaz():
    if ONAR:
        print(f"ONARILABİLİR ({len(ONAR)}) — işaretçi hizasız; `tur baslat` kendiliğinden onarır:")
        for ad, m, c in ONAR:
            print(f"  ↻ {ad}: {m.split(' — ')[0]}")
        print()
    if GERCEK:
        print(f"HATA ({len(GERCEK)}) — bunlar düzeltilmeden döngü koşmaz ya da yanlış koşar:")
        for ad, m, c in GERCEK:
            print(f"  ✗ {ad}: {m}")
            if c:
                print(f"      → {c}")
    for d_, m, c in KURULUM:
        if d_ == "hata":
            print(f"  ✗ kurulum: {m}")
            if c:
                print(f"      → {c}")

KUR_HATA = any(d_ == "hata" for d_, *_ in KURULUM)

if MOD == "json":
    print(json.dumps({
        "surum": (KOK_SKILL / "VERSION").read_text().strip() if (KOK_SKILL / "VERSION").is_file() else "",
        "projeler": [dict(ad=a, durum=d_, hata=h, uyari=u) for a, d_, h, u in satir_tablo],
        "hata": [dict(proje=a, mesaj=m, cozum=c) for a, m, c in GERCEK],
        "onarilabilir": [dict(proje=a, mesaj=m, cozum=c) for a, m, c in ONAR],
        "uyari": [dict(proje=a, mesaj=m, cozum=c) for a, m, c in UYARI],
        "kurulmamis": [dict(ad=a, kok=k) for a, k in KURULMAMIS],
        "kurulum": [dict(durum=d_, mesaj=m, cozum=c) for d_, m, c in KURULUM],
        "kosan_dongu": bool(kosanlar)}, ensure_ascii=False, indent=2))
    sys.exit(1 if (GERCEK or KUR_HATA) else 0)
if MOD == "kurulum":
    kurulum_yaz()
    sys.exit(1 if KUR_HATA else 0)
if MOD == "hata":
    hata_yaz()
    if not GERCEK and not KUR_HATA:
        print("✓ gerçek HATA yok" + (f" ({len(ONAR)} onarılabilir)" if ONAR else ""))
    sys.exit(1 if (GERCEK or KUR_HATA) else 0)

print("\n" + "═" * 74)
if kosanlar:
    print("ŞU AN KOŞAN DÖNGÜ VAR:")
    for s in kosanlar.splitlines():
        print(f"  {s[:110]}")
    print()

if MOD == "ozet":
    tablo()
    print()
    hata_yaz()
    print(f"\nUYARI sayısı: {len(UYARI)} (ayrıntı için: tur doktor)  ·  kurulmamış profil: {len(KURULMAMIS)}")
    print("═" * 74)
    sys.exit(1 if (GERCEK or KUR_HATA) else 0)

if KURULMAMIS:
    print(f"KURULMAMIŞ ({len(KURULMAMIS)}) — profil var, worktree yok. "
          f"Kullanmayacaksan sorun değil:")
    for ad, kok in KURULMAMIS:
        print(f"  · {ad}   → tur-baslat --kur {ad}")
    print()

if HATA:
    print(f"HATA ({len(HATA)}) — bunlar düzeltilmeden döngü koşmaz ya da yanlış koşar:")
    for ad, m, c in HATA:
        print(f"  ✗ {ad}: {m}")
        if c:
            print(f"      → {c}")
if UYARI:
    print(f"\nUYARI ({len(UYARI)}) — koşar ama bilmen gerekiyor:")
    for ad, m, c in UYARI:
        print(f"  ⚠ {ad}: {m}")
        if c:
            print(f"      → {c}")
if not HATA and not UYARI and not KURULMAMIS:
    print("✓ hepsi temiz")

kurulum_yaz(sadece_sorun=True)
tablo()
print("═" * 74)
# Tek proje sorulduysa kurulmamis olmasi da engeldir; toplu taramada degildir.
tekil_kurulmamis = bool(KURULMAMIS) and len(projeler) == 1
sys.exit(1 if (HATA or KUR_HATA or tekil_kurulmamis) else 0)
PY
