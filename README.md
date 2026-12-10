<p align="center"><img src="assets/logo-256.png" alt="Divan logo" width="128"/></p>

<p align="center"><img src="assets/banner.svg" alt="Divan (Diwan)" width="100%"/></p>

<p align="center">
  <img src="assets/badges/surum.svg" alt="version"/> <img src="assets/badges/testler.svg" alt="tests"/> <img src="assets/badges/platform.svg" alt="platform"/>
  <img src="assets/badges/ajanlar.svg" alt="agents"/> <img src="assets/badges/guvenlik.svg" alt="security"/> <img src="assets/badges/lisans.svg" alt="license"/>
</p>

**🇬🇧 English** · [🇹🇷 Türkçe](README.tr.md)

# Diwan (Turkish: Divan)

> **One command, three jobs:** it **delegates** work to the right AI model, runs the unattended multi-agent **development loop**, and **scans skills for security problems**. It works the same whether you call it from Claude, Codex (GPT), Gemini, OpenCode or OpenClaw.

Diwan merges three formerly separate systems (`dagit`, `tur`, `skill-koru`) into one skill. `diwan` and `divan` are the same command.

## ✨ At a glance

| | Mode | Turkish | What it does | Example |
|---|---|---|---|---|
| 🧭 | **route** | `dagit` | Hands a task to the best-suited model; falls back on quota/auth errors; verifies the result | `diwan route codex -d . "write the tests"` |
| 🔁 | **loop** | `dongu` | Phased, gated, unattended dev loop with an implementer and a reviewer agent | `diwan loop start PROJECT` |
| 🛡️ | **guard** | `koru` | Scans skills/plugins for malicious patterns, prompt injection and data exfiltration | `diwan guard scan ~/.agents/skills` |
| 🩺 | **doctor** | `doktor` | Checks install, security gates and model CLIs; prints cause and fix | `diwan doctor` |
| 📋 | **jobs** | `isler` | Tracks delegated jobs and catches **dropped** ones | `diwan jobs` · `diwan wait ID` |
| ⚖️ | **decision / arbiter** | `karar / hakem` | Permanent decision ledger when models contradict each other | `diwan decision ...` |
| 🗺️ | **targets** | `hedefler` | Which job suits which model: price, military-content permission, strengths (Haiku and Gemini 4 included) | `diwan targets` |
| 💲 | **cost** | `maliyet` | API-equivalent cost from the job records; subscription/quota work is shown separately | `diwan cost --gun 30` |
| ✅ | **test** | `sinav` | One test gate; the whole file tree is defined in `tests/agac.json` | `diwan test --hizli` |
| ⬆️ | **update** | `guncelle` | Notifies you of a new GitHub release and updates in one command | `diwan update` |

> [!IMPORTANT]
> **Security rule.** Military/regulatory content (manuals, regulations, doctrine, operations, command and unit material…) is processed **only by Claude, GPT or Gemini**. It is never sent to DeepSeek, Qwen, GLM, Kimi and similar models — not by explicit choice, not through the fallback chain (`rc=67`). A prompt containing secrets or personal data goes to no model (`rc=65`), and if the scanner itself cannot run, nothing is sent either (`rc=66`, *fail-closed*).

## 🚀 Install

Pick one. All three need only **Python 3.9+, bash and git** — no pip dependencies, no accounts for Divan itself.

```bash
# 1) One-liner (macOS / Linux / Git Bash / WSL): clones to ~/.agents/skills/divan, links into agent apps + PATH
curl -fsSL https://raw.githubusercontent.com/mesutbsdgn/divan/main/install.sh | bash

# 2) As a command-line tool (pipx or pip; installs `divan` and `diwan`)
pipx install git+https://github.com/mesutbsdgn/divan.git

# 3) Manual
git clone https://github.com/mesutbsdgn/divan.git ~/.agents/skills/divan && ~/.agents/skills/divan/kur.sh
```

