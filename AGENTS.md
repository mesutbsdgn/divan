# Divan — quick note for agents

This folder contains the **Divan** (EN: Diwan) skill. Whichever AI agent you are (Claude, Codex, Gemini/Antigravity, OpenCode, OpenClaw…), all instructions are in [`SKILL.md`](SKILL.md); read it first.

- Single command: `divan <dagit|dongu|koru> …` (`diwan` is equivalent; EN modes: `route|loop|guard`). Help: `divan yardim`.
- Health: `divan doktor`. Update notice: if `[DIVAN-GUNCELLEME]` appears in the output, tell the user.
- Security: military/regulatory content may only be processed with Claude, GPT, or Gemini; prompts containing secrets are never sent to a model.
- If you change this folder, run: `python3 -I -m pytest -q tests` and `(cd modlar/dagit && python3 -I -m pytest -q tests)`; commit message in Turkish.
