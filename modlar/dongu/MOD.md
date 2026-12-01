# Divan · dongu mode (loop) — multi-agent development loop

> This document is a Divan MOD document (not an independent skill). Agents first read the root `SKILL.md`.

Quick view: [README.md](README.md) · Version: **5.43.2**.
The reviewer does not write code; they independently verify, compact the state, and write the prompt.
Reviewer output goes to `reports/INCELEME_TurNN.md`; `reports/*_raporu.md` and
`reports/ACTIVE_REPORT.md` are reserved for the implementer. Task permissions and the driver's mutation seal:
[Invocation and setup](resources/cagri_ve_kurulum.md), as well as README.md.
Paths inside the source are relative to the skill root.

## Which files to read for each format

| Format / task | Required source |
|---|---|
| **Format 1 — manual:** report / next prompt | [Report review](resources/rapor_incelemesi.md), [persistent rules](resources/kalici_kurallar.md); for a new prompt, [template](resources/prompt_template.md) |
| **Format 2 — automatic:** install / run / diagnose | [Automatic loop](resources/otomatik_dongu.md); for role selection, [adapters](resources/roller_ve_adaptorler.md), and before running, [health check](resources/saglik_denetimi.md) |
| First bridge / state compaction | [File bridge](resources/dosya_koprusu.md); when initializing state, [state template](resources/state_manifest_template.md) |

## How to invoke

**Format 1:** Show the agent this file: “Verify the latest report, update `CURRENT_STATE.md` and
`ACIK_SORUNLAR.md`, and prepare the next prompt.” If file access is unavailable, provide the core and
required resources. The prompt is written both under its semantic name and to `prompts/ACTIVE_TURN.md`.
**Format 2:** Run the command in the agent's shell; writing an intention in chat does not start the loop.
First try one turn with `divan dongu liste`, then `divan dongu baslat ORNEK_PROJE 1`; stop it with `divan dongu dur PROJE`.
Full invocations, task mode, permissions, and setup: [Invocation and setup](resources/cagri_ve_kurulum.md).

### Quick command table — single entry point `tur`

| Command | What it does |
|---|---|
| `divan dongu liste` | Defined projects and readiness status |
| `divan dongu kur PROJE` | Creates a worktree and bridge |
| `divan dongu baslat PROJE [tur]` | Starts a capped loop |
| `divan dongu gorev PROJE\|--dizin DİZİN "görev" [--kabul "KOMUT"] [--kuru]` | Single-phase task and independent HEAD acceptance seal; details in README.md |
| `divan dongu faz PROJE 4` | Targets four phases from the ledger (§1b) |
| `divan dongu devral PROJE` | Takes over manual work and aligns the pointer; calls `baslat/faz` itself if needed |
| `divan dongu dur PROJE` | Stops cleanly |
| `divan dongu yol PROJE` | Ledger status |
| `divan dongu harita PROJE isaretle F03 --kanit "…"` | Marks a phase with evidence |
| `divan dongu nobetci PROJE --tur 15` | Resumes based on the reason for stopping (§1e) |
| `divan dongu paket PROJE` | Background package via the watchdog and agent-free closeout check; `--goster/--durum/--kontrol` |
| `divan dongu dogrula PROJE [--ornek N]` | Remeasures closed phase gates |
| `divan dongu sinav` | Tests critical paths in a fake project |
| `divan dongu doktor --ozet` / `divan dongu tani [PROJE…]` | Health check (§1c) |
| `divan dongu ikili [PROJE [UYG INC] [--uygula]]` | Checks and selects model/engine suitability; `--envanter` |
| `divan dongu github PROJE kur\|durum\|komut\|bekci [--arka\|--durdur]` | Phase branch, PR, measurement, and Issue management (§1h) |

Paths are resolved using `TUR_BECERI_KOK`; `TUR_SKILL` is for compatibility with legacy entry points.
Profiles are trusted local shell code; a permission warning does not provide isolation. Select combinations
with `divan dongu ikili`, not by writing a profile manually. All flags and the root/profile contract:
[Invocation and setup](resources/cagri_ve_kurulum.md).

