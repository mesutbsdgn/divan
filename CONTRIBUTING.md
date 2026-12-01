# Contributing to Divan

Thanks for helping. Divan is licensed under Apache-2.0; by contributing you agree your contribution is licensed the same way, and that the NOTICE/attribution requirements stay intact.

## Setup
```bash
git clone https://github.com/mesutbsdgn/divan.git && cd divan
bash install.sh --check          # prerequisites
python3 -m pip install pytest    # the only dev dependency
./divan sinav --hizli            # ~40 s: core + security/catalog + gate kit + guard + doctor
./divan sinav                    # everything (~4 min)
```

## Rules of the tree
- **Every file belongs to a module and a coverage rule** in `tests/agac.json`; `tests/test_agac.py` fails for orphan files, dead rules and code without coverage. Add a rule when you add a file.
- **Tests never touch real user state.** `conftest.py` strips `DIVAN_*`/`DAGIT_*`/`TUR_*`; a session guard fails if `kayit.tsv`/`durum.json` change.
- **Targets and models**: routing lives in `modlar/dagit/references/yonlendirme-kurallari.json` (shared with a companion app; keep it byte-for-byte stable — edit text, do not re-serialize), model facts (family, price, military-content permission) in `modeller.json`. Gemini/Antigravity candidates for job types go in `modeller.json` (`ek_is_adaylari`), not in the shared file. Run `python3 modlar/dagit/katalog.py hedefler --md > modlar/dagit/references/gorev-model-tablosu.md` after changing either.
- **Security invariants** (do not weaken; tests enforce them): military/regulatory content goes only to Claude, GPT or Gemini (`rc=67`); a prompt containing secrets never reaches a model (`rc=65`), and a scanner that cannot run fails closed (`rc=66`).
- Version bump: `VERSION`, `SKILL.md` frontmatter `version`, and `python3 assets/uret.py VERSION TEST_COUNT`.
- No personal data, machine paths or internal project names in code, docs, tests or fixtures.

## Pull requests
Small, focused, with tests. Commit messages: short imperative summary. Documentation is English-first; Turkish originals of some internal references are kept as-is (see README).
