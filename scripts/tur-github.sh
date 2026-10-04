#!/usr/bin/env bash
# tur-github.sh — GITHUB KİPİ (5.36.0, 24 Eyl 2026)
#
# NİÇİN VAR: PROJEH projeleri GitHub merkezli çalışıyor (kullanıcı + the assistant + bulut Claude/Codex).
# Döngü Mac'te koşmaya devam eder (DeepSeek/Codex/OpenClaw orada), ama işini GitHub düzeninde yapar:
#   · her faz güncel `main`'den KENDİ dalında: tur/<issue-no>-<faz>  (issue yoksa tur/<faz>)
#   · kabul ölçümü GitHub test koşusundan okunur (yerel test_kos/test_uzak gerekmez)
#   · faz mühürlenince PR testleri yeşilse PR'ı KENDİSİ birleştirir (TUR_GITHUB_BIRLESTIR=otomatik)
#     ya da PR açık bırakıp durur (=bekle); PR gövdesindeki `Closes #N` Issue'yu kapatır
#   · her turun özeti "Tur günlüğü" Issue'suna düşer → GitHub sohbetinden izlenir
#   · "Tur kontrol" Issue'suna yazılan /tur komutlarıyla GitHub'dan yönetilir (dur · durum · baslat)
#
# Kip KAPALIYKEN (TUR_GITHUB!=1) hiçbir şey yapmaz, sürücü davranışı birebir eskisi gibidir.
#
# ALT KOMUTLAR (sürücü ve mühür kapısı çağırır; elle de koşulabilir, TUR_KOK içinde):
#   dal <FAZ_ID>          faz dalını hazırla, adını bas            çıkış 3 = döngü durmalı
#   olc [tests/...]       dalı it, PR'ı aç, GitHub testini bekle, pytest özetini bas (mühür OLCUM'u)
#   birlestir <FAZ_ID>    mühürlü fazın PR'ını birleştir (ya da bekle) çıkış 3 = döngü durmalı
#   ozet <NO> <FAZ_ID>    tur özetini Tur günlüğü + faz Issue'suna yaz
#   komut                 Tur kontrol Issue'sundaki yeni /tur komutlarını işle (dur · durum · sonraki)
#   bekci <PROJE>         arka plan bekçisi: /tur baslat [N] gelince `tur paket` başlatır (5 dk'da bir)
#   kur                   depoda etiket + Tur günlüğü + Tur kontrol Issue'larını açar, profil satırlarını basar
#
# PROFİL:
#   TUR_GITHUB=1
#   TUR_GITHUB_UZAK=github              git uzak adı (varsayılan github)
#   TUR_GITHUB_ANA=main                 temel dal
#   TUR_GITHUB_IS_AKISI=pr-test.yml     test iş akışı
#   TUR_GITHUB_BIRLESTIR=otomatik       otomatik | bekle
#   TUR_GITHUB_IZINLI_KIRMIZI="Ön yüz — kalite (copy:check + eslint)"   birleştirmeyi durdurmayan iş adları (| ile)
#   TUR_GITHUB_YETKILI="mesutbsdgn Saros-Cappa"                          /tur komutu verebilecekler
#   TUR_GITHUB_TEST_BEKLE=3600          GitHub testini bekleme tavanı (sn)
#   TUR_MUHUR_OLCUM_KOMUTU="bash $HOME/.agents/skills/tur/scripts/tur-github.sh olc"
#   TUR_MUHUR_TAM_PAKET_DOSYASI="reports/olcum_github.md"
set -uo pipefail
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BEN="$SKILL/scripts/tur-github.sh"
UZAK="${TUR_GITHUB_UZAK:-github}"
ANA="${TUR_GITHUB_ANA:-main}"
WF="${TUR_GITHUB_IS_AKISI:-pr-test.yml}"
MOD_B="${TUR_GITHUB_BIRLESTIR:-otomatik}"
IZINLI_K="${TUR_GITHUB_IZINLI_KIRMIZI:-}"
YETKILI="${TUR_GITHUB_YETKILI:-mesutbsdgn Saros-Cappa}"
BEKLE="${TUR_GITHUB_TEST_BEKLE:-3600}"
ETIKET="${TUR_GITHUB_ETIKET:-tur}"
PROJE="${TUR_PROJE:-$(basename "$PWD")}"
YOLH="${TUR_YOL_HARITASI:-YOL_HARITASI.md}"
ONBELLEK=".tur-github-olcum"          # "<sha> <rc> <özet>" — aynı HEAD ikinci kez beklenmez
TP_DOSYA="${TUR_MUHUR_TAM_PAKET_DOSYASI:-reports/olcum_github.md}"

