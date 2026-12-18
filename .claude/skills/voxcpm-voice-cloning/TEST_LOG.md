# VoxCPM test log

Date: 2026-12-18. Machine: 2 CPU cores, 7 GB RAM, no GPU, Python 3.12.

## Passed
- `pip install voxcpm` (2.0.3) from PyPI.
- `voxcpm --help`, `voxcpm clone --help`: all flags read and used in `scripts/clone.py`.
- Python API: `VoxCPM.from_pretrained(...)` and `generate(...)` arguments read from the installed source.
- `scripts/clone.py --check` prints "import OK" with torch 2.8.0.
- Mode logic of `scripts/clone.py` (reference only, reference + transcript, VoxCPM1.5 rules, style rule).

## Found bugs
1. torch 2.16 (the newest on PyPI) has no `torch.jit.script`. `import voxcpm` fails. Fix: `torch==2.8.0`, `torchaudio==2.8.0`.
2. README shows a `seed` option. voxcpm 2.0.3 has no `seed` in `generate()` or the CLI. The script seeds torch itself.

## NOT tested yet
- Real audio generation. Weights come from huggingface.co, which this sandbox blocks, and there is no GPU.
- Hindi quality, Tamil behaviour, and the 2B model speed.

## To run the real test (Colab, GPU runtime)
```
!pip install voxcpm "torch==2.8.0" "torchaudio==2.8.0"
# restart runtime, upload voice.wav, then:
!python clone.py --text "Namaste doston" --ref voice.wav --takes 3 --out out.wav
```
Update this file with the result.
