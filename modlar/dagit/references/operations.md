# dagit operating details

Read this file when assembling a command, resolving a quota/identity/timeout error, or inspecting cache/backup behavior. Target selection is in [SKILL.md](../SKILL.md), and model decisions are in [targets.md](targets.md). The ultimate source for runtime behavior is `dagit.sh` and `dagit_yardim.py`.

## Commands

```bash
D=~/.agents/skills/divan/modlar/dagit/dagit.sh
$D HEDEF [-d DİZİN] [-e dusuk|orta|yuksek|xhigh|max] [-t SANİYE] [-m MODEL] [-o ÇIKTI] [-H] (PROMPT_DOSYASI | - | "metin")
$D oto-kod -d PROJE "Yalnız orta kod için eski DeepSeek/Luna seçimi..."
$D harita -d PROJE [--yenile]
$D saglik [--derin]
$D durum [sifirla]
$D rapor
$D istem-kontrol DOSYA|- HEDEF
$D sablon ANAHTAR.. [--dev] [-n N]
$D sir-tara [--hafiza] [YOL..]
```

- `-d` must be the root of a single project; writable targets do not work in home directories or broad shared roots. If the script sees `tur-dongu` in the same tree, it stops the writing target. Do not route two agents to write to the same file.
- General task routing is in the tables in [SKILL.md](../SKILL.md). `oto-kod` performs only the old two-model code selection; `oto` is an alias for legacy calls. Do not expect it to select web, media, or a dedicated Claude agent.
- `-H` prevents adding the existing project map to the prompt. `-o` saves output to a file. Use `--` before plain prompt text that starts with a hyphen.
- For calls through the Bash tool, set an approximately 600-second tool timeout for `ara`/`kod`/`codex-oku`; run large Codex and map tasks in the background. Run independent parts with separate `-o` files.
- Write long prompts to a file; the delegated model cannot see the calling agent's chat. The prompt should include `amaç`, `bağlam`, `kapsam`, `kabul ölçütü`, and `çıktı biçimi`. The script runs `istem-kontrol` and secret/PII scanning; `DAGIT_ISTEM_KONTROL=0` disables it. `sablon` searches the local `veri/prompts.csv`.

## Actual application of effort

| `-e` | Codex | OpenClaw | OpenCode (Alibaba) |
|---|---|---|---|
| `dusuk` | `low` | `low` | thinking off |
| `orta` | `medium` | `medium` | thinking on, budget 4000 |
| `yuksek` | `high` | `high` | thinking on, budget 16000 |
| `xhigh` | `xhigh` | not applicable | not applicable |
| `max` | `max` | not applicable | not applicable |

`xhigh`/`max` are accepted only for `codex`, `codex-oku`, `sol`, `sol-oku`, `oto-kod`, and legacy `oto` inputs. `oto-kod` selects Codex for these two. If Codex work falls back to OpenCode because of an infrastructure error, it uses the supported `yuksek` variant.

If `-e` is omitted, `dagit_yardim.py efor` selects only `dusuk|orta|yuksek` based on difficult-task words, file count, and prompt length; the Codex target's floor is one level higher. An explicit `-e` overrides the decision. Set `DAGIT_OTO_EFOR=0` to disable automatic selection. OpenCode variants depend on the `qwen-token-plan.models.*.variants` definitions in `~/.config/opencode/opencode.jsonc`.

## Project map and result cache

- `$D harita -d PROJE` makes one read-only Codex call to produce an architecture summary of at most approximately 130 lines; subsequent code/Codex prompts include the map and files changed since the last commit. If the map is older than 21 days or more than 60 files have changed, a refresh is recommended; it does not happen automatically. `--yenile` explicitly refreshes it; `DAGIT_HARITA=0` disables it completely.
- Only `ara` and `codex-oku` results are cached. The `ara` key includes the day; the `codex-oku` key includes directory + HEAD + uncommitted changes. Codex read results are not cached in directories outside Git. Writing targets do not return cached results. `DAGIT_ONBELLEK=0` forces a rerun.
- The `kayit.tsv` history may affect fallback order if the first backend's three-day infrastructure success rate deteriorates. This reordering does not happen for calls with `-m`; `DAGIT_OGREN=0` disables it. The circuit breaker responds faster to a single infrastructure error.

## Fallback chain and limits

