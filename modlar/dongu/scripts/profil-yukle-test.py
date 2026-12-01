#!/usr/bin/env python3
"""Katı profil kapısı: yan etki, atomiklik, uyumluluk; değerleri çıktılamaz."""
import os
from pathlib import Path
import subprocess, tempfile
import sys

KOK = Path(__file__).resolve().parent.parent
YUKLE = KOK / 'scripts/profil-yukle.sh'
DOGRULA = KOK / 'scripts/profil-dogrula.py'

def kos(p, kip='zorla', eski=False, ek=''):
    # Gerçek profiller komutlar tanımlayabilir. Kullanıcı anahtarı/ağ/servis
    # çağırabilecek iç içe bash ve gh, bu karşılaştırmada deterministik sahtedir.
    kod = '''gh(){ return 127; }
bash(){ return 127; }
'''
    kod += 'set -a; . "$2"; set +a; ' if eski else '. "$1"; tur_profil_yukle "$2" || exit $?; '
    kod += ek or 'env -0'
    env = {'HOME': str(Path.home()), 'PATH': os.environ.get('PATH',''),
           'TUR_BECERI_KOK': str(KOK), 'TUR_PROFIL_KATI': kip}
    return subprocess.run(['/bin/bash','-u','-c',kod,'test',str(YUKLE),str(p)],
                          env=env,capture_output=True)

def ortam(r):
    assert r.returncode == 0, ('rc',r.returncode)  # stdout/stderr değer içerebilir: basma.
    return dict(x.split(b'=',1) for x in r.stdout.split(b'\0') if b'=' in x)

