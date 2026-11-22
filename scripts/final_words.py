"""Words heard in a finished montage render, with times, per segment: use it to write captions that say exactly what
the streamer says, timed to the final audio (timing measured on the raw clips drifts).

usage: python final_words.py <render.mp4> [--model medium]
Reads <render>_work/text.ass (written by montage.py) for the segment start times (taken from each clip's "heading")
and prints, for every segment,
"t_segment  t_final  word" lines; caption "texts" in the spec use the segment time.
Voice-band filter + VAD so game sound and music get in the way less. Check names and slang by ear or against the
streamer's own live captions: speech-to-text guesses them.
"""
import argparse, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import tool


def segment_starts(ass):
    starts = []
    for line in Path(ass).read_text(encoding="utf-8").splitlines():
        m = re.match(r"Dialogue: \d+,(\d+):(\d+):([\d.]+),[^,]+,Head,", line)
        if m:
            starts.append(int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]))
    return starts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("render")
    ap.add_argument("--model", default="medium")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    import numpy as np
    from faster_whisper import WhisperModel
    render = Path(a.render)
    ass = render.parent / (render.stem + "_work") / "text.ass"
    starts = segment_starts(ass) if ass.exists() else []
    pcm = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", str(render), "-af",
                          "highpass=f=150,lowpass=f=3800,dynaudnorm=f=150:g=7", "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(x, language="es", beam_size=5, word_timestamps=True, condition_on_previous_text=False,
                               vad_filter=True, vad_parameters=dict(min_silence_duration_ms=300, threshold=0.3))
    cur = None
    for s in segs:
        for w in s.words:
            k = max([i for i, st in enumerate(starts) if st <= w.start] or [-1])
            if k != cur:
                cur = k
                print(f"== segment {k + 1}" + (f" (starts {starts[k]:.2f}s)" if k >= 0 else " (title card)"))
            off = starts[k] if k >= 0 else 0.0
            print(f"{w.start - off:7.2f}  {w.start:7.2f}  {w.word.strip()}")


if __name__ == "__main__":
    main()
