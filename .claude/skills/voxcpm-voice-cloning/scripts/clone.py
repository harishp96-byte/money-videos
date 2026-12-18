#!/usr/bin/env python3
"""Clone a voice with VoxCPM (OpenBMB). One whole script: check, clone, multi-take.

Examples
  python clone.py --check
  python clone.py --text "Namaste doston" --ref voice.wav --out out.wav
  python clone.py --text "Hello" --ref voice.wav --ref-text "exact words in voice.wav" --out out.wav
  python clone.py --text "Hello" --ref voice.wav --style "slightly faster, cheerful" --takes 3 --out out.wav

Modes
  controllable : --ref only (VoxCPM2 only). Style prompt allowed.
  ultimate     : --ref + --ref-text (exact transcript). Best likeness.
  VoxCPM1.5 / 0.5B only do ultimate, so --ref-text is required for them.
"""
import argparse
import os
import sys


def build_kwargs(args):
    """Pick the generate() arguments. Pure function, easy to test."""
    is_v2 = "VoxCPM2" in args.model
    text = args.text.strip()
    if args.style:
        if not is_v2:
            raise SystemExit("--style needs VoxCPM2. Use --model openbmb/VoxCPM2.")
        text = "(%s)%s" % (args.style.strip(), text)
    kw = dict(
        text=text,
        cfg_value=args.cfg,
        inference_timesteps=args.steps,
        normalize=args.normalize,
        denoise=args.denoise,
    )
    if args.ref_text:
        # ultimate cloning: same clip as prompt and reference
        kw["prompt_wav_path"] = args.ref
        kw["prompt_text"] = args.ref_text.strip()
        if is_v2:
            kw["reference_wav_path"] = args.ref
    else:
        if not is_v2:
            raise SystemExit("This model needs --ref-text (exact transcript of --ref).")
        kw["reference_wav_path"] = args.ref
    return kw


def check():
    """Print versions and catch the known torch problem early."""
    print("python", sys.version.split()[0])
    try:
        import torch
    except Exception as e:  # noqa: BLE001
        print("torch missing:", e)
        return 1
    print("torch", torch.__version__, "| cuda:", torch.cuda.is_available())
    if not hasattr(torch.jit, "script"):
        print("PROBLEM: this torch has no torch.jit.script. VoxCPM breaks on it.")
        print('FIX: pip install "torch==2.8.0" "torchaudio==2.8.0"')
        return 2
    try:
        import voxcpm  # noqa: F401
        from importlib.metadata import version
        print("voxcpm", version("voxcpm"), "| import OK")
    except Exception as e:  # noqa: BLE001
        print("voxcpm import failed:", repr(e))
        return 3
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="only check install, then exit")
    p.add_argument("--text", help="words to speak")
    p.add_argument("--ref", help="reference voice wav (clean, one speaker)")
    p.add_argument("--ref-text", default=None, help="exact transcript of --ref (turns on ultimate mode)")
    p.add_argument("--style", default=None, help="style hint, VoxCPM2 only, e.g. 'warm, slow'")
    p.add_argument("--out", default="out.wav")
    p.add_argument("--model", default="openbmb/VoxCPM2", help="openbmb/VoxCPM2 | openbmb/VoxCPM1.5 | openbmb/VoxCPM-0.5B")
    p.add_argument("--device", default=None, help="cuda | cpu | mps (default auto)")
    p.add_argument("--cfg", type=float, default=2.0, help="1.0 to 3.0")
    p.add_argument("--steps", type=int, default=10, help="4 to 30")
    p.add_argument("--takes", type=int, default=1, help="make N versions (results vary)")
    p.add_argument("--seed", type=int, default=42, help="first seed; take i uses seed+i")
    p.add_argument("--normalize", action="store_true", help="text normalization")
    p.add_argument("--denoise", action="store_true", help="clean the reference audio")
    args = p.parse_args()

    if args.check:
        sys.exit(check())
    if not args.text or not args.ref:
        p.error("--text and --ref are required")
    if not os.path.exists(args.ref):
        p.error("reference file not found: %s" % args.ref)

    kw = build_kwargs(args)

    rc = check()
    if rc:
        sys.exit(rc)

    import numpy as np
    import soundfile as sf
    import torch
    from voxcpm import VoxCPM

    model = VoxCPM.from_pretrained(args.model, load_denoiser=args.denoise, device=args.device)
    sr = model.tts_model.sample_rate
    base, ext = os.path.splitext(args.out)
    for i in range(args.takes):
        torch.manual_seed(args.seed + i)  # voxcpm 2.0.3 generate() has no seed argument
        np.random.seed(args.seed + i)
        wav = model.generate(**kw)
        path = args.out if args.takes == 1 else "%s_%d%s" % (base, i + 1, ext or ".wav")
        sf.write(path, wav, sr)
        print("saved", path, "| %.1f s | %d Hz" % (len(wav) / sr, sr))


if __name__ == "__main__":
    main()