hata(){ echo "tur-github: $*" >&2; }
# macOS'ta GNU timeout yok → perl alarm (her iki sistemde çalışır)
ta(){ local s="$1"; shift; if command -v timeout >/dev/null 2>&1; then timeout "$s" "$@"; else perl -e 'alarm shift; exec @ARGV' "$s" "$@"; fi; }
depo(){  # owner/repo — uzak adresinden
  local u; u=$(git remote get-url "$UZAK" 2>/dev/null) || return 1
  printf '%s' "$u" | sed -E 's#^(git@[^:]+:|https?://([^@/]+@)?github\.com/|ssh://git@[^/]+/)##; s#\.git$##'
}
kucuk(){ printf '%s' "$1" | tr 'A-Z' 'a-z'; }
issue_no(){  # başlığında FAZ tam kelime geçen Issue (açık olan önce); PR'lar hariç
  # arama dizini yeni Issue'yu dakikalarca geç görür (24 Eyl ölçüldü) → REST listesi, sayfa sayfa
  local f="$1" r; r=$(depo) || return 0
  gh api "repos/$r/issues?state=all&per_page=100" --paginate \
      --jq '.[] | select(.pull_request == null) | "\(.number)\t\(.state)\t\(.title)"' 2>/dev/null \
  | python3 -c '
import re,sys
f=sys.argv[1]; d=[]
for s in sys.stdin:
    n,st,t=(s.rstrip("\n").split("\t",2)+["",""])[:3]
    if n and re.search(r"(?<![\w])"+re.escape(f)+r"(?![\w])", t): d.append((st!="open", int(n)))
print(sorted(d)[0][1] if d else "")' "$f"
}
faz_basligi(){
  python3 - "$YOLH" "$1" <<'PY' 2>/dev/null
import re,sys
try: t=open(sys.argv[1],encoding="utf-8").read()
except OSError: sys.exit(0)
m=re.search(r"^## \[.\] "+re.escape(sys.argv[2])+r" · (.+)$",t,re.M)
print(m.group(1).strip() if m else "")
PY
}
temiz_mi(){ git diff --quiet && git diff --cached --quiet; }
ozel_issue(){  # $1 başlık → numara; yoksa açar
  # ⚠️ 24 Eyl 2026 ölçüldü: `gh issue list --label/--search` arama dizinine gider ve yeni Issue'yu
  # dakikalarca görmez → her çağrı "yok" sanıp YENİSİNİ açtı (#4 #5 #6). Artık: yerel önbellek
  # (.tur-github-issue-<özet>) → REST listesi (dizinsiz, anında) → ancak o da yoksa aç.
  local r b n onb; r=$(depo) || return 1; b="$1"
  onb=".tur-github-issue-$(printf '%s' "$b" | cksum | cut -d' ' -f1)"
  n=$(cat "$onb" 2>/dev/null)
  if [ -n "$n" ] && [ "$(gh api "repos/$r/issues/$n" --jq .state 2>/dev/null)" = open ]; then printf '%s' "$n"; return 0; fi
  n=$(gh api "repos/$r/issues?state=open&labels=$ETIKET&per_page=100" 2>/dev/null \
      | python3 -c 'import json,sys; b=sys.argv[1]; d=[x["number"] for x in json.load(sys.stdin) if x["title"]==b and "pull_request" not in x]; print(min(d) if d else "")' "$b")
  if [ -z "$n" ]; then
    gh label create "$ETIKET" -R "$r" --color 0e8a16 --description "Tur döngüsü" >/dev/null 2>&1 || true
    n=$(gh issue create -R "$r" --title "$b" --label "$ETIKET" --body "$2" 2>/dev/null | grep -oE '[0-9]+$')
  fi
  [ -n "$n" ] && printf '%s' "$n" > "$onb"
  printf '%s' "$n"
}