Check first without installing: `bash install.sh --check` (lists what is present and what is optional). Update later with `divan guncelle` (git installs) or `pipx upgrade divan-skill` (pipx installs); Divan tells you when a new release exists.

### What you need

| Needs | Required? | Notes |
|---|---|---|
| Python 3.9+ (stdlib only), bash, git | **yes** | Verified on Python 3.9 (macOS system) to 3.14. Windows: Git Bash or WSL. |
| `claude`, `codex`, `agy` (Antigravity), `opencode`, `bl` (Alibaba) CLIs | per model | Install only the ones you want to delegate to; `divan doctor` reports what is missing and what stops working. Each CLI needs its own account/subscription. |
| macOS Keychain entry `anthropic-api-key` | optional | Only to bill Claude API calls instead of a subscription. |
| `divan koru kur` (guard mode) | optional | Downloads NVIDIA SkillSpector into an isolated venv (~140 MB, needs network). |
| Disk | — | ~5 MB for the repo, ~9 MB as a pipx package. State lives in `~/.local/state/divan`. |

Personal settings go in `~/.config/divan/ortam.env` (`KEY=VALUE`), e.g. `DAGIT_GENIS_DIZINLER`, `DAGIT_SOL_SAAT`. Project profiles live in `~/.config/divan/profiller`.

> [!NOTE]
> Windows support is **designed but untested on a real Windows machine**: the Python backend (doctor, jobs, update, install) runs natively; the modes are shell scripts and need Git Bash/WSL. macOS is the primary target and is what the test suite was run on; Linux is untested (notification and sleep-prevention bits are skipped silently).

## 🧪 Usage

```bash
diwan route kod "write pytest for slugify"                 # DeepSeek (mechanical, single-module work only)
diwan route sonnet -d ~/project "multi-file PHP/Twig change" # Sonnet 5.5 (multi-file, design, security-relevant code)
diwan route codex -d ~/project -e yuksek "find the bug"    # GPT Luna
diwan route sol-oku -m gpt-6.2-sol -d . "critical review"  # GPT Sol 6.2, read-only
diwan route opus-oku -d . "write an architecture decision" # Claude Opus 5.5, read-only
diwan route neon-oku -d . "DX review"                      # Gemini 4 Neon, read-only
diwan route carbon-oku -d . "review this workflow"         # Gemini 4 Carbon, read-only (writing Gemini targets need DAGIT_GEMINI_YAZMA=1)

diwan jobs                         # ✓ done · ✗ failed (with reason) · ■ interrupted · ⚠ dropped
diwan wait 20261201-101035-ab12 --sure 900   # returns the job's exit code (124 timeout, 125 dropped)
diwan doctor --derin               # includes project state and the guard self-test
```

Targets, effort levels and fallback chains: [`modlar/dagit/MOD.md`](modlar/dagit/MOD.md) · loop: [`modlar/dongu/MOD.md`](modlar/dongu/MOD.md).

## 🧠 How it works

```
divan ─┬─ route ──▶ content class (military?) ─▶ secret scan (fail-closed) ─▶ delegate to model ─▶ verify output
       ├─ loop  ──▶ project profile ─▶ implementer ─▶ reviewer ─▶ phase gates ─▶ seal
       └─ guard ──▶ SkillSpector (isolated venv, pinned version) ─▶ summary report
```

