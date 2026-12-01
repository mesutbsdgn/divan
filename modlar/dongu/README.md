# dongu · 5.43.1

`dongu` runs the implementer and an independent reviewer in sequence through a file bridge.
Each turn carries forward the report, open issues, and next prompt. In an automatic run,
it stops at the turn, time, token, and cost limits, and uses allowed paths and project gates.
The `tur` command and the old `~/.agents/skills/divan/modlar/dongu` link are preserved.

There are two modes:

- **Manual:** One agent's report is verified by another; `CURRENT_STATE.md`, `ACIK_SORUNLAR.md`, and the next prompt are updated according to the `SKILL.md` rules.
- **Automatic:** `divan dongu baslat` calls the implementer and reviewer adapters. In code mode, permitted changes and review records are committed locally. `TUR_COMMIT=0` disables automatic commits. Publishing is a separate user action.

## Entry commands

| Command | Function |
|---|---|
| `divan dongu liste` | Shows registered projects. |
| `divan dongu gorev PROJE "görev" --kuru` | Shows the profile, temporary ledger, acceptance criteria, and start command for a task. |
| `divan dongu gorev --dizin DİZİN "görev" --kabul "KOMUT"` | Starts a single task without a registered profile. |
| `divan dongu gorev … --izin sinirli\|dontAsk\|bypassPermissions\|acceptEdits\|default\|manual` | Default `sinirli`: `dontAsk` plus a fixed explicit tool list; unlisted commands are rejected. The CLI equivalent of the old `default` name is `manual`. |
| `divan dongu gorev --temizle [--uygula] [--gun N] [--hepsi]` | Previews old task profiles; deletes them with `--uygula`. |
| `divan dongu baslat PROJE [N]` | Runs up to N turns using the prepared profile and bridge. |
| `divan dongu faz PROJE N` | Aims to close N roadmap phases. |
| `divan dongu devral PROJE` | Aligns the bridge marker with the latest report. |
| `divan dongu yol PROJE` / `divan dongu harita PROJE durum` | Shows the ledger. |
| `divan dongu dur PROJE` | Requests a clean stop after the running turn. |
| `divan dongu ikili PROJE` | Shows the model and adapter combination. |
| `divan dongu doktor --ozet` / `divan dongu doktor --kurulum` | Reports project and installation issues. |
| `divan dongu sinav` | Runs local contract exams with a fake CLI. |
| `divan dongu surum` | Shows version and installation paths. |

## A single task without preparing a roadmap

```bash
divan dongu gorev --dizin /yol/depo "Negatif adet girişini reddet" --kabul "npm test" --kuru
divan dongu gorev --dizin /yol/depo "Negatif adet girişini reddet" --kabul "npm test"
divan dongu gorev PROJE "Hatalı toplam hesabını düzelt" --uygulayici sonnet --inceleyici luna --tur 3 --kuru
divan dongu gorev --dizin /yol/depo "Tarih dönüşümünü düzelt" --izinli "src tests" --kabul "make test"
```

`--kuru` does not write files, call a model, or run the acceptance command. If no acceptance
command is provided, it looks for the actual `test` script in `package.json`, the `test`
target in `Makefile`, or pytest configuration/test files. If none is found, the command
stops and requests `--kabul "KOMUT"`. The user determines whether the general test suite
covers the task's behavior; a specific acceptance command can be provided.

A real run requires a clean git tree and the current HEAD. It creates a new
`tur/gorev-*` branch on `main`/`master` or detached HEAD. If a project name is provided,
the profile must pass the strict loader; a locked or malformed profile cannot start.
`--dizin` does not require a profile. Product scope comes from the registered profile, or,
in directory mode, from the top-level product paths in git; it can be explicitly selected
or narrowed with `--izinli`. The task text is written only to `.tur-gorev/GOREV.md`; it is
not turned into a shell command.

