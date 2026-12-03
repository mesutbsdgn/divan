---
name: divan
description: >-
  Divan (EN: Diwan) — a multi-agent work system callable from ANY AI agent (Claude, Codex/GPT, Gemini/Antigravity,
  OpenCode, OpenClaw…). `route` (dagit) delegates work to the right model (Claude, GPT Luna/Sol, DeepSeek, Qwen, Gemini);
  `loop` (dongu) runs an unattended multi-agent development loop; `guard` (koru) scans skills and plugins for malware and
  prompt injection. Use when work should be handed to a cheaper or better-suited model, a second opinion is needed,
  the user says "delegate", "have Codex/Gemini/DeepSeek/Claude do it", "start the loop", or "scan this skill".
version: "0.3.1"
metadata:
  author: mesutbsdgn
  tags: [routing, delegation, multi-agent, loop, security, divan, diwan]
---

# Divan (EN: Diwan)

Single entry point: **`divan <mod> …`** (`diwan` is the same command). Old names (`dagit`, `tur`, `tur-baslat`, `skill-koru`, `yonlendir`) have been **removed**; invoking them returns an error.
Regardless of which agent calls it (Claude, Codex, Gemini, OpenCode…), the command and rules are the same: **the calling agent is the coordinator** and verifies the delegated result.

| Mode | EN | What it does | Invocation |
|---|---|---|---|
| **dagit** | route | Delegates the task to a suitable model | `divan dagit kod "…"` · `divan dagit codex -d DİZİN "…"` · `divan dagit sol-oku -m gpt-6.2-sol …` · `divan dagit opus-oku …` · `divan dagit neon-oku …` |
| **dongu** | loop | Multi-agent development loop (implementer + reviewer, phase gates, project profiles) | `divan dongu liste` · `divan dongu baslat PROJE` · `divan dongu doktor` |
| **koru** | guard | Skill/plugin security scan (NVIDIA SkillSpector, isolated) | `divan koru tara [YOL…]` · `divan koru tek YOL` · `divan koru oz-test` |

Administration: `divan doktor` · `divan isler` · `divan izle ID` · `divan bekle ID` · `divan karar …` · `divan hakem …` · `divan hedefler` (which task uses which model, price, military-content permission) · `divan maliyet` · `divan sinav` · `divan guncelle` · `divan kur` · `divan yardim`. `--help` is available for every mode.
Model selection tables and effort rules: `modlar/dagit/MOD.md`; target details: `modlar/dagit/references/targets.md`; loop: `modlar/dongu/MOD.md`.

Gemini (`neon`/`carbon`/`hidrojen`) is **read-only by default**: use the `-oku` form; writing forms need `DAGIT_GEMINI_YAZMA=1`.

## NON-NEGOTIABLE RULES
1. **Military/regulatory content may only be processed with Claude, GPT, or Gemini.** (Military manuals, regulations, doctrine, operations, unit/command content; including summaries, question generation, review, translation, and data in code.) It must not be sent to DeepSeek, Qwen, GLM, Kimi, or similar models — including explicit model selection or fallback chains. `divan dagit` enforces this: if content is classified as military, targets such as `kod`, `ara`, `q4`, `qmax`, `glm`, `kimi`… stop with `rc=67`, and DeepSeek/Qwen steps are removed from fallback chains. Classification: `DAGIT_ICERIK=askeri`, a `.divan-icerik` file in the working directory (first line `askeri`), or terms in the prompt. Reclassifying text caught by the content filter under another label (e.g. fiction) to bypass provider restrictions is **prohibited**.
2. **Prompts containing secrets/personal data are never sent to a model** (`rc=65`). They are also not sent if the secret scanner or content classifier cannot run (`rc=66`, fail-closed). “Permission” markers in the text are ignored for model-bound prompts. Never write a key value in a prompt, log, or report.
3. **Delegated output is a claim**: verify it with `git diff` and tests; lines marked ⚠ “dagit verification” are not accepted. Architecture decisions, secrets, push, deploy, and final verification remain with the calling agent.
4. For work involving cyberattack techniques, do not wait for Claude Sonnet/Opus/Haiku 5.5 (they will refuse); use `opus-oku` for authorized defensive analysis.

## Track delegated work
`divan dagit <model target>` records every run as a **job** (the prompt text is not saved). `divan isler` lists jobs; statuses: ▶ running · ✓ done · ✗ error (reason: quota/authentication/time/secret-data/content restriction) · ■ stopped · ⚠ **dropped** (process died, no completion record). Track a background run with `divan bekle ID --sure 900` (rc = job rc; 124 timed out; 125 dropped) or `divan izle ID`. Do not silently ignore a dropped job: tell the user and restart if needed.

## When models disagree
If multiple models give different results for the same task: (1) first run `divan karar ara KONU` — check whether it was decided before; do not reopen a decision without evidence; (2) extract conflicts with `divan hakem DOSYA…`; (3) verify deterministically (grep/test/command); a majority vote is not evidence; (4) ask the user about anything unresolved; (5) record the result with `divan karar ekle --konu … --karar … --gerekce …`. Decision log: `kararlar/KARARLAR.md`.

## Update notice
If you see a `[DIVAN-GUNCELLEME]` line in any `divan` output, tell the user there is a new version; do not update without their approval. If they approve, run `divan guncelle` (git ff-only + doctor; writes a rollback command if there is a problem). Checks run in the background once a day; disable with `DIVAN_GUNCELLEME_KONTROL=0`.

## State and configuration (not written to the code directory)
`divan yollar` displays locations. State is stored in `DIVAN_DURUM` (Linux/macOS `~/.local/state/divan`, Windows `%LOCALAPPDATA%\divan`): records, circuit breaker, cache, job records, and koru reports. Personal project profiles are in `DIVAN_YAPILANDIRMA/profiller` (`~/.config/divan`, Windows `%APPDATA%\divan`); only `ORNEK*.sablon` templates are kept in the repository.

## Installation and maintenance
`divan kur` links Divan into the skill folder of each installed agent app and adds `divan`/`diwan` PATH shortcuts. `divan doktor` checks installation, security gates (self-test), model CLIs, and jobs; every ERROR/WARNING includes a reason and fix (`--derin`: project state and koru self-test). Modes on Windows require Git Bash or WSL. Tests: `README.md` “Tests”.