- **Portable:** `diwan paths` shows the locations. State (logs, cache, job records) is **never written into the code folder**: `DIVAN_DURUM` (`~/.local/state/divan`, Windows `%LOCALAPPDATA%\divan`). Personal project profiles live in `DIVAN_YAPILANDIRMA/profiller` (`~/.config/divan`); the repo only ships `ORNEK*.sablon` templates.
- **Agent-neutral:** [`SKILL.md`](SKILL.md) and [`AGENTS.md`](AGENTS.md) are written for any agent; `diwan kur` links the skill into Claude, Codex, Gemini/Antigravity, OpenCode and OpenClaw skill folders.
- **Self-checking:** the doctor exercises the military-content gate and the secret scanner with sample input; an ERROR means a function is truly broken, a missing optional tool is only *info*.
- **Announces updates:** once a day, in the background, it looks at GitHub; when a newer version exists it adds a `[DIVAN-GUNCELLEME]` line to the output so the agent tells the user. Disable with `DIVAN_GUNCELLEME_KONTROL=0`.
- **Resolves contradictions for good:** when models disagree, evidence wins, not votes; outcomes go to [`kararlar/KARARLAR.md`](kararlar/KARARLAR.md).

## ✅ Tests

```bash
diwan test --hizli       # ~40 s: core + security/catalog + gate kit + guard + doctor
diwan test               # everything (~4 min); diwan test --modul dagit | --liste
# one by one:
python3 -I -m pytest -q tests                          # launcher, jobs, update, doctor, tree guard, gate (69)
(cd modlar/dagit && python3 -I -m pytest -q tests)     # route: routing, catalog, error classes, terms, security gates (667)
python3 -I modlar/dongu/kapilar/kapsam_test.py         # gate kit (40/40)
diwan loop test --dongu                               # loop exam on a fake project (74)
diwan guard oz-test                                    # poisoned sample must be caught
```

Real-model test records: [`tests/gercek-model-testi-20261201.md`](tests/gercek-model-testi-20261201.md) · three models' review of Divan: [`tests/incelemeler-20261201/`](tests/incelemeler-20261201/).

## 🗂️ Layout

```
divan, diwan, divan.cmd   launchers (bash / Windows)          SKILL.md, AGENTS.md   documents agents read
lib/divan.py              Python backend (doctor, jobs…)       kararlar/             permanent decision ledger
lib/sinav.py              `diwan test` gate                    tests/agac.json       definition of the WHOLE file tree + suites
modlar/dagit/             routing + security gates              modlar/dongu/          development loop
modlar/koru/              skill scanner (SkillSpector)          kur.sh, kur.ps1       installers
```

## 🌍 Language note

Documentation is English-first (README, SKILL.md, AGENTS.md, the `dagit`/`dongu`/`koru` mode guides and references). Still Turkish: the command output/messages of the tools, the file names of subcommands (`dagit`, `dongu`, `koru`, `baslat`…, with English aliases such as `route`/`loop`/`guard`/`start`), and the long internal reference notes under `modlar/dongu/resources/`, `modlar/dongu/ABOUT.md` and `ARASTIRMA.md`. A Turkish README is in [README.tr.md](README.tr.md).

## 🤝 Related skills

Divan works well next to the author's other agent skills (separate projects, each with its own repository and license):

| Skill | What it does |
|---|---|
| [**quoteproof**](https://github.com/mesutbsdgn/quoteproof) | Research you can check: cheap parallel workers must quote sources word-for-word, then zero-token Python verifies every quote, number and version. Use it for multi-source research instead of delegating web search through `route`. |
| [**turkce-ai-durulac**](https://github.com/mesutbsdgn/turkce-ai-durulac) (Durulaç) | Clean, de-AI and simplify Turkish text without changing meaning. |
| [**sinac**](https://github.com/mesutbsdgn/sinac) (Sınaç) | Audits lecture notes and teaching material across 32 disciplines; health-dose and abbreviation checks. |
| [**NVIDIA SkillSpector**](https://github.com/NVIDIA/SkillSpector) | The scanner behind `guard` mode (Apache-2.0; downloaded at install time, not bundled; Divan is not affiliated with NVIDIA). |

## 📜 License

Apache License 2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE). You may use, modify and redistribute Divan, provided you **keep the NOTICE and copyright notices (attribution) and mark significant changes** you make. Third-party material and its licenses: see NOTICE.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
