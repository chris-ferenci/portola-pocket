"""Capture genuine cartridge audio without reading or changing a player's save."""
import io,json,hashlib,wave
from pathlib import Path
import numpy as np
from pyboy import PyBoy
ROOT=Path(__file__).resolve().parents[1]
def main():
    rom=(ROOT/'build/rom/portola-pop-beat.gbc').read_bytes()
    p=PyBoy(io.BytesIO(rom),ram_file=io.BytesIO(bytes(32768)),window='null',sound_emulated=True,sound_sample_rate=48000,sound_volume=0,cgb=True,log_level='ERROR')
    p.set_emulation_speed(0)
    try:
        p.tick(180,False)
        samples=[]
        for _ in range(960):
            p.tick(1,False);samples.append(p.sound.ndarray.copy())
        raw=np.concatenate(samples).astype(np.float64)
        assert np.std(raw)>1,'Cartridge produced silence'
        # Center the emulator's DC offset; retain the actual stereo waveform.
        pcm=((raw-raw.mean(axis=0))*256).clip(-32768,32767).astype('<i2')
        out=ROOT/'build/harbor-pop-preview.wav'
        with wave.open(str(out),'wb') as w:
            w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes(pcm.tobytes())
        evidence=dict(source='PyBoy cartridge audio, title screen',romSha256=hashlib.sha256(rom).hexdigest(),sampleRate=48000,seconds=round(len(raw)/48000,3),sampleStandardDeviation=round(float(raw.std()),3),processing='DC centering and 16-bit PCM conversion')
        out.with_suffix('.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps(evidence))
    finally:p.stop(save=False)
if __name__=='__main__':main()
