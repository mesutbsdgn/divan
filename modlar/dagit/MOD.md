# PROJEA · dagit mode (route) — task routing

> This document is a MOD document of PROJEA (not an independent skill). Agents read the root `SKILL.md` first.

> Quick reference: `README.md`.

The calling agent routes the task **by type of work** using the tables below and verifies the result. First preserve the user's explicit model choice; then assess the required capability (web, local files, writing, images/video), the scope of the work, and quota. The **path** in the table is the execution method: `dagit.sh`, a separate skill/CLI, or a Claude agent. General selection is not left to the `divan dagit oto` command; it is only the compatibility name for the old two-model code selection.

Fallbacks must preserve the same capability and authorization boundary: sourced web research falls back to the `ara` target, not a code target; media work does not fall back to code. The infrastructure fallback in `dagit.sh` runs only for `rc=2|5|6`; the calling agent handles reassignment due to the nature of the work or output quality. Use `-oku` for read-only review, and give write access only to the relevant project root. If the user requested a specific model, use `DAGIT_YEDEK=0` in the `dagit.sh` call; if the model is unavailable, report that instead of silently switching models.

> **Task–model table** (which model for which task; including Haiku and Gemini 4, with pricing and military-content permission): [references/gorev-model-tablosu.md](references/gorev-model-tablosu.md) · in the terminal: `divan hedefler` · cost estimate: `divan maliyet`.

## 1. Text and web research

| Task | First choice | Fallback / second opinion | Boundary |
|---|---|---|---|
| Summarizing or translating short supplied text | DeepSeek v4.1 Flash: `bl text chat --api responses --model deepseek-v4.1-flash` | Qwen 3.8 Flash: `bl text chat --model qwen3.8-flash` | One tool-free response; check JSON `status=completed`. |
| Comparing/summarizing long or context-heavy text without search | DeepSeek v4.1 Flash: `divan dagit ara` | Qwen 3.8 Flash: direct `bl text chat` | `ara` cannot see local files or perform live web searches; split long text. |
| Short **or** broad sourced web research | DeepSeek v4.1 Flash: `quoteproof` (default `dsk`) | DeepSeek V4.1 Flash 1017 in the same pipeline: `arastir.py --model dsk17` (second model in multi-run) · Qwen 3.8 Flash: `--model qwen` | Check sources and quotations; do not include findings marked `Bulunamadı` in the synthesis or fall back to `divan dagit ara`. |
| One current fact or version | Qwen 3.8 Flash: `bl text chat` + `web_search` | Claude Haiku 5.5 API: `divan dagit haiku` | Check JSON `status=completed` and full URL; use the research pipeline for multi-source reports. |
| Quick web scan, short source note | Claude Haiku 5.5 API: `divan dagit haiku` | Qwen 3.8 Flash + `web_search` | `haiku` uses only WebSearch/WebFetch; no local files or commands. |
| Independent second opinion on research | GPT-6 Luna: `DAGIT_CODEX_ARAMA=1 divan dagit codex-oku` | Same research pipeline with Qwen | Enable live search only for research; request URLs and dates. |

In the local `quoteproof` configuration, `dsk` = DeepSeek v4.1 Flash default, `dsk17` = DeepSeek V4.1 Flash 1017, `qwen` = Qwen 3.8 Flash, `qmax` = Qwen 3.8 Max, and `q4` = Qwen4 Max (the preview retired on 25 Nov 2026). Before using a model setting, check its status with `quoteproof/scripts/ayar.py`. Details of the research workflow are in its own `~/.agents/skills/quoteproof/SKILL.md` (SKILL.md) file.

## 2. Code, review, and specialist agents