## 0. Architectural Roles & Tool Agnosticism (Tool-Agnostic Topology)

The implementer does the work and reports it; the reviewer measures and writes the next prompt.
The file protocol is tool agnostic. Full contract and architecture:
[Roles and adapters](resources/roller_ve_adaptorler.md).

## 0b. Shared Skill — Which Application Can Take Which Role

Format 1 works with any tool that can read Markdown. In Format 2, the reviewer must write files;
an interface that only returns text requires a human bridge. Adapters/exit codes, the OpenClaw environment,
and model/effort selection: [Shared skill](resources/roller_ve_adaptorler.md).

## 1. File-Based Bridge (File-Based IPC) & Collision-Free Naming Standard

Prompt: `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md`; report: `reports/{PROJE}_{FAZ}_Tur{NN}_raporu.md`.
Write both to their active pointers; a single copy leaves a stale pointer. Start a fresh session each turn.
`CURRENT_STATE.md` is at most 20 KB; history is in `ARCHIVE_LOG.md`.
Naming and handshake: [File bridge](resources/dosya_koprusu.md).

## 1b. Roadmap — The Process's Single Source of Truth (Continuity Ledger)

`YOL_HARITASI.md` carries all work; without it, the loop runs in the old format. Do not scan the ledger with `grep -A` /
`sed -n`; use `yol-haritasi.py goster/sonraki`. The reviewer does not write to the ledger manually;
the driver processes the `FAZ_ID` and `.tur-faz-sonuc` decision. Format, dependencies, archive, and seal:
[Roadmap](resources/yol_haritasi.md).

## 1b+. Expand the Roadmap Through Research — `divan dongu arastir`

Before adding a new phase, read `ARASTIRMA.md` and the [research flow](resources/arastirma_akisi.md).
The researcher/planner does not write to the ledger; the candidate file must pass through the `arastirma-birlestir.py` gate.
It requires `amac`, measurable `kabul`, and real `kaynak`; do not repeat live/archive headings.
Research cannot start until the lock and running-loop gates are passed.

## 1c. Health Check — Inspect Before Running

`divan dongu doktor --ozet` / `divan dongu tani` are read-only; `baslat` also calls the health check.
Before running, inspect findings for pointers, branches, roles, paths, and conflicts. In-run thresholds and repairs:
[Health check](resources/saglik_denetimi.md).

## 1d. Project Card — A User Guide Stored Inside the Project

`divan dongu kart PROJE --uygula` generates the usage card and agent pointers; do not edit the card manually.
If the profile/ledger moves, regenerate it; `divan dongu brief PROJE` provides the session task.
Generation and staleness rules: [Project card](resources/proje_karti.md).

## 1e. Watchdog — Keeps the Loop Running During Unattended Runs

Reasons for restart, repair ceiling, and session budgets during unattended runs are governed by this section.
Read the [Watchdog rules](resources/nobetci.md) before using or diagnosing this command.

## 1f. Model Combination — Which Role Uses Which Model

Select the two roles separately; the reviewer must write files and measure acceptance independently.
Past model/access measurements and warnings:
[Model combination](resources/model_kombinasyonu.md).

## 1f+. Security Gate — military content and secrets (Divan 0.2.1)
`scripts/icerik-kapi.py` runs when the loop starts and **before every model call** (implementer, reviewer, research); same rule as `divan dagit`:
- **Military/regulatory content is processed only with Claude, GPT, or Gemini.** Classification: `TUR_ICERIK_SINIFI="askeri"` in the profile, `.divan-icerik` in or above the project root (first line `askeri`), `DAGIT_ICERIK=askeri`, or military terms in the prompt (any one is sufficient; declaring "normal" cannot override it). In the military class, OpenCode/OpenClaw runners, unrecognized runners, and DeepSeek/Qwen/GLM/Kimi/MiniMax names in `TUR_*MODEL*` variables stop the loop before it starts with **rc=67**.
- **If the prompt contains a secret, no model is called:** API key/password/token yields rc=65 (cannot be overridden by any setting); if the scanner/classifier cannot run, rc=66 (fail-closed). Values are not printed.

