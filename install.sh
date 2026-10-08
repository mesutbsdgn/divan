#!/usr/bin/env bash
# Skill-Koru kurulumu: NVIDIA SkillSpector'ı bu klasördeki izole bir sanal ortama (.venv) kurar.
# Sürüm, tam commit SHA ile sabitlenir; "main" dalındaki değişiklikler kurulumu etkilemez.
set -euo pipefail
cd "$(dirname "$0")"

PIN_TAG="v2.12.0"
PIN_SHA="c7958a3268d9498644b22edb75d0f051bbc8cbfc"

if ! command -v uv >/dev/null 2>&1; then
  echo "uv gerekli (macOS: brew install uv)." >&2
  exit 1
fi

uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python "skillspector @ git+https://github.com/NVIDIA/SkillSpector.git@${PIN_SHA}"
.venv/bin/skillspector --help >/dev/null

echo "Kurulum tamam: SkillSpector ${PIN_TAG} (${PIN_SHA:0:7}) → .venv"
echo "Dene: ./selftest.sh   ·   Tara: ./scan.sh"