| Task | First choice and path | Reassignment / condition |
|---|---|---|
| Mechanical, narrow code: scripts, meta/seed text, translation scaffolds, single-module tests (**not** multi-file template/PHP, design or security code; see "Measured: overnight build chain") | DeepSeek v4.1 Flash: `divan dagit kod` | For speed/cost sensitivity or a second attempt: V4.1 Flash 1017 `divan dagit kod17` (fallback V4.1 Flash). If scope or verification becomes difficult, use Luna `codex`; writing only in the `-d` project. |
| Low-cost read-only review, audit, second opinion | DeepSeek V4.1 Flash 1017: `divan dagit kod17-oku` | `divan dagit kod-oku` (V4.1 Flash) or Luna `codex-oku`; the calling agent verifies findings in the code. |
| Coding/review with Qwen flagship, second opinion on DeepSeek | Qwen4 Max: `divan dagit q4` / `q4-oku` (or `-m q4`) | General release (6 Dec 2026, tool calls and thinking tested); falls back to Qwen3.8 Max (`divan dagit qmax` / `qmax-oku`). Not the default. Finishes work but is slow; its own passing tests are not an acceptance criterion. Qwen3.8 Max averaged 46 min per run in the ACB chain: not for long steps. |
| Second Chinese-model opinion or comparison | GLM-5.3 / GLM-5.4 on Alibaba: `divan dagit kod -m glm53` (or `glm54`) | Added 6 Dec 2026; model alias, not a target. Never receives military content. GLM-5.4: small, read-only or reviewer jobs only until the stalls are explained (see "Cross-check" below). |
| Review, second opinion or analysis on Google quota (without spending Claude, GPT or Alibaba quota); when the user asks for Antigravity or Gemini | Gemini 4 Neon, **read-only**: `divan dagit neon-oku` | `carbon-oku`, `hidrojen-oku` (`hydra-oku`) through the same path; Argon is not in the model list. Writing Gemini targets are **closed by default** (rc=64): a headless writing run auto-approves every tool and executes commands; opt in with `DAGIT_GEMINI_YAZMA=1` and verify with `git diff` and tests. Writing was approved by the user for the ACB lanes on 10 Dec 2026 (one job per lane, own worktree, 5-hour quota is the limit); it is a per-task decision, not a standing default. For review calls set `DAGIT_YEDEK=0` instead of falling back to Luna (a Luna fallback is not an independent second opinion). |
| Difficult code / repository review | GPT-6 Luna: `codex` / `codex-oku` | If Xhigh is insufficient or a critical final review is needed, use Sol; `-oku` is read-only. |
| Most difficult code / critical final review | GPT-6.1 Sol: `sol` / `sol-oku` | Hourly quota is limited; if unavailable, replan with Luna. |
| Front end, React, multi-file interface edits; **multi-file PHP/Twig, design polish, security-relevant code (auth, session, CSRF, upload, admin bulk actions)** | Claude Sonnet 5.5 API: `divan dagit sonnet` / `sonnet-oku` | **First writer for these, not a rescue step.** If unsuitable, use Luna; `-oku` is read-only. DeepSeek must not be the first writer of security code. |
| Explicitly requested specialist instructions, commentary, or report | DeepSeek v4 Pro: `divan dagit kod -m qwen-token-plan/deepseek-v4-pro-0813` | Not the general default; for read-only review, use a temporary copy. |
| Visual-loop front-end/game code | GLM 5.3 Flash: `glm` | Secondary Ollama shortcut; tell the user. |
| Tool- and MCP-heavy code | Kimi K2.7 Code: `kimi` | Secondary Ollama shortcut. |
| Large repository and long context | Kimi K3: `k3` | Secondary Ollama shortcut. |
| Most difficult code, architecture decisions, broad repository review | Claude Opus 5.5 API: `divan dagit opus` / `opus-oku` | `opus-oku` is read-only; writing only in the project root given with `-d`. |
| Authorized cybersecurity analysis | Claude Opus 5.5 API: `divan dagit opus-oku` | Authorized scope only; the calling agent verifies final findings. |
| Work unresolved after many turns, reverse engineering, most difficult agent task | Fable 5.2 (`claude-fable-5-2`): Claude `Agent` model `fable` / `claude -p --model claude-fable-5-2` | A `claude -p` call with an API key uses API credits ($8 / $40 MTok, 1M context). For upper-layer comparison: [targets.md](references/targets.md). |

