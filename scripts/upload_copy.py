"""Make a copy of a finished clip small enough for the browser upload (the Chrome extension takes files under 10 MB).

usage: python upload_copy.py <clip.mp4> [--mb 9.5] [--out-dir <dir>]
Two-pass x264 to fit the size. Keeps 1080x1920 when the bitrate allows ~2.5 Mbps, otherwise drops to 720x1280
(the platforms re-encode to about that anyway). Writes <out-dir>/<same name>.mp4, default: a "subida" folder next
to the clip's category folder (media/edits/subida/).
"""
import argparse, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ffprobe, run, tool


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--mb", type=float, default=9.5)
    ap.add_argument("--out-dir")
    a = ap.parse_args()
    clip = Path(a.clip)
    dur = float(ffprobe(clip)["format"]["duration"])
    out_dir = Path(a.out_dir) if a.out_dir else clip.parent.parent / "subida"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / clip.name
    audio_k = 128 if dur < 40 else 96
    video_k = int(a.mb * 8192 / dur - audio_k) - 40          # kbit/s, small margin for the container
    if video_k < 300:
        sys.exit(f"{dur:.0f} s cannot fit in {a.mb} MB at a watchable quality: upload the original by hand")
    scale = [] if video_k >= 2500 else ["-vf", "scale=720:1280"]
    common = ["-c:v", "libx264", "-preset", "slow", "-b:v", f"{video_k}k", "-maxrate", f"{int(video_k * 1.4)}k",
              "-bufsize", f"{video_k * 2}k"]
    with tempfile.TemporaryDirectory() as tmp:
        log = str(Path(tmp) / "pass")
        run([tool("ffmpeg"), "-y", "-v", "error", "-i", str(clip)] + scale + common +
            ["-pass", "1", "-passlogfile", log, "-an", "-f", "mp4", "NUL" if sys.platform == "win32" else "/dev/null"])
        run([tool("ffmpeg"), "-y", "-v", "error", "-i", str(clip)] + scale + common +
            ["-pass", "2", "-passlogfile", log, "-c:a", "aac", "-b:a", f"{audio_k}k", "-movflags", "+faststart", str(out)])
    mb = out.stat().st_size / 1048576
    print(f"{out}  ({mb:.1f} MB, {'1080p' if not scale else '720p'}, video {video_k} kbit/s)")


if __name__ == "__main__":
    main()
