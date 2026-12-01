#!/usr/bin/env bash
# Kaynaklanan kütüphane; ERE'nin kanonik Python tanımını kullanır.
FAZ_KIMLIK_ERE=$(python3 -I "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/faz_kimlik.py" --ere) || return 2
# ERE yakalama grupları nedeniyle sed grup numarası kullanmak yerine kimliği ayır.
tur_faz_aileleri(){
  grep -E "^#{2,3} \[([ x~!-])\] ${FAZ_KIMLIK_ERE}" "$1" \
    | awk '{print $3}' | sed -E 's/[0-9]+$//'
}