Fallback is attempted only for infrastructure errors (rc 2 quota, 5 identity, 6 hang/timeout). There are two additional internal classes in the Claude branch (the external rc does not change; only the circuit breaker reason differs): API balance depleted ("Credit balance is too low") rc 2 + breaker code 122 (1 hr), and model identity not recognized by the CLI (`unrecognized_model`) rc 5 + breaker code 121 (10 min; it previously closed for 6 hr). Classification is centralized in `dagit_yardim.siniflandir_claude`. The guard (`bekci`) now stops the model CLI process group when it receives SIGTERM/SIGINT/SIGHUP or when the calling `dagit.sh` dies (`DAGIT_ANA_PID`, including SIGKILL); it measures durations with `time.monotonic`. Task failure (rc 3) does not trigger automatic fallback. `DAGIT_YEDEK=0` disables fallback. `-m` selects only the first model; when the user requests a specific model, also set `DAGIT_YEDEK=0` to prevent a silent model change. If the fallback chain does not preserve the required capability, disable automatic switching; the calling agent assesses reassignment.

| Initial target | Order on infrastructure error |
|---|---|
| `ara` | token-plan DeepSeek → token-plan Qwen 3.8 Flash (optional addition: `DAGIT_ARA_EK_MODEL`) |
| `kod` | OpenCode DeepSeek → Codex Luna |
| `codex` / `codex-oku` | Codex Luna → OpenCode DeepSeek (plan mode for read-only target) |
| `sol` / `sol-oku` | GPT-6.1 Sol → GPT-6 Luna → OpenCode DeepSeek |
| `sonnet` / `sonnet-oku` | Sonnet 5.5 → Codex Luna (read-only for read-only target) |
| `haiku` | Full identity `claude-haiku-5-5` → `haiku` alias; actual model appears in stderr (`claude_api` disables fallback for an exact model) |
| `opus` / `opus-oku` | Opus 5.5 API identity `claude-opus-5-5`; `-oku` is read-only, with no automatic fallback to another model |
| `glm` / `kimi` / `k3` | OpenCode Ollama shortcut → Codex Luna |

If Sol has reached `DAGIT_SOL_SAAT` runs in the last 60 minutes (default 4), it automatically switches to Luna. `-m gpt-6.1-sol` bypasses this limit; do not use it to balance quota. The circuit breaker waits 60 minutes for quota, 15 minutes for hangs, and 6 hours for identity errors. `$D durum` shows the current gates; `$D durum sifirla` force-resets them.

## Verification and debugging

Successful `kod`/`codex`/`codex-oku` output gets an automatic verification block appended: it checks that file:line references exist and validates `SABİT_ADI = değer` claims. If there is a warning line, do not use the claim without verifying it. The `ÇIKTI MODEL ÇIKTI-TOKEN SINIRINDA KESİLDİ` marker means output is partial; split the task. The script does not cache it. Even if the block is clean, the calling agent applies the acceptance criteria; for web facts, open the critical source.

For `bl text chat --api responses`, shell `rc=0` alone does not mean completion. On Oct 10, a short web query returned `status=incomplete`, `incomplete_details.reason=max_output_tokens`, and a truncated URL with `--max-tokens 300`; the same query completed with a limit of 1200. Use `--output json` and check `status`, `incomplete_details`, response text, and URL integrity. If truncated, rerun once with a sufficient limit or narrow the prompt before delivering the output.

Reasoning tokens can also consume the output limit in short DeepSeek text without search: on Oct 10, `--max-tokens 100` returned `status=incomplete` with only a “Server stopped” fragment; at 400, a single sentence completed. The same task through `divan dagit ara` reported approximately 50 thousand input tokens, while a direct `bl` call showed 90 input tokens. This is a task measurement; do not present it as a general cost or quality ratio.

For a multi-source `quoteproof` result, do not include `Bulunamadı` claims from `dogrulama.md` in the report; synthesize from the `notlar-temiz` copy if available. In a short Python trial on Oct 10, 8 of 12 findings were verified, 2 partially matched, and 2 could not be found in the source. This is not a general success rate; it is the audit of that trial only.

The model name in the report comes from actual CLI/API output, not the planned target. `bl image`/`bl video` help defaults can be affected by the active profile; read only the `default_*_model` fields from `bl config show --output json`, and do not show secrets. The Oct 10 profile selected `wan2.7-image` for images and `happyhorse-1.1-t2v` for video.