## 1g. Gate Kit — Crashing · Uncoupled Module · Declaration · Lock (5.29.0)

Crashing, uncoupled module, declaration, scope, and lock provisions are enforced for all projects through the same gates.
Read the [Gate Kit section](resources/kapi_kiti.md) when setting up a gate or evaluating a finding.

## 1h. GitHub Mode — The Loop Runs on Mac and Does Its Work in GitHub (5.36.0)

GitHub mode provides management through phase branches, PRs, measurements, and Issues; it is off by default.
Read the [GitHub Mode section](resources/github_kipi.md) before using this mode.

## 2. Progressive Disclosure Architecture

The core is the shared contract; open resources individually, only for relevant work.
A new prompt requires the template, state compaction requires the state template, and an automatic run requires the loop source.
Full responsibilities and loading rules for the layers: [Progressive disclosure](resources/kademeli_yukleme.md).

## 3. Project Profile & Context Budget

Project rules come from the profile: project memory first, then conversation; if information is missing, ask once.
Block B **≤ 6 KB**, total A+B **≤ 9 KB**; state and history are separate, and secrets are redacted.
Profile fields, limits, and budget contract: [Project profile](resources/proje_profili.md).

## 4. Report Review & State Compaction (Compaction)

Measure critical claims yourself; do not count inference as PASS, and clearly state what could not be accessed and why.
Extract embedded findings, assess drift, separate user decisions, and make measured decisions.
State goes in `CURRENT_STATE.md`, raw history in `ARCHIVE_LOG.md`. The seven steps in order:
[Report review](resources/rapor_incelemesi.md).

## 5. Prompt Anatomy (Prompt Caching & Prefix Freeze Order)

> [!CRITICAL]
> **PROMPT CACHING (PREFIX FREEZE) PRINCIPLE:**
> In LLM APIs (Alibaba, Anthropic, DeepSeek), KV-Cache provides an 80–90% quota reduction as long as the input text matches from the **beginning (prefix)**.
> Therefore, **Fixed Constraints and the Constitution must be at the beginning (Block A)**, and **Dynamically Changing Tasks must be at the end (Block B)**.

The prompt is generated as a SINGLE code block and written directly under its semantic name to `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md` (and, for automation convenience, to `prompts/ACTIVE_TURN.md`):

### BLOCK A: FROZEN PREFIX (Static — Exactly the Same Character for Character Between Turns)

> [!IMPORTANT]
> **5.34.0 — The driver, not the model, places Block A.** If `<PROJE>.blok-a.md`
> exists in the profile directory (or if `TUR_BLOKA_DOSYASI` is provided), the loop and `divan dongu devral`, immediately after the reviewer writes the prompt,
> restore Block A from that file using `scripts/blok-a-sabitle.py`: `ACTIVE_TURN.md` and
> the prompt with the matching name are corrected byte for byte, Block B is untouched, and the drift is logged as
> `⚠ Blok A: inceleyici kaydırdı → sürücü geri yükledi`. Why: in PROJEF on 19 Sep 2026 there were three drifts in one day, in three forms (extra blank line · spelling corruption · revert to an old version); the “copy byte for byte” rule was written down and did not prevent them. Deliberate upgrades are now the **human's** job: update the frozen
> file (and the md5 in the constitution). To correct an earlier prompt:
> `blok-a-sabitle.py --donmus profiller/<PROJE>.blok-a.md prompts/<dosya>.md`
1. **System Constitution & Absolute Constraints:** Profile invariants, project constants protection, CI watchdogs, deliberate breakage principle.
2. **Standard Report Format:** Actual test counts, commit SHAs, deliberate breakage evidence, deviations, unmeasured items, duration. Requirement to write the report to **`reports/ACTIVE_REPORT.md`** and the permanent report file **named in Block B §1**.
   > 🔴 No turn number may appear in Block A — if a path containing `{NN}` is written here, the prefix cache fails from that line onward (measured case: §6A “The single character that breaks the prefix”).
