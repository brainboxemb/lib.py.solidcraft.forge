# SolidCraft 0.57.0 canonical reference snapshot

This directory is generated from the command registry emitted by the qualified
immutable SolidCraft runtime. It is not a hand-authored Forge migration note.

- SolidCraft release: `v0.57.0`
- Upstream commit: `7e2995b7b28dc8bde00ff9159c191839a95634f6`
- Qualified runtime release: `v0.3.13`
- Qualified runtime image: `ghcr.io/brainboxemb/cad-solidcraft@sha256:2c4335dd7124c03237e48006608fbdbc591e1a37636e9e37dd05bab011344849`
- Captured CLI version: `solidcraft-cli 0.57.0`
- Registered commands: `1090`

## Canonical evidence

- `commands.json` is the exact normalized JSON registry captured from
  `solidcraft-cli commands`.
- `commands.md` is generated from `commands.json` for human review.
- `describe/*.json`, when present, are exact targeted read-only
  `engine.describe` results captured from the same immutable runtime.

Forge compatibility conclusions must be traceable to this captured registry,
the exact runtime behavior, or separately recorded upstream source evidence.
Do not replace this directory with a manually selected command subset.