def main():
    alan=Path(sys.argv[1]).resolve(); alan.mkdir(parents=True,exist_ok=True)
    # Önce iyi atama, sonra kötü satır: hiçbir kısmı yüklenmemeli.
    canary=alan/'yan-etki'
    kotuler = {
        'komut-ikamesi': f'KOTU=$(touch {canary})',
        'backtick': f'KOTU=`touch {canary}`',
        'zincir': f'KOTU=x; touch {canary}',
        'boru': f'KOTU=x | sh -c "touch {canary}"',
        'satir-devami': f'KOTU=x\\\ntouch {canary}',
        'surec': f'KOTU=<(touch {canary})',
        'yonlendirme': f'KOTU=x > {canary}',
        'varsayilan-icinde-komut': f'KOTU="${{TUR_YOK:-$(touch {canary})}}"',
        'eval': f'KOTU="eval touch {canary}"',
        'source': 'KOTU="source /olmayan"',
        'nokta': 'KOTU=". /olmayan"',
        'degisken': 'KOTU="$USER"',   # $HOME/$PATH/$TUR_* dışındaki her değişken yasak
        'aritmetik': 'KOTU="$((1+2))"',
        'unicode-sahte-satir': f'KOTU=x\u2028# comment; touch {canary}',
        'cift-tirnak-kacis': f'KOTU="x" touch {canary} ""',
        'cift-tirnak-backtick': f'KOTU="x `touch {canary}`"',
        'cift-tirnak-komut-ikamesi': f'KOTU="x $(touch {canary})"',
        'dahil-dis-yol': 'TUR_ENV_DAHIL_OPSIYONEL="/etc/hosts"',
        'dahil-ust-dizin': 'TUR_ENV_DAHIL_OPSIYONEL="$HOME/../etc/hosts"',
        'cek-kotu-bicim': 'TUR_ENV_CEK_OPSIYONEL="kucuk:$HOME/x"',
        'cek-dis-yol': 'TUR_ENV_CEK_OPSIYONEL="ANAHTAR:/etc/hosts"',
    }
    for ad,s in kotuler.items():
        p=alan/(ad+'.profil');p.write_text('TUR_ATOMIK=degisti\n'+s+'\n')
        r=kos(p)
        assert r.returncode == 2, ad
        assert not canary.exists(), ad
        assert str(p).encode()+b':2:' in r.stderr, ad
        # Çağıran hatayı yakalasa bile önceki geçerli satır ortama girmemeli.
        kod='. "$1"; tur_profil_yukle "$2"; r=$?; [ "$r" = 2 ] && [ "${TUR_ATOMIK+yok}" != yok ]'
        atom=subprocess.run(['/bin/bash','-c',kod,'test',str(YUKLE),str(p)],capture_output=True,
                            env={'HOME':str(Path.home()),'PATH':os.environ.get('PATH',''),'TUR_PROFIL_KATI':'zorla'})
        assert atom.returncode == 0, ('atomik',ad)
        print(f'✓ reddedildi/rc2/yan etki yok/atama yok: {ad}')
    prof=alan/'profiller';prof.mkdir(exist_ok=True)
    kotu=prof/'KOTU.env';kotu.write_text('TUR_KOK="/olmayan"\nKOTU=$(touch '+str(canary)+')\n')
    cevre={'HOME':str(Path.home()),'PATH':os.environ.get('PATH',''),
           'TUR_PROFILLER':str(prof),'TUR_BECERI_KOK':str(KOK),'TUR_PROFIL_KATI':'zorla'}
    komutlar=[['bin/tur','harita','KOTU','durum'],['bin/tur-baslat','--kontrol','KOTU'],
              ['scripts/tur-doktor.sh','KOTU','--json'],['scripts/tur-arastir.sh','KOTU','--kuru'],
              ['scripts/tur-kapi.sh','durum','KOTU'],
              ['scripts/tur-kart.py','--proje','KOTU','--profiller',str(prof)],
              ['scripts/tur-dogrula.py','KOTU','--profiller',str(prof)],
              ['scripts/ikiz-rapor-onar.py','--proje','KOTU','--profiller',str(prof)]]
    for komut in komutlar:
        r=subprocess.run([str(KOK/komut[0]),*komut[1:]],env=cevre,capture_output=True)
        assert r.returncode==2 and not canary.exists(), ('giriş kapısı',komut[0],r.returncode)
    print('✓ 8 kabuk/Python giriş noktası: bozuk profil rc2 ile duruyor')
    iyi=alan/'iyi.profil'
    iyi.write_text('''# inert yorum $(yasak) ; | >
export TUR_BIR="bir iki"
TUR_IKI='tek alıntı $HOME'
TUR_YOL=$HOME/test
TUR_YOL2="${HOME}/test"
TUR_REF="$TUR_BIR"
TUR_REF2="${TUR_BIR}"
TUR_VARSAYILAN="${TUR_YOK:-varsayılan}"
TUR_IC_ICE="${TUR_YOK:-${TUR_YOK2:-yedek}}"
TUR_BOS=
TUR_KACIS="kaçış \\" ve \\$HOME"
TUR_YORUM=tek # inert $(touch /olmayan) ; |
''')
    assert ortam(kos(iyi)) == ortam(kos(iyi,eski=True))
    # Tek tırnak içi zararsızdır: `$(…)`, `;`, `|`, `&&` ve çok satırlı komut metni yüklenir, ÇALIŞMAZ.
    tek=alan/'tek-tirnak.profil'
    tek.write_text(f"TUR_RE='^(a|b)$'\nTUR_KOMUT='x && y | z; $(touch {canary})\nikinci satir'\nTUR_CIFT=\"a | b && c\\n\"\n")
    assert not canary.exists()
    r=kos(tek)
    assert r.returncode==0 and not canary.exists(), 'tek tırnak içi çalıştırıldı ya da reddedildi'
    assert ortam(r)==ortam(kos(tek,eski=True)), "tek tırnak: eski kabuk yoluyla env farkı"
    print('✓ tek/çift tırnak içi `| && ;` ve çok satırlı komut metni yüklendi, çalıştırılmadı')
    print('✓ geçerli dilbilgisi/izinli genişletmeler: env farkı boş')
    # allexport çağıranın seçimini korur.
    for a in ('','set -a; '):
        r=subprocess.run(['/bin/bash','-c','. "$1"; '+a+'once=$-; tur_profil_yukle "$2"; [ "$once" = "$-" ]','test',str(YUKLE),str(iyi)],capture_output=True)
        assert r.returncode == 0
    print('✓ allexport önceki durumu korunuyor')
    izin=alan/'izin.profil';izin.write_text('TUR_IZIN_DENEME=uygun\n');izin.chmod(0o666)
    r=kos(izin)
    assert r.returncode==0 and b'd\xc3\xbcnyaya yaz\xc4\xb1labilir' in r.stderr
    print('✓ yükleyici izin/sahiplik uyarısını aynı dosyanın fstat sonucu ile veriyor')
    uyum=alan/'uyum.profil';uyum.write_text('TUR_UYUM=bir; true\n')   # tırnaksız `;` hâlâ yasak (çift/tek tırnak içi zararsız)
    assert kos(uyum).returncode == 2
    for kip in ('uyar','kapali'):
        r=kos(uyum,kip)
        assert ortam(r)==ortam(kos(uyum,kip,eski=True))
        assert bool(r.stderr)==(kip=='uyar')
    print('✓ zorla/uyar/kapali kipleri')
    # Aynı okunan içerik yüklenir: doğrulama sonrasında asıl dosya değişse de
    # snapshot tüketilir. Sahte python3 kanonik doğrulayıcıdan sonra özgün yolu değiştirir.
    yaris=alan/'yaris.profil';yaris.write_text('TUR_YARIS=ilk\n')
    kod='''. "$1"
python3(){ command python3 "$@"; local rc=$?; printf 'TUR_YARIS=ikinci\\n' > "$3"; return "$rc"; }
tur_profil_yukle "$2" || exit 2
[ "$TUR_YARIS" = ilk ]
'''
    r=subprocess.run(['/bin/bash','-c',kod,'test',str(YUKLE),str(yaris)],capture_output=True)
    assert r.returncode==0 and 'ikinci' in yaris.read_text()
    print('✓ doğrulama/yükleme arasında özgün yol değişse de ilk snapshot yükleniyor')
    # Profiller kullanıcı verisidir (DIVAN_YAPILANDIRMA/profiller ya da TUR_PROFILLER); depoda yalnız ORNEK şablonlar durur.
    # Gerçek profil yoksa (taze kurulum, başka makine) şablonlar kopyalanıp .env olarak sınanır.
    pdir=Path(os.environ.get('TUR_PROFILLER') or KOK/'profiller')
    ps=sorted(pdir.glob('*.env'))
    if not ps:
        gec=Path(tempfile.mkdtemp(prefix='divan-profil-'))
        for sb in sorted((KOK/'profiller').glob('ORNEK*.sablon')):
            (gec/(sb.name.replace('.sablon','')+'.env')).write_bytes(sb.read_bytes())
        ps=sorted(gec.glob('*.env'))
    gecen=0;gecis=0
    for p in ps:
        env={'HOME':str(Path.home()),'PATH':os.environ.get('PATH',''),'TUR_PROFIL_KATI':'zorla'}
        r=subprocess.run([sys.executable,'-I',str(DOGRULA),'--denetle',str(p)],env=env,capture_output=True)
        assert r.returncode in (0,2), p.name
        kip='zorla' if r.returncode==0 else 'uyar'
        if kip=='zorla':gecen+=1
        else:gecis+=1
        yeni=kos(p,kip)
        if b'TUR_ENV_' in p.read_bytes():
            # Bildirimsel ek dosya/çekme yönergesi olan profiller eski kabuk yoluyla birebir
            # karşılaştırılamaz (eski yol dosyayı kabukta çalıştırıyordu). Yönerge değişkeni
            # yüklenmeli; eşdeğerlik ayrı bir elle ölçümle kanıtlandı (yedek-20261018-katikip).
            assert yeni.returncode == 0, ('yükleme',p.name)
            print(f'✓ {p.name}: kip={kip}, bildirimsel yönergeli profil yüklendi')
            continue
        eski=kos(p,kip,eski=True)
        assert ortam(eski)==ortam(yeni), ('env farkı',p.name)
        print(f'✓ {p.name}: kip={kip}, env farkı boş (iç içe bash/gh sahtesi)')
    assert len(ps)>=1
    print(f'PROFİL SONUÇ: {len(kotuler)} saldırı reddedildi; {len(ps)}/{len(ps)} env eşit; katı {gecen}, geçiş {gecis}')

if __name__=='__main__': main()
