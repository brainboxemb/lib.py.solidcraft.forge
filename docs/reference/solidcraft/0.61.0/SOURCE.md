# SolidCraft 0.61.0 canonical reference snapshot

This directory is generated from the command registry emitted by the qualified
immutable SolidCraft runtime. It is not a hand-authored Forge migration note.

- SolidCraft release: `v0.61.0`
- Upstream commit: `4779e45a4dc7e81bded1b43a708281fc55cd3988`
- Qualified runtime release: `v0.3.14`
- Qualified runtime image: `ghcr.io/brainboxemb/cad-solidcraft@sha256:b2944dbb19f8e9d3348c6b664dcead983648f993e193dcb15472ed51633f8947`
- Captured CLI version: `solidcraft-cli 0.61.0`
- Registered commands: `1144`

## Canonical evidence

- `commands.json` is the exact normalized JSON registry captured from
  `solidcraft-cli commands`.
- `commands.md` is generated from `commands.json` for human review.
- `describe/*.json`, when present, are exact targeted read-only
  `engine.describe` results captured from the same immutable runtime.

Forge compatibility conclusions must be traceable to this captured registry,
the exact runtime behavior, or separately recorded upstream source evidence.
Do not replace this directory with a manually selected command subset.