| rc | Meaning | First step retained from the previous version |
|---|---|---|
| 0 | complete | read the verification block and truncation warning; verify acceptance criteria separately |
| 2 | quota/capacity issue across the whole chain | `$D saglik --derin`; tell the user the result; check quota live |
| 3 | task error | read stderr; simplify the prompt and make at most one targeted retry; automatic fallback does not run |
| 5 | identity or model identity issue across the whole chain | For Codex, check ChatGPT app sign-in; for OpenClaw, run `openclaw secrets audit --check`; for Claude API, check the `anthropic-api-key` Keychain entry and model identity; do not print the key value |
| 6 | timeout/hang or all circuits closed | `$D durum`; if needed, increase `-t` or split the task; use `$D durum sifirla` only after resolving the underlying issue |
| 64 | usage/directory limit | Fix an empty prompt, broad `-d` root, turn loop in the same tree, or invalid flag |

### Provider error signatures (Oct 10, 2026 scan)

These are not `dagit.sh` exit codes; they are stderr/API messages from underlying tools. **Do not diagnose from the HTTP code alone:** read the adjacent subcode/message. Reddit links are examples encountered; use official documentation for causes and remedies. Do not apply the same remedy to an unseen error just because its number looks similar.

| Raw marker | First check and action | Basis |
|---|---|---|
| `400 Range of input length…` / `413 request_too_large` | Prompt or history is too large: split the input and open a new session if needed; do not repeat the same large request. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/token-plan-team-faq), [Claude](https://platform.claude.com/docs/en/api/errors), [Reddit example](https://www.reddit.com/r/ClaudeCode/comments/1np73ec) |
| `400 …reasoning_content…must be passed back` | DeepSeek reasoning + tool history may not have been passed back in full. Do not keep retrying with prompt changes; inspect tool/provider compatibility and version. These examples are from OpenCode Go/direct DeepSeek; do not assume this occurs in local Token Plan without observing it. | [DeepSeek](https://api-docs.deepseek.com/guides/thinking_mode/), [Reddit example](https://www.reddit.com/r/opencodeCLI/comments/1uco67e/if_you_pay_for_opencode_go_12_of_15_models_break/) |
| `401 InvalidApiKey` / `invalid access token` | For Alibaba, check that the Token Plan key, plan Base URL, and region match; do not write the key value to logs. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/error-code), [Reddit example](https://www.reddit.com/r/Qwen_AI/comments/1v2dxhz/first_time_user_always_get_401_error_but_with_a/) |
| `403 AccessDenied` / `Model.AccessDenied` | Check model permission, plan, workspace, and whether the model was removed before retrying credentials. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/error-code) |
| `404 model not found` / `ProviderModelNotFoundError` | Verify provider/model identity and plan access with `opencode models`; do not use another provider's model name. | [OpenCode](https://docs.opencode.ai/docs/troubleshooting/), [Reddit example](https://www.reddit.com/r/opencodeCLI/comments/1szxvz4/providermodelnotfounderror/) |
| `429 Throttling.RateQuota` / `BurstRate` | This is a **rate/concurrency** limit: wait if `retry-after` is present, and reduce parallel workers and call rate. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/error-code) |
| `429 insufficient_quota` / `…week quota exhausted` | This is a **period quota** limit: check usage and reset time; an immediate retry will not solve it. | [Alibaba](https://www.alibabacloud.com/help/en/model-studio/token-plan-team-faq), [Reddit example](https://www.reddit.com/r/Qwen_AI/comments/1wn41fz/what_usage_are_you_getting_on_the_individual_lite/) |
| `500/502/503/504` / `ECONNRESET` | Could be a transient server/transport error; distinguish the status page from local network/proxy messages. Check written files before a limited retry with a wait. | [Claude](https://platform.claude.com/docs/en/api/errors), [Reddit example](https://www.reddit.com/r/opencodeCLI/comments/1umd323/bad_gateway_errors_right_now/) |
| `stream disconnected before completion` | If the Codex stream drops, the result state is uncertain; inspect session/worktree state and changes, then resume or retry. | [OpenAI](https://developers.openai.com/api/docs/guides/agents-api/errors), [Codex issue](https://github.com/openai/codex/issues/22010), [Reddit example](https://www.reddit.com/r/codex/comments/1r155cr/constant_stream_disconnections_with_codex_desktop/) |
| `529 overloaded_error` | Temporary Claude overload: do not treat it as a quota/identity error; after a short wait and status check, make a limited retry or use a suitable alternative model. | [Claude](https://platform.claude.com/docs/en/api/errors), [Reddit example](https://www.reddit.com/r/ClaudeCode/comments/1rwi63l/overloaded_error/) |

`rc=0` means the *command* completed: on Oct 8, the first attempt for a long `ara` input returned `rc=6` after 258 seconds, while the fallback response returned `rc=0` despite being truncated. When the script sees the `Reply truncated…` marker, it adds the `ÇIKTI MODEL ÇIKTI-TOKEN SINIRINDA KESİLDİ` warning and does not cache the result. Split long text into chunks of approximately 3,000 words; if there is a warning, do not treat a partial report as complete.

If OpenCode hangs during `init` without producing even the first event, the guard stops it with `rc=6`. In the Sep 25 observation, permission prompt, concurrency, repository size, lock file, and model catalog were each checked as possible causes; the root cause was not proven. Therefore, the automatic guard only limits the symptom. The morning explanation that it “asks for external_directory permission” was not confirmed by logs; do not repeat it as a diagnosis.

On Oct 9, `OAuth session expired` was observed for `claude -p`: `sonnet`, `sonnet-oku`, and `haiku` may return `rc=5`; refresh the `claude` sign-in in the terminal. Claude Code 2.1.291 rejected the full `claude-haiku-5-5` identity with `unrecognized_model`; the script tries the `haiku` alias and writes the actual responding model to stderr. The alias route could not be verified live at that time; recheck the current version and identity.

After signing in again on Oct 10, Claude Code 2.1.295 showed `loggedIn=true`, `authMethod=claude.ai` for `claude auth status`. After sign-in was verified, circuits left over from the old identity error were opened with `divan dagit durum sifirla`. Then `haiku` completed with the full `claude-haiku-5-5` identity and `sonnet` with the full `claude-sonnet-5-5` identity, both at `rc=0`. This is an observation from a valid session; check access again in future sessions. A short Haiku web prompt produced an unnecessarily long response, so specify output length in the prompt.

On Oct 27, 2026, the current Claude API identities were verified against Anthropic's model catalog as Haiku 5.5 (`claude-haiku-5-5`), Sonnet 5.5 (`claude-sonnet-5-5`), and Opus 5.5 (`claude-opus-5-5`). `ANTHROPIC_API_KEY` makes `claude -p` use an API key; on Mac, the `claude_api` helper function in `SKILL.md` retrieves it from Keychain for a single call. Do not log or write its value to a file. `divan dagit opus` and `opus-oku` select Opus 5.5.

`$D saglik` probes endpoints and sign-ins without spending tokens; `--derin` makes small real requests to Alibaba accounts. `$D rapor` summarizes successes, tokens, duration, cache, and fallback counts per target/model, as well as estimated Claude API spend and remaining balance. Every attempt is written to `kayit.tsv`. Claude API call costs are deducted from a local starting balance of $98.00 in `~/.local/state/yonlendir/anthropic-api-bakiye.tsv`. Where possible, it uses the Claude Code cost field; otherwise it estimates from token counts and model pricing. This is not the Console balance; calls outside dagit are not tracked.

## Local environment

- `dagit.sh` is the flow; `dagit_yardim.py` handles the guard, circuit breaker, verification, map, and health; `sir_tara.py` scans for secrets/PII. State is kept in `durum.json`, history in `kayit.tsv`, and maps under `haritalar/`.
- On Mac, `/usr/local/bin/codex` may be another shortcut; the script first looks for `~/.local/bin/codex-app`, and on Linux it looks for `codex` on PATH. `DAGIT_CODEX_BIN` overrides these.
- The OpenCode Alibaba key is supplied through `QWEN_TOKEN_PLAN_API_KEY`; the script reads it from the environment or local key configuration. Do not request its value or write it to a report or output.
- The Codex `workspace-write` sandbox has networking disabled; perform package installation or work requiring external network through an appropriately authorized route. The script adds restrictions against commit/push/deploy, server connections, bulk deletion, and secret reading/writing for the delegated model.
- If you need to change a running `dagit.sh` script in place, edit a new file and replace it atomically with `mv`.