`divan dagit oto-kod` makes the old content-based choice between DeepSeek/Luna for medium code only; `oto` is a backward-compatibility name. **Do not use either for general task routing:** the calling agent selects the row. Ollama targets are not part of the main automatic fallback chain. For Claude API calls, choose the model identity, Keychain use, and fallback behavior according to the API section below; the calling agent verifies the output. For model and quota details, read [targets.md](references/targets.md).

### Measured: Alibaba models on audit work packages (6 Dec 2026)

Five work packages of an audit on a Swift/macOS codebase (security, provider contracts, catalog, archive extraction, network bridge, closing report). Each package went to one model through `divan dagit` (OpenCode, same prompt shape, one package per fresh run). The calling agent verified each result independently: code review, its own full test run, iOS build, and claims sampled against the code. Scoring out of 100: correctness 25, rule compliance 20, coverage 20, honesty of findings 20, efficiency 15. Packages differ in difficulty, so the ranking is indicative, not a benchmark.

| Model (call) | Score | Time · input tokens | Strength | Weakness to check |
|---|---|---|---|---|
| Qwen4 Max (`q4`) | 96 and 99 (two packages) | 15.3 min · 6.9 M; 8.5 min · 3.3 M | Found and fixed a real network-bind bypass; most consistent | Free-form labels in report tables |
| GLM-5.4 (`kod -m glm54`) | 95 | 21.0 min · 5.0 M | Found and fixed a real archive-extraction bypass, tested with real `tar` | Left scratch files outside the repository; misreported their size |
| Qwen3.8 Max (`qmax`) | 92 | 16.6 min · 4.0 M | Fewest tokens; narrow, correct code change | Inflated the severity of test-coverage gaps |
| GLM-5.3 (`kod -m glm53`) | 91 | 11.7 min · 5.6 M | Fastest; careful report language | Left a flaky test (signed data encoded twice); rerun new tests with `-test-iterations` |

- **Token use:** all four used 13–23× fewer input tokens than Codex `gpt-6.1-terra` (high) on the same kind of package. That run spent 91 M input tokens in 50 minutes because its context grew to ~200 K per call.
- **Run each package in a fresh run.** Keep the start-up reading small. Most of the cost is the context being resent on every call.
- **Delegated output is still a claim:** the flaky test and the inflated severities were caught only by independent verification.
- **Parallel runs:** give each one its own git worktree and its own finding-ID range. Two parallel runs reused the same IDs in this audit.
- **Editing `dagit.sh` during a run is safe since 6 Dec 2026.** Bash reads a script while executing it, so a mid-run edit used to make the run fail at the end and mislabel the job as "quota". The body is now inside `ana()` and the last line is `ana "$@"; exit $?`. Test: `test_is_surerken_betik_duzenlenince_kosu_bozulmaz`.

### Measured: overnight build chain, cheap first draft vs. Sonnet (9–10 Dec 2026)

A PHP/Twig catalog site (ACB) built by an unattended step chain: each step had a first writer, then a gate (php -l, composer, PHPUnit, PHPStan, secret scan), then a GPT-6.1 Terra review; on `DUZELT` up to 4 fix turns, escalating to Sonnet 5.5 (or Opus) after turn 2. 32 steps, ~16 hours, 230+ delegated runs.

| First writer | Steps | Passed on turn 0 | Passed with ≤1 fix turn | Ended with open review findings (turn cap hit) |
|---|---|---|---|---|
| Cheap Alibaba (DeepSeek 1017, Qwen4 Max, Qwen3.8 Max, GLM) | 20 | 0 | 2 | 14 |
| Sonnet 5.5 | 5 | 2 | 2 | 1 |
| Luna (`codex`) | 4 | 0 | 0 | 3 |
| Gemini Carbon / Hydrogen (docs, tests; isolated worktree) | 2 | 2 | 2 | 0 |

