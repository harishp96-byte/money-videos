#!/usr/bin/env python3
"""Put the owner's own voice on narration lines, with kNN-VC (MIT, github.com/bshall/knn-vc).

PUBLIC REPO: never commit the voice recording or cloned audio here.

usage: clone_voice.py --ref my_voice.wav --out OUTDIR line0.wav line1.wav ...
needs: a clone of bshall/knn-vc (--knn), and prematch_g_02500000.pt + wavlm-large.pt
       from its GitHub releases in one folder (--ckpt); torch, numpy, scipy, soundfile.
"""
import argparse, json, os, sys
import soundfile as sf, torch, torchaudio

p = argparse.ArgumentParser()
p.add_argument('--ref', required=True); p.add_argument('--out', required=True)
p.add_argument('--knn', default='knn-vc'); p.add_argument('--ckpt', default='.'); p.add_argument('--topk', type=int, default=4)
p.add_argument('lines', nargs='+')
a = p.parse_args()
sys.path.insert(0, a.knn)
from wavlm.WavLM import WavLM, WavLMConfig
from hifigan.models import Generator
from hifigan.utils import AttrDict
from matcher import KNeighborsVC

def _load(path, normalize=True, **k):  # read wav files with soundfile (no TorchCodec needed)
    x, sr = sf.read(path, dtype='float32', always_2d=True)
    return torch.from_numpy(x.T.copy()), sr
torchaudio.load = _load
torch.set_num_threads(os.cpu_count() or 2)
load = lambda f: torch.load(os.path.join(a.ckpt, f), map_location='cpu', weights_only=True)
h = AttrDict(json.load(open(os.path.join(a.knn, 'hifigan/config_v1_wavlm.json'))))
g = Generator(h); g.load_state_dict(load('prematch_g_02500000.pt')['generator']); g.eval(); g.remove_weight_norm()
c = load('wavlm-large.pt')
w = WavLM(WavLMConfig(c['cfg'])); w.load_state_dict(c['model']); w.eval()
knn = KNeighborsVC(w, g, h, 'cpu')
voice = knn.get_matching_set([a.ref])
os.makedirs(a.out, exist_ok=True)
for f in a.lines:
    y = knn.match(knn.get_features(f), voice, topk=a.topk).cpu().numpy()
    sf.write(os.path.join(a.out, os.path.basename(f)), y, 16000)
    print(f, round(len(y) / 16000, 2), flush=True)
