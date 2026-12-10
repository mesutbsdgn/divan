# dagit (Divan mode: `divan dagit` · EN: `diwan route`)

Delegates a task to the right model based on work type: inexpensive text and mechanical, narrow code to DeepSeek-Qwen, difficult code to GPT Luna/Sol, multi-file, design and security-relevant work to Claude Sonnet first (Opus for the hardest), quick web research to Haiku, and work with separate quotas to Gemini 4 (Neon, Carbon, Hydrogen). The calling agent verifies the output.

- Single instruction for agents: [MOD.md](MOD.md) (decision tables, effort, error codes). Target/model details: [references/targets.md](references/targets.md).
- All targets and models (price, military-content permission, strengths): `divan hedefler` · [references/gorev-model-tablosu.md](references/gorev-model-tablosu.md).
- Cost: `divan maliyet [--gun N]` (API equivalent from kayit.tsv), `divan maliyet --tahmin GİRDİ ÇIKTI`.
- Source files: `references/yonlendirme-kurallari.json` (routing; byte-for-byte identical to the CockpitLLM copy), `references/modeller.json` (model facts).
- Security: military/regulatory content may only be processed with Claude, GPT, or Gemini; prompts containing secrets are never sent to a model (see MOD.md and ../../SKILL.md).