Each task uses a separate profile root: under `gorev-*` within `TUR_PROFILLER` if set,
otherwise under `~/.tur-gorev/profiller/gorev-*`. The skill's `profiller/` files are not
changed. The main `YOL_HARITASI.md` is preserved. The single-phase task ledger is
`.tur-gorev/YOL_HARITASI.md`; `TUR_YOL_HARITASI` points to this file. If there is a
previous active prompt, it is preserved in `.tur-gorev/ONCEKI_ACTIVE_TURN.md`.
An existing `.tur-gorev` is not overwritten; to continue, use the profile directory from
the output with `TUR_PROFILLER=/görev/profil/dizini divan dongu baslat GOREV… 3 --faz 1`.

In task mode, the project name and invariants are filled in once, before Block A is frozen;
in later turns, the same bytes are restored from the frozen file. Block B of the task
requires a mutation manifest and raw log path for at least two distinct behaviors. The
implementer does not declare commit status; the driver makes the commit.

The fixed tools given to the Claude implementer are: `Read`, `Edit`, `Write`, `Glob`,
`Grep`, `Bash(bash .tur-gorev/kabul.sh)`, `Bash(git status)`, `Bash(git diff)`,
`Bash(git diff --check)`, `Bash(git log -5 --oneline)`. No extra rules are derived from
the task or acceptance text. `TUR_CLAUDE_IZINLI_ARACLAR` is a JSON array; the runner passes
each entry as a separate argv to the `--allowedTools` flag. For example, a profile line
could be `TUR_CLAUDE_IZINLI_ARACLAR='["Read","Bash(bash .tur-gorev/kabul.sh)"]'`;
the existing strict profile grammar does not change. No new defaults are applied to
`divan dongu baslat/faz/devral` profiles. `--kuru` and startup output show the actual mode
and full list. `--izin bypassPermissions` remains an explicit choice: all commands run
without approval, and the separate branch and `TUR_IZINLI_YOLLAR` do not restrict commands
or access outside the repository. In other modes too, the CLI's Read/Edit/Write permissions
and permitted acceptance/test code run with local user privileges. This tool list does not
provide network, secret, or file sandboxing.

The implementer writes `.tur-gorev/mutasyon.json`. Example format (choose real product
files and strings that each match only once):

```json
{"surum":1,"mutasyonlar":[
  {"davranis":"negatif-adet","dosya":"src/app.py","bul":"adet < 0","degistir":"adet < -1","beklenen":"kirmizi"},
  {"davranis":"bos-ad","dosya":"src/app.py","bul":"not ad.strip()","degistir":"False","beklenen":"kirmizi"}
]}
```

`MIN_MUTASYON = 2`, `MAX_MUTASYON = 12`. Distinct behavior names and different changes
are required; the reviewer assesses whether the behaviors are semantically distinct. The
target must be a permitted, tracked, normal product file; test/bridge/symlink/outside-repo
files are not accepted. The exact `bul` string must match only once in HEAD; the same or
overlapping product region, a no-op, or an incomplete manifest will not pass.

The reviewer report is `reports/INCELEME_TurNN.md`; `*_raporu.md` and `ACTIVE_REPORT.md`
are reserved for the implementer. The driver identifies a misnamed review by its heading or
by a content signature written during the review; it excludes it from the count and logs it
without moving or deleting the file. The signature record is in
`reports/.tur-rapor-rolleri.json`. If the implementer writes new content to the same path,
the old signature does not exclude it. Doctor, takeover, and twin repair use the same role
distinction.

`divan dongu gorev --temizle` only previews. By default, task profiles older than 7 days,
with a completed task, or whose project root no longer exists are candidates. `--gun N`
changes the age; `--hepsi` removes the age/status condition. Deletion also requires
`--uygula`. `.tur-gorev/` records in project repositories are preserved.