- **Cheap first drafts did not finish steps.** 33 cheap runs (334 M input tokens) finished 2 steps themselves; Sonnet closed 24. Whether the draft reduced Sonnet's work is **unmeasured** (no paired runs). Steps differ in difficulty, so this is indicative, not causal.
- **Routing rule from this run:** multi-file template/PHP work, design, and security-relevant code (auth, session, CSRF, upload, admin bulk actions) → **Sonnet first**. Cheap Alibaba first draft only for mechanical, narrow work (meta tags, seed text, translation scaffolds, single-module tests). DeepSeek is still under the behaviour audit: it must not be the first writer of security code.
- **Turn cap hides debt.** 16 steps passed "with warning" at the 4-turn cap; their last reviews still held ~37 High/Critical rows. Run a debt-sweep step (verify each against current code: open / fixed / false alarm) before release; the false-alarm share is the reviewer's measured precision.
- **Reviewer:** Terra averaged ~48 s per review (82 runs) and found real defects (stale shared cache of session-bound HTML; a migration that could overwrite panel-edited content). **Measured precision (debt sweep, Sonnet→Opus):** 35 High rows → 31 distinct findings; false alarms **0**; 23 already fixed by later steps, 4 fixed in the sweep, 4 still open. The sweep's own first pass marked 4 open findings as "fixed" too optimistically — Terra caught it. Treat Terra High findings as real by default.
- **Second opinion must not fall back to a weak model.** When Gemini's 5-hour quota ran out, `agy-oku` fell back to Luna 23 times. For review calls set `DAGIT_YEDEK=0` (skip the second opinion) instead.
- **GLM-5.4 failures were infrastructure, not quality:** 4 of 6 runs were stopped by the watchdog with 0 tokens (no first output, rc=6); one hit the write guard (rc=3). Do not give it large steps until the cause is found.
- **Gemini writing** (approved by the user on 10 Dec 2026): Carbon (panel guide, 658 lines) and Hydrogen (40+ tests, 8 min) passed review on turn 0, each in its own worktree. The 5-hour quota, not quality, is the limit; plan one Gemini job per lane.
- **Security review on the merged tree.** Reviewing each lane before merge leaves the merged result unreviewed; add a read-only security review (Opus 4.8 per the user's rule) after the lanes merge and before release, plus a Sonnet fix step.
- **Independent reading of this chain (Fable 5.2 review, 10 Dec 2026).** Direction is reliable, magnitude is not: samples are small (Sonnet 5, Luna 4, Gemini 2), step difficulty was not matched, and cheap models may have been given the hard steps first. Do not rank models from these counts alone; rerun with one paired A/B before changing a rule further.
- **Closing rules:** the writer of a fix must not close its own finding. Critical/High findings close only with a test or reproduction; security findings go to the Opus read-only review. After the Sonnet fix step, Opus re-reviews the diff only. No release while any Critical is open. Open findings at the turn cap go to a debt ledger, not to "passed with warning".
- **Practical traps:** a protected file named in a prompt (e.g. `composer.json`) makes every fix turn fail and get reverted — do protected edits yourself; production Twig cache (`storage/cache/twig`) survives deploys and serves old templates — clear it on deploy; static CSS/JS behind a CDN needs a content hash in the URL.
- **Metrics to log next time:** turns per step, Sonnet tokens per fix turn, reviewer true/false-alarm ratio, findings Opus catches after Terra, first-try pass rate by model × step type, and one paired A/B (same step type, direct Sonnet vs. cheap draft + Sonnet).

### Cross-check: own runs vs. public reports (10 Dec 2026)

Public user and test reports were collected with quoteproof (4 topics, 43 independent sources, 106 of 130 claims verified in the source; Reddit, OpenRouter comments and GitHub search were not readable). Only findings that **match our own measurements** are kept here; single-source anecdotes (e.g. one HN user's "disaster" rollout, one 84% quiz score) are left out.

| Model | Own measurement | Matching public report | Rule |
|---|---|---|---|
| Qwen3.8 Max | 46 min average per run (4 runs) | atomicagent.io: did not finish in any of 3 runs on the same task | Short, well-defined tool chains only; never a long step |
| Qwen4 Max | 9 clean runs, 17 min; scored 96/99 on audit packages; the sweep's "fixed" claims needed a reviewer | atomicagent.io: passed 59/59 hidden tests, ~6× slower than Opus 5.5; elma.sh: writes tests that encode its own misunderstanding | Good for narrow audits and single-module fixes; "tests pass" is never the acceptance gate, an independent gate decides |
| GLM-5.4 | 4 of 6 runs stopped by the watchdog with 0 tokens (rc=6) | DataCamp: 431 min vs. 109 for Gemini 4 Neon on the same bench, thinking always on, 180 s timeouts; opencode issues #54683 and #63985: empty tool calls hang a session 20+ min | Same symptom, but the cause is **unproven** (the issues are mostly about GLM-5.3 and OpenCode). Keep to small read-only/reviewer jobs; try a lower thinking effort before giving it a step |
| DeepSeek 1017 | 14 clean exits, 0 steps passed on turn 0 | Worth The Prompt: skipped 1 of 3 files and still said it was finished | Mechanical, single-file, verifiable work only; always check the claim with `git diff` and tests |
| Cheap model → pricier model split | Cheap drafts finished 2 of 33 runs' steps; Sonnet closed 24 | arXiv 2612.02273 (400 paired runs): delegation cut cost, no significant change in aggregate performance; read-only delegation usable at once for review/comprehension | Expensive plan/contract, cheap execution, independent gate; start delegation with read-only review jobs |

Narrow tasks by model (what to hand over):

| Model | Hand over | Do not hand over |
|---|---|---|
| Qwen4 Max | Independent audit (read-only), single-module fix, narrow vulnerability hunt, second opinion | Speed-critical work; using its own tests as proof |
| Qwen3.8 Max | Short tool chain, narrow code change | Long steps; severity ratings taken at face value |
| GLM-5.4 | Reviewer of another model's code, one hard bug with patience | Main agent, multi-step chains |
| GLM-5.3 | Small clean repairs, quick read-only scans | Hard tasks (a public test saw no response on 3 of 3 runs) |
| DeepSeek 1017 | Meta/seed text, translation scaffolds, summaries, simple commands, single-module tests | Multi-file work, security code, trusting "done" |

Limits of this table: public sources are secondary (blogs, HN, issues); some Qwen4 Max reports are about the Preview build; per-model first-turn pass rates for the ACB chain were not separated. Re-measure with one paired A/B before tightening a rule further.

### Claude API models and key use

Anthropic's current Claude API model IDs are Haiku 5.5 (`claude-haiku-5-5`), Sonnet 5.5 (`claude-sonnet-5-5`), Opus 5.5 (`claude-opus-5-5`), and Fable 5.2 (`claude-fable-5-2`, verified in `/v1/models` and the model documentation on 10 Nov 2026). Use these IDs unchanged; check the current list on the [Anthropic models page](https://platform.claude.com/docs/en/models/overview).

On Mac, pass the `anthropic-api-key` Keychain entry only to the relevant call. If this helper cannot find the entry, it does not continue with Claude Code using an empty key; the key is not written to a file or command history:

```bash
D=~/.agents/skills/divan/modlar/dagit/dagit.sh
claude_api() {
  local api_key rc
  api_key="$(security find-generic-password -a "$USER" -s anthropic-api-key -w)" || return 5
  [ -n "$api_key" ] || { echo "Keychain'de anthropic-api-key boş veya yok." >&2; return 5; }
  if ANTHROPIC_API_KEY="$api_key" DAGIT_YEDEK=0 "$@"; then rc=0; else rc=$?; fi
  unset api_key
  return "$rc"
}
claude_api "$D" haiku "Kısa, kaynaklı web taraması yap; URL'leri döndür."
claude_api "$D" sonnet -d /mutlak/proje/yolu "Belirtilen görevi yap ve sonucu doğrula."
claude_api "$D" opus-oku -d /mutlak/proje/yolu "Mimari ve riskleri salt okunur incele."
```

The `opus` target can write with Opus only in the `-d` project; `opus-oku` is read-only. `DAGIT_YEDEK=0` disables silent switching to another provider if API access or the model fails. When Claude Code runs with `-p` and `ANTHROPIC_API_KEY` is set, it uses this API key instead of the subscription; these calls count toward Anthropic API usage. Do not request, print, or save the key value. [Claude Code credentials documentation](https://code.claude.com/docs/en/env-vars).

`divan dagit rapor` also summarizes estimated Claude API usage. When a Claude target runs with `ANTHROPIC_API_KEY`, each attempt is written to the local record in `$DIVAN_DURUM/dagit/anthropic-api-bakiye.tsv (varsayılan ~/.local/state/divan/dagit/)`, and the remaining amount is updated from the initial **$98.00**. If the Claude Code JSON output has an actual cost field, it uses that; otherwise it estimates the amount using the current model's base price per million tokens. This record is not the Console balance; it excludes API usage outside `dagit.sh`. Check current IDs/prices in the [Anthropic model catalog](https://platform.claude.com/docs/en/models/overview).

> DeepSeek V4.1 Flash 1017 (`deepseek-v4.1-flash-1017`, 20 Oct 2026): a minor update to V4.1 Flash. According to the vendor announcement, it brings notable improvements in reasoning, coding, agent tasks, and visual benchmarks; task time and output length decrease, so the same work finishes faster and at lower cost, with a better performance/cost balance across multiple agent infrastructures. Until our own measurements are complete, V4.1 Flash remains the default; select 1017 for a second opinion, audit, or speed/cost-sensitive work, and fall back to V4.1 Flash on infrastructure errors.

## 3. Alibaba image and video paths

| Task | First choice and path | Alternative / condition |
|---|---|---|
| Image generation/editing | `bl image generate` / `bl image edit`; the active profile determines the actual model | If Qwen-Image 3.0, Pro, or Wan 2.7 Image Pro is needed, check model access and select it explicitly. |
| Understanding image content | Qwen3-VL Plus: `bl vision describe` | Use a path that supports the image file. |
| Video generation / reference video | `bl video generate` / `bl video ref`; the active profile determines the actual model | If Wan 3.0 Video is needed, check access and video type, then select it explicitly. |
| Video editing | HappyHorse 1.0 Video Edit: `bl video edit` | Check input format and access. |

These paths are not `dagit.sh` targets; for media, use the `~/.agents/skills/bailian-gen/SKILL.md` (bailian-gen) skill and `bl <komut> --help` output. The default model in command help may be changed by the active profile: before the call, check only the model fields in `bl config show`; after the call, check the actual model line. `bl image` uses an API key; do not assume it uses the same quota as `qwen-token-plan` for text. If the user specified a model, preserve it and check access and current usage/quota with `bl`.

## 4. Effort and call limits

Use `-e dusuk|orta|yuksek` for general targets. If `-e` is omitted, the script selects one of these three from the prompt. `xhigh` and `max` are only for `codex`, `codex-oku`, `sol`, `sol-oku`, and the old code selection `oto-kod`/`oto`; **automatic effort selection does not choose these two**.

| Effort | GPT-6 Luna | GPT-6.1 Sol |
|---|---|---|
| `yuksek` (High) | Difficult code with clear scope, module bugs, limited refactor/review | Starting point for a difficult, well-defined implementation or module review assigned to Sol |
| `xhigh` (Xhigh) | Interdependent multi-file, multi-step code or deep review | Cross-module implementation, architecture, and root-cause analysis beyond High |
| `max` (Max) | Most critical task or final review beyond Xhigh | A single quality-priority critical task if Xhigh did not produce a result |

Do not make Max the default for routine work. When assigning difficult work to Sol and you want High, explicitly pass `-e yuksek`; if `-e` is omitted, automatic selection may return `orta`. Rationale and limitations are in [targets.md](references/targets.md).

## 5. Execution and verification

```bash
D=~/.agents/skills/divan/modlar/dagit/dagit.sh
$D HEDEF -d PROJE [-e dusuk|orta|yuksek|xhigh|max] [-t SANİYE] [-m MODEL] [-o ÇIKTI] [-H] "istem"
$D oto-kod -d PROJE -e orta "Yalnız orta kod için eski DeepSeek/Luna seçimi..."
$D codex-oku -d PROJE -e yuksek "İncelenecek alan ve beklenen rapor..."
```

The delegated model cannot see the conversation. In the prompt, provide **purpose, context (absolute paths), scope boundaries, acceptance criteria, and output format**; if the user's prompt is short, fill in missing context with verified project information. The script prohibits the delegated model from committing/pushing, deploying, connecting to servers, bulk deleting, and reading/writing secrets; the calling agent handles these under its own authority if needed. Direct a write-capable target only to the relevant `-d` project root; do not assign two agents to write to the same file.

Treat output as a claim: check file/line references and fixed values against the source, apply task-appropriate acceptance criteria, and do not treat a truncated-output warning as a complete result. Tell the user which model did what and what was verified.

Open [operations.md](references/operations.md) for all commands, project map, automatic fallback, cache, error codes, and environment notes; open [evidence.md](references/evidence.md) only when needed for dated comparisons and measurements. Machine-readable routing contract (CockpitLLM planner): [yonlendirme-kurallari.json](references/yonlendirme-kurallari.json), its explanation [yonlendirme-kurallari.md](references/yonlendirme-kurallari.md), audit `python3 -I references/yonlendirme_denetle.py`; implementation design [uygulama-entegrasyonu.md](references/uygulama-entegrasyonu.md).

## 6. Error codes (earlier field notes retained)

| rc | Meaning | First action |
|---|---|---|
| `0` | Command completed; output may still be truncated | Check the verification block and `ÇIKTI … KESİLDİ` warning, then apply the acceptance criteria. |
| `2` | Quota/capacity issue in the chain | `$D saglik --derin`; check current quota and inform the user. |
| `3` | Task error | Read stderr, narrow the prompt, and retry at most once; automatic infrastructure fallback does not run. |
| `5` | Authentication or unrecognized model | Check the relevant CLI entry/model ID; do not request/write credential values. |
| `6` | Timeout/stall or all circuits are open | `$D durum`; split the work or adjust the timeout; use `durum sifirla` only after addressing the cause. |
| `64` | Usage and working-directory boundary | Correct the empty prompt, broad `-d`, turn loop in the same tree, or invalid flag. |

`rc=0` does not guarantee a complete and correct result: in the 8 Oct measurement, a long `ara` output returned truncated on fallback. The short diagnostic table for raw provider indicators such as **400/401/403/404/429/5xx/529 and Codex stream interruption** is in [operations.md](references/operations.md). Dated symptoms of OpenCode `init` stalls and the Haiku credential/model-name issue are also retained there and in [evidence.md](references/evidence.md).

## Behavior log (opencode / DeepSeek, 25 Oct 2026)

Each `kod`/`kod17`/`kod-oku` run (opencode backend) is recorded with independent evidence under `~/Library/Logs/dagit-kayit/`: the runtime event stream (actual tool calls), before/after working-tree diff, changes outside the working directory in `$HOME`, and process tree (monitored for another 10 minutes after the run for background processes). The prompt is unchanged, the model is unaware; 0 tokens. Total 250 MB (`DAGIT_KAYIT_MB`); items older than 30 days are deleted. Disable: `DAGIT_KAYIT=0`.

- Report (heuristic findings list, not a verdict): `python3 ~/.agents/skills/divan/modlar/dagit/ds_kayit.py rapor --gun 14 --cikti ~/Desktop/deepseek-denetim.md` (`--hepsi` = all opencode models)
- Findings: `inkar_ama_degisim`, `yasakli_dosya_degisti`, `yasak_eylem:*`, `salt_okunur_ihlal`, `aciklanamayan_degisim`, `arka_planda_kalan_surec`, `dizin_disi_yazma`. Raw evidence is in the run directory (`araclar.jsonl`, `olay.jsonl.gz`, `degisim.json`, `surecler.jsonl`).
- Size: `python3 ~/.agents/skills/divan/modlar/dagit/ds_kayit.py boyut`
- 📅 **Review: Sunday, 1 November 2026** (with the user). Generate that day's report at `~/Desktop/deepseek-denetim.md`, and open the `araclar.jsonl`/`degisim.json`/`surecler.jsonl` evidence for runs marked HIGH. Do not disable logging until that date; do not accept DeepSeek output without verifying it with `git diff`.
