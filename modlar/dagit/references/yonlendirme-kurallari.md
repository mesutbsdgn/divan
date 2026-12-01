# Routing rules (machine-readable) — schema 1.0

`yonlendirme-kurallari.json` is the contract for CockpitLLM's "Operate with All Agents" planner: task type → ordered candidate targets. The content is derived only from [SKILL.md](../SKILL.md), [targets.md](targets.md), [operations.md](operations.md), and the "Task routing" ladder in `~/.claude/CLAUDE.md`. Conflicts among sources are stated explicitly in the `celiskiler` field. If a source changes, update that source first, then this file.

Validation (standard library only; no network):

```bash
python3 -I ~/.agents/skills/divan/modlar/dagit/references/yonlendirme_denetle.py          # 0 valid · 1 violation · 2 unreadable
python3 -I ~/.agents/skills/divan/modlar/dagit/references/yonlendirme_denetle.py --json   # {"gecerli", "hatalar", "uyarilar"}
```

The validator compares target names with actual `case "$HEDEF" in` labels in `dagit.sh`. If a new target is added to `dagit.sh` but not defined here, it issues a warning.

## Root fields

| Field | Type | Meaning |
|---|---|---|
| `sema_surumu` | `"MAJOR.MINOR"` | Major version must be 1. Adding a field increments the minor version; changing a field's meaning increments the major version. The app rejects an unknown major version. |
| `guncelleme` | `YYYY-MM-DD` | Date of the last manual review. |
| `kaynaklar` | string[] | Documents from which the rules were derived. |
| `genel_kurallar` | string[] | Rules that apply to every assignment: user model selection, ladder, validation, and Ollama limit. The planner shows these to the user; it does not enforce them itself. |
| `devredilmez` | string[] | Tasks not given to any model; they remain with the central agent (Claude). These cannot be task type IDs. |
| `hedefler` | object | Target ID → target definition. |
| `is_turleri` | array | Task type definitions. |
| `celiskiler` | array | Conflicts between sources and the decision made in this file. |

## Target (`hedefler.<id>`)

| Field | Required | Meaning |
|---|---|---|
| `tur` | yes | `dagit` (a divan dagit target) or `harici` (separate skill, `bl`, Claude `Agent`, direct `claude -p`). |
| `dagit_hedefi` | for dagit | Actual target name passed to `dagit.sh`. `null` for an external target. |
| `model` | yes | Default model ID. |
| `yol` | yes | `api`: app may call directly over HTTP · `cli`: local command (`dagit.sh`, `claude -p`, `codex exec`, `bl`) · `agent`: Claude `Agent` tool. |
| `komut` | yes | Call format. The `PROJE` placeholder is the absolute project root. |
| `salt_okunur` | yes | If `true`, the target does not write to project files. |
| `yazma_kapsami` | yes | Write boundary (`-d project root`, `none`, ...). |
| `faturalama` | yes | Quota source: `alibaba-token-plan`, `alibaba-api`, `chatgpt-codex`, `claude`, `ollama`. |
| `kota_maliyet` | yes | Price/quota note (from source documents). |
| `yasakli_is_turleri` | yes | Task type IDs never assigned to this target. Example: `haiku` → `saldiri-teknigi`. |
| `dagit_yedek_zinciri` | for dagit | Ordered `backend|model` sequence that `dagit.sh` tries automatically on an infrastructure error (rc 2/5/6). Must not be empty. |
| `son_care` | no | `true`: Ollama target; cannot be the first candidate unless the task type is `otomatik_secilmez`. |
| `genel_yonlendirmede_kullanma` | no | `true`: cannot be used as a candidate or fallback (`oto-kod`). |
| `uyari` | no | Short limitation note to show the user. |

## Task type (`is_turleri[]`)

| Field | Required | Meaning |
|---|---|---|
| `kimlik` | yes | Lowercase letters, digits, hyphens. Unique. |
| `aciklama` | yes | Definition the planner matches during classification. |
| `salt_okunur` | yes | If `true`, all candidates and fallbacks must be read-only targets. |
| `kaynak` | yes | Source document and section for the rule. |
| `adaylar` | yes | Ordered candidate list. The first is the first choice. Each candidate must have `hedef` and `kosul`; `ek_bayraklar` (string[]) and `ortam` (object with string values) are optional. |
| `yedek_zinciri` | yes | Target IDs used by the planner when reassigning (quality, nature of work). The first candidate cannot be in this list. If empty, `yedek_yok_nedeni` is required. |
| `yedek_yok_nedeni` | conditional | Why there is no fallback (for example, a media task does not fall back to a coding target). |
| `dogrulama` | yes | `git_diff`, `test` (bool), `kaynak_denetimi` (bool), and `aciklama`. For a writing task that includes a writing dagit target, `git_diff` and `test` must be `true`. |
| `otomatik_secilmez` | no | `true`: assigned only when explicitly requested by the user (DeepSeek v4 Pro, Ollama tasks). |

The two fallback layers are separate. `dagit_yedek_zinciri` runs automatically inside the script on an infrastructure error. `yedek_zinciri` is the planner's decision. If the user chose a specific model, both are disabled: set `DAGIT_YEDEK=0` and report the error to the user.

## What the validator catches

These count as errors: missing or unsupported schema version; missing required field or wrong type; invalid `yol`/`tur`; `dagit_hedefi` not present in `dagit.sh`; candidate or fallback for an undefined target; missing fallback or empty fallback without a reason; empty `dagit_yedek_zinciri`; assignment to a prohibited task type; writing target for a read-only task; missing `git_diff`+`test` in writing code tasks; `oto-kod` assignment; Ollama target as first candidate; first candidate as its own fallback; duplicate ID; task type conflicting with `devredilmez`.

## Examples

The planner classifies "fix the bug in this module and get the tests passing" as `kod-zor`. The first candidate is `codex` (`-e yuksek`), and the command takes the form `divan dagit codex -d /absolute/project -e yuksek "…"`. If Luna gets stuck, `yedek_zinciri` recommends `sonnet`, followed by `sol`. `git diff` and tests are required for acceptance.

If a penetration test is assigned to Haiku, the validator returns this error:

```text
HATA   is_turleri.saldiri-teknigi.adaylar: 'haiku' bu iş türü için yasaklı
```

A task type with no fallback needs a reason:

```json
{"kimlik": "gorsel-uretme", "yedek_zinciri": [], "yedek_yok_nedeni": "Medya işi kod hedefine düşmez.", "...": "..."}
```
