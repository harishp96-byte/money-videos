---
name: voxcpm-voice-cloning
description: 'Clone a voice or design a new one from text with VoxCPM2 (OpenBMB, Apache-2.0): make speech from a short reference clip, in Hindi, English and 28 more languages. Use when the user wants voice cloning, a voiceover in a given voice, a custom narrator voice, or asks about VoxCPM. Needs a GPU (Colab is fine). Tamil is NOT supported.'
---

# VoxCPM voice cloning

Repo: https://github.com/OpenBMB/VoxCPM (code and weights Apache-2.0, free for commercial use).
Package: `voxcpm` on PyPI (tested version 2.0.3).

## Read first

- **Only clone a voice you own or have written consent for.** The project forbids impersonation, fraud and disinformation. Label AI audio when you publish it.
- **Languages (VoxCPM2, 30):** Arabic, Burmese, Chinese, Danish, Dutch, English, Finnish, French, German, Greek, Hebrew, **Hindi**, Indonesian, Italian, Japanese, Khmer, Korean, Lao, Malay, Norwegian, Polish, Portuguese, Russian, Spanish, Swahili, Swedish, Tagalog, Thai, Turkish, Vietnamese.
- **Tamil is not on the list.** Tell the user before promising a Tamil voice. It may work by chance; test it, or fine-tune.
- **Needs a GPU.** About 8 GB VRAM for VoxCPM2 (6 GB for 1.5, 5 GB for 0.5B). Speed on an RTX 4090: about 0.3x real time.
- This sandbox and GitHub Actions have no GPU. For the owner (phone and tablet only) use **Google Colab with a GPU runtime**.
- Weights download from Hugging Face (`openbmb/VoxCPM2`, about 5 GB). If `huggingface.co` is blocked, ask the user to allow it.

## Install (known problem fixed)

The newest torch (2.16) removed `torch.jit.script`, and VoxCPM crashes on import with
`AttributeError: module 'torch.jit' has no attribute 'script'`.
Pin torch 2.8. This was tested; the CLI loads fine with it.

```bash
# Python 3.10 to 3.12 (the project says below 3.13)
pip install voxcpm "torch==2.8.0" "torchaudio==2.8.0"
python scripts/clone.py --check      # must print "import OK"
```

On Colab, run the same line in a cell with `!` in front, then restart the runtime.

## Make a cloned voice

Reference clip: clean, one speaker, no music, a few seconds to about 15 seconds (the README gives no exact length; keep it short and clean).

```bash
# 1. Easy: reference clip only (VoxCPM2)
python scripts/clone.py --text "Namaste doston, aaj hum seekhenge." --ref voice.wav --out out.wav

# 2. Best likeness: add the exact words said in the clip
python scripts/clone.py --text "Namaste doston." --ref voice.wav \
  --ref-text "exact words said in voice.wav" --out out.wav

# 3. With a style hint, and 3 versions to pick from
python scripts/clone.py --text "Welcome back." --ref voice.wav \
  --style "warm, slightly slower" --takes 3 --out out.wav
```

Output is 48 kHz for VoxCPM2 (44.1 kHz for 1.5, 16 kHz for 0.5B).

## Rules that matter

- Results vary between runs. Make 2 to 3 takes and pick the best (`--takes 3`).
- Mode 2 (reference plus exact transcript) gives the closest voice. The transcript must match the clip word for word.
- `--style` puts the hint in brackets before the text: `(style)text`. VoxCPM2 only. There is no fixed syntax; keep it short.
- VoxCPM1.5 and 0.5B only do mode 2, so `--ref-text` is required for them.
- `--cfg` 1.0 to 3.0 (default 2.0). `--steps` 4 to 30 (default 10). More steps are slower.
- The README shows a `seed` option, but voxcpm 2.0.3 has no such argument in `generate()` or the CLI. The script seeds torch itself instead.
- Long text: split into sentences and join the wav files with ffmpeg. Check each part for badcase artefacts (the library retries bad outputs up to 3 times by itself).
- Voice design (no reference clip): `voxcpm design --text "..." --control "Young female voice, warm and gentle" --output out.wav`.

## Plain CLI (same engine)

```bash
voxcpm clone --text "Hello" --reference-audio voice.wav --output out.wav
voxcpm clone --text "Hello" --prompt-audio voice.wav --prompt-text "exact words" \
  --reference-audio voice.wav --output out.wav
voxcpm batch --input lines.txt --output-dir outs
```

## Test status

- Verified here: install from PyPI, torch fix, CLI and Python API signatures, script logic.
- Real audio generation: see `TEST_LOG.md` next to this file for the latest result.