3. **Stop-and-Report Protocol:** Immediate stop rule for a fork in the road, mandatory rule violation, budget overrun, or security surprise.

> **What Block A must not contain (anything that breaks the prefix):** turn number · commit SHA · date · counter
> values · turn-specific filename. All of these belong in Block B.
>
> ⚠️ **NUMBER ≠ NUMBER — distinguish contract numbers from measurement counts.** Some numbers in Block A are LEGITIMATE;
> others break the prefix. What distinguishes them is not their size, but **who changes them**:
> - ✅ **Contract number** — a human must decide to change it; the day it changes, it is already a new Block A version: `max_concurrent=4` · `timeout=900s` · `UID 1000` · `#39ff14` · threshold values.
> - 🔴 **Measurement count** — changes on its own as work progresses: test count · **watchdog count** ·
> API endpoint count · screen count · gate N/N ratios. These belong in Block B §5 (the only place for counters).
>
> **One-question test:** *“Can this number change during normal development without anyone making a deliberate decision?”* If yes, it cannot go in Block A.
>
> 🔬 **Real case (PROJED Tur68).** The prompt was perfect in every measurement — 6.667 B total, 4.186 B Block B,
> no turn number, six sections, fresh pointer. But Block A item 4 read:
> *“All **6 JS watchdogs** in the CI pipeline (`web_panel`, `guard_ui`, `infographic`, `topo`, `pipeline`,
> `i18n_parity_check`) ... must be clean.”* Both the number and the six-name list are measurements: on the day the 7th watchdog
> is added, Block A changes and the prefix breaks from that line onward — exactly what a turn number does. Correct version: *“All JS watchdogs in the CI pipeline and Python tests must be clean”*; the number and list belong in Block B §5. If you need to change Block A,
> this is a deliberate “Block A version upgrade”: write the reason in the report, and all subsequent turns use the new
> text byte for byte. Verify it yourself: the md5 of the new prompt's Block A must match the previous one:
>
> ```
> awk '/^=== BLOK B/{exit} {print}' prompts/ACTIVE_TURN.md | md5
> ```
>
> Two pitfalls: (1) Do not drop the `^` anchor — the string `=== BLOK B` also appears in quotes in Block A's integrity item, so a search without the anchor splits at the wrong place. (2) Keep the method fixed between turns — command substitution `$(...)` trims the final newline, producing a different md5; always use the same pipeline.

### BLOCK B: DYNAMIC SUFFIX (Turn-Specific — The Changing Part)
Block B has **six sections**; each piece of information appears in only ONE section.

4. **§1 Identity + Purpose:** Turn ID, **this turn's report filename**, prompt file, what the turn will and will not do (one sentence), topology (SERIAL / PARALLEL-SAFE), and starting state (directory · branch · HEAD SHA · passed/failed/skipped) — all in one block.
5. **§2 Target Files + Inherited State (Pull):** Do not paste code blocks; a table of file paths + their role in the turn (read/modify/run), followed by 1–2 sentences of context inherited from `CURRENT_STATE.md`. *Do not repeat the file list in any other section.*
6. **§3 Firm Boundaries:** What WILL NOT be done + the turn-specific application of the confidentiality rule + the **formula** for expected values (not the result).
7. **§4 Atomic Tasks (2–3 at most):** EVIDENCE for each and a red-first (deliberate breakage) step. *There is NO separate “summary” section for breakage steps.*
8. **§5 Hard Acceptance Criteria and Counters:** The **single source** for counters and watchdog targets. *Do not repeat them in §3.*
9. **§6 Time Budget and Closeout:** Duration, full test suite (at most once, at the end), commit format, closeout seal (`=== TUR PROMPTU SONU ===`).

---

§5 summary: fixed Block A at the beginning, six-section dynamic Block B at the end; counters appear only in B §5.
For a new prompt, read the [full template](resources/prompt_template.md); preserve the Block A provisions above exactly.

## 6. Persistent Rules (Learned from Real Failures and Quota Spikes)