The launcher prepares the gate kit through the existing `divan dongu baslat` path. The
minimal kit's unbound module measurement is disabled until product roots are defined; its
status is shown by `divan dongu kapi durum PROJE`. Before the reviewer runs, the driver
measures the user-provided/detected acceptance command at HEAD in a separate, initially
clean git worktree (**rc=0**). Each mutation is applied in a separate clean HEAD worktree,
and acceptance must return **rc>0**. If a mutant survives, a timeout occurs, product/manifest/
acceptance is dirty, or HEAD does not match, the seal remains `devam`. The mutant target is
restored to its original bytes; its hash and rollback diff are checked.
`reports/gorev-muhur-son.json` points to the current evidence paths: `olcum.json`,
`manifest.json`, `mutasyon.json`, `M*/stdout.txt`, `stderr.txt`, `mutasyon.diff`, and
`geri-alma.diff`. The reviewer accepts this driver measurement as evidence; no manual rerun
is needed. The final seal verifies the HEAD/product/contract/evidence hashes against the
record in the profile root; a mismatch after measurement removes the `DONGU_BITTI` verdict.
The reviewer's bridge updates do not count as product dirtiness; product, acceptance, and
manifest files are not covered by this exception. Measurement worktrees are kept as
evidence in the profile root's `olcumler/` directory; disk usage grows over time. If the
loop stops before the task is closed, `divan dongu gorev` returns exit code `1` and provides
a continuation command; the exit behavior of the existing `divan dongu baslat` does not
change.

The task seal is not an operating system sandbox. The acceptance command is local code
that the user permits to run; what a command using absolute paths or external services
measures depends on its contents. Dependencies are not installed. Use `python3 -m pytest …`
instead of relative interpreters such as `.venv/bin/python` that are absent from the HEAD
worktree; the measurement PATH also includes the main repository's `.venv/bin` directory.

Default task limits: **3 turns, 30 minutes, 400000 tokens, 5.00 USD**. The budget is checked
after a completed turn; these limits do not immediately interrupt a single model call. The
acceptance timeout for a green acceptance run and the seal shared by all mutants is
**600 seconds**; a timeout does not count as a failing mutation. `sonnet` selects the Claude
adapter, and `luna` selects the Codex `gpt-6-luna` model; `motor:model` notation is also
supported. Model availability is subject to the project's current inventory check by the
doctor.

## Local verification

```bash
bash scripts/tur-sinav.sh
python3 -I kapilar/kapsam_test.py
# Separate runner contract; evidence directory must be new/empty:
python3 -I scripts/runner-sozlesme-test.py "$PWD" /tmp/dongu-runner-kanit
bin/tur doktor --ozet
bin/tur doktor --kurulum
```

The main exam also calls the new task/closure exam. Exams use a fake CLI; they do not call a
model or the network. Local git commit/worktree operations do run in isolated fixtures.
`TUR_SINAV_TUT=1` can be used to retain the main exam's evidence. Real model/CLI verification
(18 Oct 2026): with the default `sinirli` permission (dontAsk + fixed tool list), Sonnet 5.5
+ Luna completed a complex multi-file task in 2 turns; the driver sealed it with mutation
measurement, and an independent 29-item verifier scored 29/29. The tool rule match worked in
this run (the implementer could run the acceptance command, and unlisted commands were
rejected).

## Agent records

On 18 October 2026, the following `dongu` links were verified as pointing to the
`~/.agents/skills/divan/modlar/dongu` root. Current check: `divan dongu doktor --kurulum`.

| Agent | Skill link |
|---|---|
| Claude | `~/.claude/skills/divan/modlar/dongu` |
| Codex | `~/.codex/skills/divan/modlar/dongu` |
| OpenCode | `~/.config/opencode/skills/divan/modlar/dongu` |
| OpenClaw | `~/.openclaw/skills/divan/modlar/dongu` |
| Antigravity | `~/.gemini/antigravity/skills/divan/modlar/dongu` |

The canonical guide is [SKILL.md](SKILL.md), the credits and version history are in
[ABOUT.md](ABOUT.md), and the running version is in [VERSION](VERSION).
