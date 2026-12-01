# Diwan (TR: Divan)

**[TR](README.md) · EN** — One command that hands work to the right model, runs the unattended multi-agent development loop, and scans skills for security problems. The former `dagit`, `tur` and `skill-koru` are now three **modes** under one roof.

```
diwan route  …   (TR: dagit)  hand a task to the best-suited model
diwan loop   …   (TR: dongu)  multi-agent development loop (formerly "tur")
diwan guard  …   (TR: koru)   skill / plugin security scan
diwan doctor                  health check of all three modes
```
`divan` is the same command (Turkish name). Mode names work in either language: `divan route` = `divan dagit`.

## Migrating from the old names
| Old | New |
|---|---|
| `dagit.sh kod "…"` | `diwan route kod "…"` |
| `tur liste`, `tur baslat PROJECT` | `diwan loop liste`, `diwan loop baslat PROJECT` |
| `skill-koru` (`scan.sh`, `selftest.sh`) | `diwan guard tara` · `diwan guard oz-test` |
The old names **no longer work**; calling them prints an error and the replacement.

## Layout
`modlar/dagit` (route: dispatcher, rules, 534 tests), `modlar/dongu` (loop: driver, runners, gates, project profiles), `modlar/koru` (guard: SkillSpector wrapper, isolated venv), `tests/` (launcher tests, doctor). History of the three parts is preserved with `git subtree`.

## Fixed rules
No military/legal-code content goes to Chinese models (DeepSeek, Qwen, GLM). Delegated output is a claim: verify with `git diff` and tests. Prompts containing secrets are stopped (rc=65).
