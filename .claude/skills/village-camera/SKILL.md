---
name: village-camera
description: Use when turning painted village stills into a moving video, or planning camera moves for the village story channel. Combines shot-director (what to shoot) and still-to-film (how to build it).
license: MIT
---

# Village camera

1. Plan shots with `../shot-director/SKILL.md`. One main camera move per shot.
2. Build them with `../still-to-film/SKILL.md` (depth parallax, motion inside the frame).
3. For story, sound and upload checks use `../calm-village-playbook/SKILL.md`.

Channel rules (these win over the two skills above):
- Calm pace: slow push or pull, small truck. No flashes, no fast cuts.
- Every shot needs small life inside it: smoke, rain, water, lamp light, people.
- Vertical 1080x1920 for reels, 16:9 for long videos.
- Heavy rendering runs on GitHub Actions only (no GPU: depth step is slow on CPU).
- still-to-film's template pins `hyperframes@0.9.34`. Run `npx hyperframes telemetry disable` first.