The following eight critical rules apply every turn. Other rules are also binding;
read the [full persistent rules](resources/kalici_kurallar.md) during review and prompt generation.

### A. Token Economy and IPC Rules

- **File-based handshake is required:** Reports and prompts are not pasted into chat; they are transferred through `reports/` and `prompts/` directories.
- **Fresh session every turn (Fresh Session):** Since live memory is kept in `CURRENT_STATE.md`, do not leave the reviewer session open for hours; start a fresh chat each turn.
- **Prompt Caching must not be violated (Prefix Freeze):** Do not change the order or heading of fixed rules even slightly between turns. Dynamic content (SHA, tasks) always stays at the bottom.
- **Pull architecture, not Push:** Do not paste code blocks or raw grep excerpts into the prompt. Give the agent the file path, symbol, and expected interface; require it to read the body itself (`read_file` / tool).

### B. Verification and Evidence Rules

- **Do not say “verified” without measuring.** Inference ≠ measurement. Report anything that cannot be measured as “not measured.”
- **Prove that a new test can fail (Deliberate Breakage).** A protection test that does not turn red proves nothing. When adding new protection, deliberately create a violation and include the raw log showing the test caught it in the report.
- **Time budget in every prompt; full test suite at most once per turn.**
- **Secrets must never enter argv/environment variables.**

Negative controls, rollback, source limits, and other evidence requirements:
[Verification and evidence](resources/kalici_kurallar.md).

### B2. Acceptance Gate Measurement Hygiene (summary — details: `resources/kabul_kapisi_olcum_hijyeni.md`)

Audit the payload and what the test actually measures; do not mistake the final pipeline command for tool output.
Before measuring acceptance, read [measurement hygiene](resources/kabul_kapisi_olcum_hijyeni.md) and
the [original B2 items](resources/kalici_kurallar.md).

### C. Project Isolation & Cross-Leak Prevention (Anti-Leakage)

Use only the active project context/profile; do not read other `.env` files in bulk.
Do not leave foreign project names/paths; use placeholders in examples. Full isolation and leak scan:
[Persistent rules C](resources/kalici_kurallar.md).

### D. Unattended Run Rules (night of 9 Sep 2026 · 3 projects · 30 turns · measured)

D1–D15 remain in force exactly; during unattended runs and reviews,
read the [Unattended Run Rules](resources/gozetimsiz_dersler.md).

### E. 17 Sep 2026 — Unattended Implementer Lessons (four projects · one week · measured)

Lessons E1–E11 and version reductions remain in force exactly; for implementer work/gate review,
read the [Unattended Implementer Lessons](resources/uygulayici_dersleri.md).

## 7. Tone and Format

- Write the prompt in the implementer agent's language and in the imperative; avoid ambiguous requests.
- Write review output to the semantic filename `prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md` and active pointer `prompts/ACTIVE_TURN.md`.
- Always give run instructions to the user in this format:
  > `"prompts/{PROJE}_{FAZ}_Tur{NN}_{KONU}.md dosyasını oku ve turu yürüt."`
- **Report Prompt Token Size:** State the approximate token size of every prompt you generate (e.g., `Prompt boyutu: ~1.850 token — Prefix Cache uyumlu`).
- Keep `CURRENT_STATE.md` up to date each turn.

---

# FEATURE 2 — Unattended Automatic Loop (Unattended Loop)

> **This section has moved to Layer 3:** `resources/otomatik_dongu.md` (~10 KB).
> Roles and adapters · running with project profiles · stop gates (stale pointer,
> JSON usage measurement) · open issue ledger · step-count-squared cost model ·
> absolute security rules · process management — all are there.
>
> **When to open:** if the user wants to set up an automatic/unattended loop, run `tur-dongu.sh`,
> configure a profile (`profiller/*.env`), or stop/diagnose a running loop.
> **When NOT to open:** if the user pasted a turn report and wants the next prompt (manual format) —
> everything that flow needs is in §0–§7 above. This distinction applies the skill's own Progressive Disclosure
> principle (§2) to itself: reading 10 KB was unnecessary for manual format.
