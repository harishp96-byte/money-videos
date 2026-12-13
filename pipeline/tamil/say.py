# Tamil lines with the Piper "rasa male" voice (CC-BY-4.0, AI4Bharat Rasa data). Voice copy is done off GitHub.
import wave
from piper import PiperVoice, SynthesisConfig
v = PiperVoice.load('ta_IN-rasa_male-medium.onnx')
for i, line in enumerate(open('pipeline/tamil/lines.txt', encoding='utf-8').read().split('\n')):
    if line:
        with wave.open(f'out/ta{i}.wav', 'wb') as w:
            v.synthesize_wav(line, w, syn_config=SynthesisConfig(length_scale=1.35))
