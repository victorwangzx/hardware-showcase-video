# hardware-showcase-video

An Agent Skill for creating 3D hardware product launch showcase videos with a modular 5-stage workflow:

- **Stage 1 · Modeling (`rules/modeling.md`)**: Pure Three.js procedural modeling (hollow CNC frames, glass panels, layered internal teardown `Layer_*`, CanvasTexture UI & silkscreen markings).
- **Stage 2 · Shot Design & Look Dev (`rules/shot-design.md`)**: Proven 6-shot hardware launch camera grammar (Silhouette Reveal → Macro Material → Feature Wake-up → Rear Orbit → Exploded Teardown → Hero Lock-off), Three.js studio lighting (`RoomEnvironment` + `ACESFilmicToneMapping` + sweep light), and 3 ad variants.
- **Stage 3 · Copywriting & P0 Preparation (`rules/copywriting.md`, `rules/pronunciation-preparation.md`)**: Conversational launch copywriting + P0 pronunciation ledger (per-character pinyin, stress plan, English/digit Chinese expansion).
- **Stage 4 · Voice-Over Recording (`rules/voiceover.md`, `rules/speech-breath-design.md`)**: Continuous local Kokoro recording (defaulting to Victor's voice profile), `segmented-v2` breath markers (`ˑ／｜‖┆■`), `compile → synthesize → restore-order`, whole-sentence splitting, and audio-driven timing (`vo_manifest.json`).
- **Stage 5 · Delivery & QA (`rules/delivery-qa.md`)**: Clean multi-aspect MP4 recording (`4:3`, `3:4`, `16:9`, `9:16`), per-shot VO mixing via `ffmpeg`, and frame-level visual QA.

## Quick Start

```bash
# 1. P0 preflight + authoritative speech-markdown-v1 generation + compile check
python3 scripts/generate_vo.py \
  --shots <project>/shots.json \
  --project <project> \
  --out <project>/audio

# 2. Full local Kokoro continuous recording + per-shot split + vo_manifest.json
python3 scripts/generate_vo.py \
  --shots <project>/shots.json \
  --project <project> \
  --out <project>/audio \
  --synthesize

# 3. Record clean multi-aspect MP4s and mix per-shot Voice-Over
python3 scripts/render_showcase.py \
  --url http://127.0.0.1:8768/ \
  --manifest <project>/audio/vo_manifest.json \
  --out-dir <project> \
  --name <ProductName> \
  --aspects 4x3,3x4
```

See [`SKILL.md`](SKILL.md) for the full stage routing table, [`templates/shots.example.json`](templates/shots.example.json) for a 6-shot P0 template, and [`examples/boldd-showcase/`](examples/boldd-showcase/README.md) for a complete end-to-end reference case (existing `.glb` direct Three.js `GLTFLoader` reuse, 7-shot PAS+FAB+5-beat script, and dual 4:3 + 3:4 synced MP4 deliverables).

## License

MIT