# ── dal ─────────────────────────────────────────────────────────────────────
k_dal(){
  local faz="${1:?FAZ_ID}" cur no ad
  [ "$faz" = "—" ] && { hata "FAZ_ID yok — faz dalı açılamaz"; return 3; }
  ta 90 git fetch -q "$UZAK" "$ANA" || { hata "fetch $UZAK/$ANA başarısız"; return 3; }
  cur=$(git branch --show-current)
  case "$cur" in
    tur/*-"$(kucuk "$faz")"|tur/"$(kucuk "$faz")")
      # aynı faz sürüyor: ana dal ilerlediyse içeri al (çakışma → dur)
      if ! git merge-base --is-ancestor "$UZAK/$ANA" HEAD; then
        git merge -q --no-edit "$UZAK/$ANA" >/dev/null 2>&1 \
          || { git merge --abort 2>/dev/null; hata "$cur ← $UZAK/$ANA çakıştı — insan çözmeli"; return 3; }
      fi
      echo "$cur"; return 0 ;;
  esac
  temiz_mi || { hata "izlenen dosyalarda commit'lenmemiş değişiklik var — faz dalı açılmadı"; return 3; }
  case "$cur" in tur/*)
    if [ -n "$(git rev-list "$UZAK/$ANA..HEAD" 2>/dev/null | head -1)" ]; then
      hata "önceki faz dalı $cur henüz $ANA'e birleşmedi — yeni faz onun işini göremez (PR'ı birleştir, sonra devam)"
      return 3
    fi ;;
  esac
  no=$(issue_no "$faz")
  ad="tur/$(kucuk "$faz")"; [ -n "$no" ] && ad="tur/$no-$(kucuk "$faz")"
  if git show-ref -q --verify "refs/heads/$ad"; then
    git switch -q "$ad" && git merge -q --no-edit "$UZAK/$ANA" >/dev/null 2>&1 \
      || { git merge --abort 2>/dev/null; hata "$ad hazırlanamadı"; return 3; }
  else
    git switch -q -c "$ad" "$UZAK/$ANA" || { hata "$ad açılamadı"; return 3; }
  fi
  echo "$ad"
}

# ── olc ─────────────────────────────────────────────────────────────────────
pr_hazirla(){  # $1 dal $2 faz → PR numarası
  local r d f no n baslik govde; r=$(depo); d="$1"; f="$2"
  n=$(gh pr list -R "$r" --head "$d" --state open --json number --jq '.[0].number' 2>/dev/null)
  if [ -z "$n" ]; then
    no=$(issue_no "$f"); baslik="$f · $(faz_basligi "$f")"; baslik="${baslik% · }"
    govde="Tur döngüsü fazı **$f** ($PROJE). Testler bu PR'da GitHub'da koşar; mühür kapısı sonucu okur."
    [ -n "$no" ] && govde="Closes #$no

$govde"
    [ "$MOD_B" = otomatik ] && govde="$govde
Faz mühürlenip testler yeşil olunca döngü bu PR'ı **kendisi birleştirir**."
    n=$(gh pr create -R "$r" --base "$ANA" --head "$d" --title "$baslik" --body "$govde" 2>/dev/null | grep -oE '[0-9]+$')
  fi
  printf '%s' "$n"
}
it(){  # dalı uzağa it (tur/* dallarında force-with-lease serbest: dal döngünündür)
  # 27 Eyl 2026 (#95): hata 2>/dev/null ile yutuluyordu; itiş kancası (tam paket / kapı kiti)
  # dalı durdurunca döngü yalnız "dal itilemedi" deyip eski ölçümü okudu, F71 engelli düştü.
  # Artık çıktı .tur-github-itis.log'a yazılır, başarısızlıkta son satırlar ekrana basılır.
  local d log; d=$(git branch --show-current); log=".tur-github-itis.log"
  if git push "$UZAK" "HEAD:refs/heads/$d" >"$log" 2>&1 \
    || git push --force-with-lease "$UZAK" "HEAD:refs/heads/$d" >>"$log" 2>&1; then
    return 0
  fi
  echo "İTİŞ BAŞARISIZ ($d) — son satırlar ($log):" >&2
  grep -vE '^\s*$|passed|warning' "$log" | tail -15 >&2
  return 1
}
k_olc(){
  local sha d faz pr r t0 run durum
  sha=$(git rev-parse HEAD); d=$(git branch --show-current); r=$(depo) || { hata "depo çözülemedi"; return 2; }
  faz="${TUR_FAZ_ID:-$(printf '%s' "$d" | grep -oiE 'f[0-9]+' | tr 'f' 'F')}"
  echo "UZAK TEST (GitHub $r) · dal $d @ ${sha:0:7}"
  if [ -f "$ONBELLEK" ] && grep -q "^$sha " "$ONBELLEK"; then
    grep "^$sha " "$ONBELLEK" | tail -1 | cut -d' ' -f3- ; echo "worktree: ${sha:0:12}"
    grep -q "^$sha 0 " "$ONBELLEK"; return $?
  fi
  case "$d" in tur/*) ;; *) hata "faz dalında değil ($d)"; return 2;; esac
  it || { hata "dal itilemedi"; return 2; }
  pr=$(pr_hazirla "$d" "$faz"); [ -n "$pr" ] && echo "PR #$pr"
  t0=$(date +%s); run=""
  while :; do
    run=$(gh run list -R "$r" --workflow "$WF" --commit "$sha" --limit 1 --json databaseId,status \
          --jq '.[0] | "\(.databaseId) \(.status)"' 2>/dev/null)
    durum=${run#* }
    [ -n "$run" ] && [ "$durum" = completed ] && break
    [ $(( $(date +%s) - t0 )) -ge "$BEKLE" ] && { echo "0 passed, 0 failed, 1 error in 0s  (GitHub testi $BEKLE sn içinde bitmedi)"; echo "worktree: yok"; return 1; }
    sleep 30
  done
  run=${run%% *}
  echo "koşu: https://github.com/$r/actions/runs/$run"
  gh run view "$run" -R "$r" --json jobs > .tur-github-jobs.json 2>/dev/null
  gh run view "$run" -R "$r" --log > .tur-github-log.txt 2>/dev/null
  local cikti rc
  cikti=$(python3 - "$IZINLI_K" "$@" <<'PY'
import json,re,sys
izinli=[s for s in sys.argv[1].split("|") if s.strip()]
kabul=sys.argv[2:]
jobs=json.load(open(".tur-github-jobs.json")).get("jobs",[])
log=open(".tur-github-log.txt",encoding="utf-8",errors="replace").read().splitlines()
satir=[re.sub(r"^.*?\d{4}-\d\d-\d\dT[\d:.]+Z ","",s) for s in log]
ozet=[s for s in satir if re.search(r"\b\d+ passed\b.*\bin [\d.]+s\b",s)]
son=max(ozet,key=lambda s:int(re.search(r"(\d+) passed",s).group(1))) if ozet else ""
say=lambda k:int((re.search(r"(\d+) "+k,son) or [0,0])[1])
p,f,e=say("passed"),say("failed"),say("error")
sure=(re.search(r"in ([\d.]+)s",son) or [0,"0"])[1]
fail=[s for s in satir if s.startswith(("FAILED ","ERROR "))]
kirik=[j["name"] for j in jobs if j.get("conclusion") not in ("success","skipped") and j["name"] not in izinli]
for k in kabul:
    yol=k.split("::")[0]
    if any(yol in s for s in fail): f+=0  # zaten sayıldı
for s in fail[:15]: print(s[:200])
for j in kirik: print("KIRMIZI İŞ: "+j)
izin_k=[j["name"] for j in jobs if j.get("conclusion") not in ("success","skipped") and j["name"] in izinli]
for j in izin_k: print("izinli kırmızı (birleştirmeyi durdurmaz): "+j)
if kirik and f==0 and e==0: e=len(kirik)
if not son and not kirik: e=max(e,1); print("pytest özet satırı okunamadı — 'yeşil' denmez")
print(f"{p} passed, {f} failed, {e} error in {sure}s")
PY
)
  rc=$?
  printf '%s\n' "$cikti"
  local ozet; ozet=$(printf '%s\n' "$cikti" | tail -1)
  # kabul dosyaları ağaçta mı (ölçülmemiş dosya "yeşil" sayılmaz)
  # Kabul yolları pytest köküne görelidir (PROJEF/PROJEG: backend/) — önce olduğu gibi, sonra
  # TUR_GITHUB_TEST_KOK altında aranır. 24 Eyl 2026: yalnız kökte arayan ilk sürüm iki projede de
  # her fazı "kabul dosyası yok" diye kırmızıya düşürürdü (sınav deposunda testler kökteydi).
  local eksik="" kk y; kk="${TUR_GITHUB_TEST_KOK:-backend}"
  for k in "$@"; do y="${k%%::*}"
    git ls-files --error-unmatch "$y" >/dev/null 2>&1 || git ls-files --error-unmatch "$kk/$y" >/dev/null 2>&1 || eksik="$eksik $y"
  done
  if [ -n "$eksik" ]; then echo "KABUL DOSYASI YOK:$eksik"; ozet="0 passed, 0 failed, 1 error in 0s"; echo "$ozet"; fi
  echo "worktree: ${sha:0:12}"
  local p f e; p=$(printf '%s' "$ozet" | grep -oE '[0-9]+ passed' | grep -oE '[0-9]+'); f=$(printf '%s' "$ozet" | grep -oE '[0-9]+ failed' | grep -oE '[0-9]+'); e=$(printf '%s' "$ozet" | grep -oE '[0-9]+ error' | grep -oE '[0-9]+')
  mkdir -p "$(dirname "$TP_DOSYA")"
  { echo "## Tam paket — HEAD ${sha:0:12} · ${p:-0} passed / ${f:-0} failed / ${e:-0} error"; echo; echo "GitHub koşusu: https://github.com/$r/actions/runs/$run"; } > "$TP_DOSYA"
  rc=1; [ "${p:-0}" -gt 0 ] && [ "${f:-1}" = 0 ] && [ "${e:-1}" = 0 ] && rc=0
  echo "$sha $rc $ozet" >> "$ONBELLEK"
  rm -f .tur-github-jobs.json .tur-github-log.txt
  return $rc
}

# ── birlestir ───────────────────────────────────────────────────────────────
k_birlestir(){
  local faz="${1:?FAZ_ID}" d r pr olculen degisen
  d=$(git branch --show-current); r=$(depo) || return 3
  case "$d" in tur/*) ;; *) hata "faz dalında değil ($d)"; return 3;; esac
  it || { hata "dal itilemedi"; return 3; }
  pr=$(pr_hazirla "$d" "$faz")
  [ -n "$pr" ] || { hata "PR açılamadı"; return 3; }
  # ⚠️ 24 Eyl 2026 sınavda ölçüldü: önbellekte " 0 " aramak kırmızı satırdaki "0 error"u da yeşil
  # sandı ve KIRMIZI PR birleşti. Kural: HEAD'in kendisi ya da HEAD'e yalnız belge farkıyla ulaşan,
  # bu dalın ölçülmüş bir commit'i YEŞİL (2. alan = 0) olmalı; yoksa HEAD yeniden ölçülür.
  olculen=""
  while read -r s_sha s_rc _; do
    [ "$s_rc" = 0 ] || continue
    git merge-base --is-ancestor "$s_sha" HEAD 2>/dev/null || continue
    git merge-base --is-ancestor "$s_sha" "$UZAK/$ANA" 2>/dev/null && continue   # ana dalda zaten var: bu fazın ölçümü değil
    degisen=$(git diff --name-only "$s_sha" HEAD | grep -vE '(^|/)(reports|prompts|docs)/|\.md$' || true)
    [ -z "$degisen" ] && olculen="$s_sha"
  done < <(tac "$ONBELLEK" 2>/dev/null || tail -r "$ONBELLEK" 2>/dev/null)
  if [ -z "$olculen" ]; then
    echo "HEAD için geçerli yeşil ölçüm yok — yeniden ölçülüyor"
    k_olc >/dev/null 2>&1 || { hata "ölçüm kırmızı ya da okunamadı — BİRLEŞTİRİLMEDİ"; return 3; }
  fi
  if [ "$MOD_B" != otomatik ]; then
    gh pr comment "$pr" -R "$r" --body "✅ **$faz** mühürlendi, testler yeşil. Birleştirme bekleniyor (TUR_GITHUB_BIRLESTIR=bekle); döngü durdu." >/dev/null 2>&1
    echo "PR #$pr birleştirme bekliyor"; return 3
  fi
  if gh pr merge "$pr" -R "$r" --merge --delete-branch=false >/dev/null 2>&1; then
    ta 90 git fetch -q "$UZAK" "$ANA"
    git push -q "$UZAK" --delete "$d" 2>/dev/null || true
    echo "PR #$pr birleştirildi → $ANA"
    return 0
  fi
  hata "PR #$pr birleştirilemedi (çakışma ya da kural) — insan bakmalı"; return 3
}

# ── ozet ────────────────────────────────────────────────────────────────────
k_ozet(){
  local no="${1:-?}" faz="${2:-—}" r gun fno govde karar pr d
  r=$(depo) || return 0; d=$(git branch --show-current)
  gun=$(ozel_issue "Tur günlüğü — $PROJE" "Tur döngüsü her turun özetini buraya yazar. Yönetim komutları: **Tur kontrol — $PROJE** Issue'su.") || return 0
  karar=$(tail -3 reports/muhur-kapisi.log 2>/dev/null | tail -1)
  pr=$(gh pr list -R "$r" --head "$d" --state all --json number,state --jq '.[0] | "#\(.number) (\(.state))"' 2>/dev/null)
  govde="### Tur$no · $faz · \`$d\`
- faz: $(faz_basligi "$faz")
- PR: ${pr:-yok}
- mühür: ${karar:-—}
- defter: $(grep -m1 -E "^## \[.\] $faz " "$YOLH" 2>/dev/null | cut -c1-120)

<details><summary>İnceleyici özeti</summary>

$(head -c 3500 .tur-ozet.md 2>/dev/null || echo '(özet yok)')

</details>"
  gh issue comment "$gun" -R "$r" --body "$govde" >/dev/null 2>&1
  fno=$(issue_no "$faz"); [ -n "$fno" ] && gh issue comment "$fno" -R "$r" --body "$govde" >/dev/null 2>&1
  return 0
}

# ── komut ───────────────────────────────────────────────────────────────────
k_komut(){  # stdout: işlenen komutlar ("baslat N" bekçiye döner)
  local r kon son
  r=$(depo) || return 0
  kon=$(ozel_issue "Tur kontrol — $PROJE" "Döngüyü GitHub'dan yönetmek için bu Issue'ya yorum yaz:
- \`/tur durum\` — son turlar, dal, sıradaki fazlar
- \`/tur dur\` — döngü bu turun sonunda temiz durur
- \`/tur baslat [N]\` — N fazlık paket başlatır (Mac'te bekçi açıksa; varsayılan 5)
- \`/tur sonraki\` — sıradaki fazlar
Yalnız yetkililerin komutu işlenir: $YETKILI") || return 0
  son=$(cat .tur-github-komut-son 2>/dev/null || echo 0)
  gh api "repos/$r/issues/$kon/comments?per_page=50" 2>/dev/null | python3 -c '
import json,sys
son=int(sys.argv[1]); yetkili=sys.argv[2].split()
for c in json.load(sys.stdin):
    if c["id"]<=son: continue
    b=c["body"].strip().splitlines()[0].strip() if c["body"].strip() else ""
    if b.startswith("/tur ") and c["user"]["login"] in yetkili:
        print(c["id"], c["user"]["login"], b[5:].strip())
    else:
        print(c["id"], "-", "-")' "$son" "$YETKILI" > .tur-github-komutlar 2>/dev/null
  while read -r id kim kmt arg; do
    [ -n "${id:-}" ] || continue
    echo "$id" > .tur-github-komut-son
    [ "$kim" = "-" ] && continue
    case "$kmt" in
      dur)   touch .tur-DUR
             gh issue comment "$kon" -R "$r" --body "🛑 @$kim — \`.tur-DUR\` kondu; döngü bu turun sonunda temiz durur." >/dev/null 2>&1
             echo "dur" ;;
      durum) gh issue comment "$kon" -R "$r" --body "$(k_durum_metni)" >/dev/null 2>&1; echo "durum" ;;
      sonraki) gh issue comment "$kon" -R "$r" --body "Sıradaki fazlar:
\`\`\`
$(python3 "$SKILL/scripts/yol-haritasi.py" --dosya "$YOLH" sonraki -n 8 --liste 2>&1 | head -12)
\`\`\`" >/dev/null 2>&1; echo "sonraki" ;;
      baslat) echo "baslat ${arg:-5} $kim" ;;
      *) gh issue comment "$kon" -R "$r" --body "@$kim tanınmayan komut: \`/tur $kmt\` — dur · durum · baslat [N] · sonraki" >/dev/null 2>&1 ;;
    esac
  done < .tur-github-komutlar
  rm -f .tur-github-komutlar
}
k_durum_metni(){
  local calisiyor="hayır"
  pgrep -f "tur-nobetci.sh $PROJE( |$)|tur-paket.sh $PROJE __kos" >/dev/null 2>&1 && calisiyor="**evet**"
  printf '### Tur durumu — %s (%s)\n- döngü koşuyor mu: %s\n- dal: `%s` · HEAD `%s`\n- DUR dosyası: %s\n\n```\n%s\n```\n\nSıradaki:\n```\n%s\n```\n' \
    "$PROJE" "$(date '+%F %H:%M')" "$calisiyor" "$(git branch --show-current)" "$(git rev-parse --short HEAD)" \
    "$([ -f .tur-DUR ] && echo var || echo yok)" "$(tail -8 reports/DONGU_GUNLUGU.md 2>/dev/null | cut -c1-160)" \
    "$(python3 "$SKILL/scripts/yol-haritasi.py" --dosya "$YOLH" sonraki -n 5 --liste 2>&1 | head -8)"
}

# ── bekci ───────────────────────────────────────────────────────────────────
k_bekci(){
  local p="${1:?PROJE}" r satir n kim
  echo "[$(date +%T)] bekçi başladı · $p · 5 dk'da bir Tur kontrol Issue'su okunur"
  while :; do
    k_komut 2>/dev/null | while read -r kmt n kim; do
      [ "$kmt" = baslat ] || continue
      r=$(depo)
      if pgrep -f "tur-nobetci.sh $p( |$)|tur-paket.sh $p __kos" >/dev/null 2>&1; then
        gh issue comment "$(ozel_issue "Tur kontrol — $p" x)" -R "$r" --body "@$kim döngü zaten koşuyor — \`/tur durum\` ile bak." >/dev/null 2>&1
      else
        rm -f .tur-DUR
        cikti=$("$SKILL/bin/tur" paket "$p" --boyut "${n:-5}" 2>&1 | head -15)
        gh issue comment "$(ozel_issue "Tur kontrol — $p" x)" -R "$r" --body "▶️ @$kim paket başlatıldı (${n:-5} faz):
\`\`\`
$cikti
\`\`\`" >/dev/null 2>&1
      fi
    done
    sleep 300
  done
}

# ── kur ─────────────────────────────────────────────────────────────────────
k_kur(){
  local r; r=$(depo) || { hata "'$UZAK' uzağı yok — git remote add $UZAK https://github.com/<org>/<depo>.git"; return 1; }
  ozel_issue "Tur günlüğü — $PROJE" "Tur döngüsü her turun özetini buraya yazar." >/dev/null
  ozel_issue "Tur kontrol — $PROJE" "Komutlar: /tur durum · /tur dur · /tur baslat [N] · /tur sonraki" >/dev/null
  echo "✓ $r: '$ETIKET' etiketi, Tur günlüğü ve Tur kontrol Issue'ları hazır."
  cat <<EOF
Profile ekle (tur ikili'nin bloğunun ÜSTÜNE):
  TUR_GITHUB=1
  TUR_GITHUB_UZAK=$UZAK
  TUR_GITHUB_BIRLESTIR=otomatik
  TUR_MUHUR_OLCUM_KOMUTU="bash \$HOME/.agents/skills/tur/scripts/tur-github.sh olc"
  TUR_MUHUR_TAM_PAKET_DOSYASI="reports/olcum_github.md"
Bekçi (GitHub'dan /tur baslat için, Mac açıkken):
  tur github $PROJE bekci --arka
EOF
}

kmt="${1:-}"; shift || true
case "$kmt" in
  dal) k_dal "$@" ;;
  olc) k_olc "$@" ;;
  birlestir) k_birlestir "$@" ;;
  ozet) k_ozet "$@" ;;
  komut) k_komut "$@" ;;
  durum) k_durum_metni ;;
  bekci) k_bekci "$@" ;;
  kur) k_kur "$@" ;;
  *) sed -n '2,33p' "$BEN"; exit 1 ;;
esac
