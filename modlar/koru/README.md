# Skill-Koru

An **isolated, reproducible setup** for scanning AI agent **skills** and plugins before installation (and periodically after installation) for malicious patterns, prompt injection, data exfiltration, and supply-chain risks.

The scan engine is [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) (Apache-2.0). Skill-Koru does not copy it: it pins a fixed version (`v2.12.0`, with the full commit SHA) and runs it in a virtual environment (`.venv`) dedicated to this folder. It does not touch your system Python or other tools. It adds batch/parallel scanning, symbolic-link deduplication, a summary table that filters noise, and a self-test.

> This repository is not affiliated with NVIDIA. Details: [NOTICE.md](NOTICE.md).

## Requirements
- macOS/Linux, [uv](https://docs.astral.sh/uv/) (`brew install uv`)
- Python 3.12 (uv downloads it if needed)

## Installation and verification
```bash
./install.sh     # izole .venv + sabit sürüm
./selftest.sh    # bilerek zehirlenmiş (zararsız) örneği tarayıp yakalandığını doğrular
```

## Scanning
```bash
cp targets.example.txt targets.txt        # taranacak dizinleri düzenleyin
./scan.sh                                 # directories in targets.txt (each is one skill)
./scan.sh --each ~/.agents/skills         # dizinin HER alt dizinini ayrı skill olarak tara
./scan.sh --each --jobs 8 ~/skills        # paralel tarama sayısı (varsayılan 4)
./scan.sh --llm ./skill-dizini            # LLM semantik analizi de (içerik seçtiğiniz sağlayıcıya gider)
```
- Default mode is `--no-llm`: static analysis only; no content is sent out.
- Symbolic links are resolved; each real directory is scanned once.
- A skill takes about 5 sec in static mode (47 skills ≈ 10 min, 6 parallel).
- Reports are written as JSON under `reports/`, with a summary in `reports/SUMMARY.md`. This folder is **not tracked by git**: reports may contain local paths and excerpts from skill content.

## How to read results
Static scanners are noisy; a score alone does not mean “malicious.” `summarize.py` separates findings into two groups:

- **Content finding:** prompt injection, data exfiltration, dangerous code, privilege escalation, supply chain…
- **Coverage warning** (`analysis-evasion`): means only that “the file could not be fully scanned”; it does not indicate malicious intent.

Common false positives (observed in real scans):
- HTML comments in code examples (`<!-- … -->`) → “Hidden Instructions”
- Long Markdown references → “Whitespace Padding”, “Context Window Stuffing”
- Security documents describing attacks (e.g. “override security”) → “Instruction Override”
- Compiled `__pycache__/*.pyc` files → flagged with high confidence because they cannot be read; remove them from the skill directory
- Orchestration skills that deliberately run other agents/subprocesses → “Tool Misuse”, “Dangerous Code Execution”

Findings that deserve a closer look: scripts that run externally supplied commands with `shell=True`, `curl | bash`, hidden zero-width characters, and network/file access unrelated to the skill’s stated purpose. Verify suspicious findings in their source.

## Security notes
- If you use `--llm`, provide the provider key through an environment variable; do not write the key into this repository.
- A clean result does not mean “safe”; static scanning does not catch everything.
- To update the version, change `PIN_TAG` and `PIN_SHA` together in `install.sh` and update `NOTICE.md`.

## License
Apache-2.0, like the rest of Divan (see the repository root `LICENSE` and `NOTICE`). SkillSpector itself is also Apache-2.0.
